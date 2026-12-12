from sqlalchemy import delete, select
from sqlalchemy.orm import Session

from app.models.chat import CareerMessage


class ChatRepository:
    def __init__(self, session: Session) -> None:
        self._session = session

    def list_for_profile(self, profile_id: int) -> list[CareerMessage]:
        statement = (
            select(CareerMessage)
            .where(CareerMessage.profile_id == profile_id)
            .order_by(CareerMessage.created_at.asc(), CareerMessage.id.asc())
        )
        return list(self._session.scalars(statement))

    def add(self, message: CareerMessage) -> CareerMessage:
        self._session.add(message)
        self._session.flush()
        return message

    def clear_for_profile(self, profile_id: int) -> None:
        self._session.execute(delete(CareerMessage).where(CareerMessage.profile_id == profile_id))
        self._session.flush()
