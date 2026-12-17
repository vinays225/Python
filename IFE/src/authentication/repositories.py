from sqlalchemy import select
from sqlalchemy.orm import Session

from src.database.models import User


def by_email(db: Session, email: str) -> User | None:
    return db.scalar(select(User).where(User.email == email.lower(), User.deleted_at.is_(None)))


def by_id(db: Session, user_id: int) -> User | None:
    return db.get(User, user_id)

