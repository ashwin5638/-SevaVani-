import uuid
from datetime import date, datetime, timezone, timedelta
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from app.db.session import async_session_maker
from app.db.models.worker import Worker, WorkerRole
from app.db.models.household import Household
from app.db.models.beneficiary import Beneficiary, BeneficiaryType
from app.db.models.visit import Visit
from app.db.models.vaccination import Vaccination, VaccinationStatus
from app.core.security import hash_password


async def seed():
    async with async_session_maker() as db:
        worker = await db.execute(select(Worker).where(Worker.phone == "+919876543210"))
        worker = worker.scalar_one_or_none()

        if not worker:
            worker = Worker(
                phone="+919876543210",
                email="asha.devi@sevavani.org",
                hashed_password=hash_password("password123"),
                name="Asha Devi",
                role=WorkerRole.ASHA,
                language="hi",
                village="Rampur",
                district="Gorakhpur",
                state="Uttar Pradesh",
            )
            db.add(worker)
            await db.flush()
        elif not worker.email or not worker.hashed_password:
            worker.email = "asha.devi@sevavani.org"
            worker.hashed_password = hash_password("password123")

        household = await db.execute(select(Household).where(Household.worker_id == worker.id, Household.ward == "Ward 4"))
        household = household.scalar_one_or_none()

        if not household:
            household = Household(
                worker_id=worker.id,
                ward="Ward 4",
                head_of_household="Lakshmi",
                address_note="Near Anganwadi center",
                lat=26.7606,
                lng=83.3732,
            )
            db.add(household)
            await db.flush()

        beneficiaries_data = [
            {
                "name": "Lakshmi",
                "type": BeneficiaryType.PREGNANT_WOMAN,
                "dob": date(1998, 5, 15),
                "lmp_date": date(2026, 3, 1),
                "edd": date(2026, 12, 6),
                "is_high_risk": False,
            },
            {
                "name": "Baby Anand",
                "type": BeneficiaryType.INFANT,
                "dob": date(2026, 6, 15),
                "is_high_risk": False,
            },
        ]

        for b_data in beneficiaries_data:
            existing = await db.execute(
                select(Beneficiary).where(
                    Beneficiary.household_id == household.id,
                    Beneficiary.name == b_data["name"],
                )
            )
            if not existing.scalar_one_or_none():
                beneficiary = Beneficiary(household_id=household.id, **b_data)
                db.add(beneficiary)
                await db.flush()

                if b_data["type"] == BeneficiaryType.INFANT:
                    vaccines = [
                        ("BCG", date.today() - timedelta(days=30), VaccinationStatus.GIVEN),
                        ("OPV0", date.today() - timedelta(days=30), VaccinationStatus.GIVEN),
                        ("HepB1", date.today() - timedelta(days=30), VaccinationStatus.GIVEN),
                        ("Penta1", date.today() + timedelta(days=15), VaccinationStatus.DUE),
                        ("OPV1", date.today() + timedelta(days=15), VaccinationStatus.DUE),
                    ]
                    for vaccine, due, status in vaccines:
                        vacc = Vaccination(
                            beneficiary_id=beneficiary.id,
                            vaccine=vaccine,
                            due_date=due,
                            given_date=date.today() - timedelta(days=30) if status == VaccinationStatus.GIVEN else None,
                            status=status,
                        )
                        db.add(vacc)

        await db.commit()
        print("Seed data created successfully")


if __name__ == "__main__":
    import asyncio
    asyncio.run(seed())