import argparse
import asyncio

from sqlalchemy import select

from app.db.models.voice_note import VoiceNote, VoiceNoteStatus
from app.db.models.visit import Visit
from app.db.session import async_session_maker, engine


async def fix_unknown_visits(apply: bool) -> None:
    async with async_session_maker() as db:
        result = await db.execute(
            select(Visit)
            .where(Visit.beneficiary_id.is_(None))
            .order_by(Visit.visit_date)
        )
        visits = result.scalars().all()
        if not visits:
            print("No visits with a NULL beneficiary_id found.")
            return

        voice_notes: dict[str, VoiceNote] = {}
        missing_notes: list[str] = []
        for visit in visits:
            print(
                f"Visit {visit.id}: voice_note_id={visit.voice_note_id or 'none'}"
            )
            if visit.voice_note_id is None:
                missing_notes.append(str(visit.id))
                continue
            voice_note = await db.get(VoiceNote, visit.voice_note_id)
            if voice_note is None:
                missing_notes.append(str(visit.id))
            else:
                voice_notes[str(visit.id)] = voice_note

        if not apply:
            print(f"Dry run: found {len(visits)} visit(s). Re-run with --apply to clean them.")
            return

        if missing_notes:
            raise RuntimeError(
                "Cannot safely move visits without an existing voice note: "
                + ", ".join(missing_notes)
            )

        for visit in visits:
            voice_note = voice_notes[str(visit.id)]
            voice_note.status = VoiceNoteStatus.PENDING_REVIEW
            extraction = dict(voice_note.extraction_json or {})
            extraction["match"] = {"status": "NOT_FOUND", "candidates": []}
            voice_note.extraction_json = extraction
            await db.delete(visit)

        await db.commit()
        print(f"Moved {len(visits)} visit(s) back to pending review and deleted orphan rows.")


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Move visits without beneficiaries back to voice-note review."
    )
    parser.add_argument(
        "--apply",
        action="store_true",
        help="Apply the cleanup. Without this flag, only list affected visits.",
    )
    args = parser.parse_args()
    try:
        asyncio.run(fix_unknown_visits(apply=args.apply))
    finally:
        asyncio.run(engine.dispose())


if __name__ == "__main__":
    main()
