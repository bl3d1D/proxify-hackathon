"""Study notes and reference links for the signed-in account."""

import json
from datetime import UTC, datetime

from sqlalchemy.orm import Session

from app.core.exceptions import NoteNotFound, ProfileNotFound
from app.models.note import StudyNote
from app.models.profile import Profile
from app.repositories.note_repository import NoteRepository
from app.repositories.profile_repository import ProfileRepository
from app.schemas.note import NoteCreate, NoteLink, NoteRead, NoteUpdate


class NoteService:
    def __init__(self, session: Session) -> None:
        self._session = session
        self._profiles = ProfileRepository(session)
        self._notes = NoteRepository(session)

    def list_notes(self, user_id: int, query: str = "") -> list[NoteRead]:
        profile = self._profile(user_id)
        notes = [self._present(row) for row in self._notes.list_for_profile(profile.id)]
        term = query.strip().casefold()
        if not term:
            return notes
        return [note for note in notes if _matches(note, term)]

    def create(self, user_id: int, body: NoteCreate) -> NoteRead:
        profile = self._profile(user_id)
        now = datetime.now(UTC)
        row = StudyNote(
            profile_id=profile.id,
            title=body.title,
            content=body.content,
            skill_name=body.skill_name,
            links_json=_dump_links(body.links),
            created_at=now,
            updated_at=now,
        )
        self._notes.add(row)
        return self._present(row)

    def update(self, user_id: int, note_id: int, body: NoteUpdate) -> NoteRead:
        profile = self._profile(user_id)
        row = self._notes.get(profile.id, note_id)
        if row is None:
            raise NoteNotFound()
        row.title = body.title
        row.content = body.content
        row.skill_name = body.skill_name
        row.links_json = _dump_links(body.links)
        row.updated_at = datetime.now(UTC)
        self._session.flush()
        return self._present(row)

    def delete(self, user_id: int, note_id: int) -> None:
        profile = self._profile(user_id)
        row = self._notes.get(profile.id, note_id)
        if row is None:
            raise NoteNotFound()
        self._notes.delete(row)

    def _profile(self, user_id: int) -> Profile:
        profile = self._profiles.get_for_user(user_id)
        if profile is None:
            raise ProfileNotFound()
        return profile

    def _present(self, row: StudyNote) -> NoteRead:
        return NoteRead(
            id=row.id,
            title=row.title,
            content=row.content,
            skill_name=row.skill_name,
            links=_load_links(row.links_json),
            created_at=row.created_at,
            updated_at=row.updated_at,
        )


def _dump_links(links: list[NoteLink]) -> str:
    return json.dumps([link.model_dump() for link in links])


def _load_links(raw: str) -> list[NoteLink]:
    if not raw.strip():
        return []
    try:
        items = json.loads(raw)
    except json.JSONDecodeError:
        return []
    if not isinstance(items, list):
        return []
    loaded: list[NoteLink] = []
    for item in items:
        if isinstance(item, dict):
            try:
                loaded.append(NoteLink.model_validate(item))
            except ValueError:
                continue
    return loaded


def _matches(note: NoteRead, term: str) -> bool:
    haystacks = [note.title, note.content, note.skill_name]
    for link in note.links:
        haystacks.append(link.title)
        haystacks.append(link.url)
    return any(term in text.casefold() for text in haystacks)
