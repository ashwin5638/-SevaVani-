from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func
from sqlalchemy.orm import selectinload
from datetime import date, timedelta
from app.db.models.vaccination import Vaccination, VaccinationStatus
from app.db.models.visit import Visit
from app.db.models.beneficiary import Beneficiary
from app.db.models.household import Household
from app.db.models.worker import Worker
from app.pipeline.providers.push.fcm import send_push_notification


async def schedule_visit_reminders(db: AsyncSession):
    today = date.today()
    tomorrow = today + timedelta(days=1)

    result = await db.execute(
        select(Visit)
        .options(selectinload(Visit.beneficiary).selectinload(Beneficiary.household).selectinload(Household.worker))
        .where(Visit.next_visit_date == tomorrow)
    )
    visits = result.scalars().all()

    for visit in visits:
        worker = visit.beneficiary.household.worker
        await send_push_notification(
            worker_id=worker.id,
            title="Visit Reminder",
            body=f"Visit {visit.beneficiary.name} tomorrow",
            data={"type": "visit_reminder", "visit_id": str(visit.id)},
        )


async def schedule_vaccine_reminders(db: AsyncSession):
    today = date.today()
    tomorrow = today + timedelta(days=1)

    result = await db.execute(
        select(Vaccination)
        .options(
            selectinload(Vaccination.beneficiary).selectinload(Beneficiary.household).selectinload(Household.worker)
        )
        .where(Vaccination.status == VaccinationStatus.DUE, Vaccination.due_date == tomorrow)
    )
    vaccinations = result.scalars().all()

    for vacc in vaccinations:
        worker = vacc.beneficiary.household.worker
        await send_push_notification(
            worker_id=worker.id,
            title="Vaccine Due",
            body=f"{vacc.vaccine} due for {vacc.beneficiary.name} tomorrow",
            data={"type": "vaccine_reminder", "vaccination_id": str(vacc.id)},
        )


async def send_alert_notification(db: AsyncSession, alert):
    from app.db.models.worker import DeviceToken

    result = await db.execute(
        select(DeviceToken).where(DeviceToken.worker_id == alert.beneficiary.household.worker_id)
    )
    tokens = [t.token for t in result.scalars().all()]

    if not tokens:
        return

    await send_push_notification(
        worker_id=alert.beneficiary.household.worker_id,
        title=f"Alert: {alert.severity.value}",
        body=alert.message_key,
        data={"type": "alert", "alert_id": str(alert.id)},
    )