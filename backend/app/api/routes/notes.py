from typing import Annotated

from fastapi import APIRouter, Depends, Query, Response
from sqlalchemy.orm import Session

from app.api.routes.auth import get_current_user
from app.core.database import get_session
from app.models.user import User
from app.schemas.note import NoteCreate, NoteRead, NoteUpdate
from app.services.note_service import NoteService

router = APIRouter(prefix="/api/notes", tags=["notes"])

SessionDep = Annotated[Session, Depends(get_session)]
UserDep = Annotated[User, Depends(get_current_user)]


def get_note_service(session: SessionDep) -> NoteService:
    return NoteService(session)


ServiceDep = Annotated[NoteService, Depends(get_note_service)]


@router.get("", response_model=list[NoteRead])
def list_notes(
    service: ServiceDep,
    user: UserDep,
    q: str = Query(default=""),
) -> list[NoteRead]:
    return service.list_notes(user.id, query=q)


@router.post("", response_model=NoteRead, status_code=201)
def create_note(body: NoteCreate, service: ServiceDep, user: UserDep) -> NoteRead:
    return service.create(user.id, body)


@router.patch("/{note_id}", response_model=NoteRead)
def update_note(note_id: int, body: NoteUpdate, service: ServiceDep, user: UserDep) -> NoteRead:
    return service.update(user.id, note_id, body)


@router.delete("/{note_id}", status_code=204)
def delete_note(note_id: int, service: ServiceDep, user: UserDep) -> Response:
    service.delete(user.id, note_id)
    return Response(status_code=204)
