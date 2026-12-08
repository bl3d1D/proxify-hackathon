from sqlalchemy import delete, select
from sqlalchemy.orm import Session

from app.models.note import StudyNote


class NoteRepository:
    def __init__(self, session: Session) -> None:
        self._session = session

    def list_for_profile(self, profile_id: int) -> list[StudyNote]:
        statement = (
            select(StudyNote)
            .where(StudyNote.profile_id == profile_id)
            .order_by(StudyNote.updated_at.desc(), StudyNote.id.desc())
        )
        return list(self._session.scalars(statement))

    def get(self, profile_id: int, note_id: int) -> StudyNote | None:
        statement = select(StudyNote).where(
            StudyNote.id == note_id,
            StudyNote.profile_id == profile_id,
        )
        return self._session.scalar(statement)

    def add(self, note: StudyNote) -> StudyNote:
        self._session.add(note)
        self._session.flush()
        return note

    def delete(self, note: StudyNote) -> None:
        self._session.execute(delete(StudyNote).where(StudyNote.id == note.id))
        self._session.flush()
