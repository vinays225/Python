from datetime import UTC, datetime, timedelta

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from src.authentication.repositories import by_email
from src.core.config import settings
from src.core.security import hash_password, verify_password
from src.database.models import LoginAttempt, User


def validate_password(password: str) -> None:
    if len(password) < settings.password_min_length:
        raise ValueError(f"Password must be at least {settings.password_min_length} characters")


def register_user(db: Session, email: str, display_name: str, password: str) -> User:
    validate_password(password)
    if by_email(db, email):
        raise ValueError("An account with that email already exists")
    user = User(email=email.lower(), display_name=display_name.strip(), password_hash=hash_password(password))
    db.add(user)
    db.commit()
    db.refresh(user)
    return user


def authenticate(db: Session, email: str, password: str, ip: str) -> User | None:
    cutoff = datetime.now(UTC) - timedelta(minutes=15)
    failures = db.scalar(select(func.count()).select_from(LoginAttempt).where(LoginAttempt.identity == email.lower(), LoginAttempt.succeeded.is_(False), LoginAttempt.created_at >= cutoff)) or 0
    if failures >= 5:
        raise PermissionError("Too many failed attempts. Try again later.")
    user = by_email(db, email)
    valid = bool(user and user.is_active and verify_password(password, user.password_hash))
    db.add(LoginAttempt(identity=email.lower(), ip_address=ip, succeeded=valid))
    db.commit()
    return user if valid else None

