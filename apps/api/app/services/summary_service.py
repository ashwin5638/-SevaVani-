from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func
from sqlalchemy.orm import selectinload
from datetime import date, datetime, timezone
import uuid
from app.db.models.shift_summary import ShiftSummary
from app.db.models.visit import Visit
from app.db.models.vaccination import Vaccination, VaccinationStatus
from app.db.models.beneficiary import Beneficiary
from app.db.models.household import Household
from app.db.models.alert import Alert, AlertSeverity
from app.db.models.worker import Worker
from reportlab.lib.pagesizes import A4
from reportlab.pdfgen import canvas
from reportlab.lib.units import cm
import io


async def generate_shift_summary(db: AsyncSession, worker_id: uuid.UUID, summary_date: date) -> dict:
    worker_result = await db.execute(select(Worker).where(Worker.id == worker_id))
    worker = worker_result.scalar_one_or_none()
    if not worker:
        raise ValueError("Worker not found")

    visits_result = await db.execute(
        select(Visit)
        .join(Beneficiary)
        .join(Household)
        .where(Household.worker_id == worker_id, func.date(Visit.visit_date) == summary_date)
    )
    visits = visits_result.scalars().all()

    vaccinations_result = await db.execute(
        select(Vaccination)
        .join(Beneficiary)
        .join(Household)
        .where(Household.worker_id == worker_id, Vaccination.given_date == summary_date)
    )
    vaccines_given = vaccinations_result.scalars().all()

    alerts_result = await db.execute(
        select(Alert)
        .join(Beneficiary)
        .join(Household)
        .where(Household.worker_id == worker_id, func.date(Alert.created_at) == summary_date)
    )
    alerts = alerts_result.scalars().all()

    totals = {
        "visits": len(visits),
        "vaccines_given": len(vaccines_given),
        "alerts_raised": len(alerts),
        "urgent_alerts": len([a for a in alerts if a.severity == AlertSeverity.URGENT]),
        "pregnant_women_visited": len([v for v in visits if v.beneficiary.type.value == "PREGNANT_WOMAN"]),
        "children_visited": len([v for v in visits if v.beneficiary.type.value in ["INFANT", "CHILD"]]),
    }

    existing = await db.execute(
        select(ShiftSummary).where(ShiftSummary.worker_id == worker_id, ShiftSummary.summary_date == summary_date)
    )
    summary = existing.scalar_one_or_none()
    if not summary:
        summary = ShiftSummary(worker_id=worker_id, summary_date=summary_date, totals=totals)
        db.add(summary)
    else:
        summary.totals = totals

    await db.flush()
    await db.refresh(summary)

    pdf_buffer = generate_pdf_summary(worker, summary_date, totals, visits, vaccines_given, alerts)
    s3_key = f"summaries/{worker_id}/{summary_date}.pdf"
    from app.pipeline.providers.storage.s3 import get_storage
    from app.core.config import settings
    storage = get_storage()
    storage.put_object(Bucket=settings.s3_bucket, Key=s3_key, Body=pdf_buffer.getvalue(), ContentType="application/pdf")
    
    # Generate appropriate URL based on storage backend
    if settings.effective_storage_backend == "local":
        summary.pdf_url = f"file://{settings.local_storage_path}/{settings.s3_bucket}/{s3_key}"
    else:
        summary.pdf_url = f"{settings.s3_endpoint}/{settings.s3_bucket}/{s3_key}"

    await db.flush()
    return {"id": str(summary.id), "pdf_url": summary.pdf_url, "totals": totals}


def generate_pdf_summary(worker: Worker, summary_date: date, totals: dict, visits, vaccines, alerts) -> io.BytesIO:
    buffer = io.BytesIO()
    c = canvas.Canvas(buffer, pagesize=A4)
    width, height = A4

    c.setFont("Helvetica-Bold", 18)
    c.drawString(2 * cm, height - 2 * cm, "SevaVani - Shift Summary")

    c.setFont("Helvetica", 12)
    c.drawString(2 * cm, height - 3 * cm, f"Worker: {worker.name} ({worker.phone})")
    c.drawString(2 * cm, height - 3.7 * cm, f"Date: {summary_date.strftime('%d %B %Y')}")

    y = height - 5 * cm
    c.setFont("Helvetica-Bold", 14)
    c.drawString(2 * cm, y, "Summary")
    y -= 1 * cm

    c.setFont("Helvetica", 11)
    for key, value in totals.items():
        label = key.replace("_", " ").title()
        c.drawString(2.5 * cm, y, f"{label}: {value}")
        y -= 0.6 * cm

    y -= 0.5 * cm
    c.setFont("Helvetica-Bold", 14)
    c.drawString(2 * cm, y, "Visits")
    y -= 0.8 * cm

    c.setFont("Helvetica", 10)
    for visit in visits[:20]:
        if y < 3 * cm:
            c.showPage()
            y = height - 2 * cm
        c.drawString(2.5 * cm, y, f"- {visit.beneficiary.name} ({visit.beneficiary.type.value})")
        y -= 0.5 * cm

    c.save()
    buffer.seek(0)
    return buffer