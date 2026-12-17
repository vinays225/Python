import os
import sys

from sqlalchemy import select

from src.authentication.services import validate_password
from src.core.security import hash_password
from src.database.models import Role, User, Workspace, WorkspaceMember
from src.database.session import SessionLocal


def main() -> None:
    password = os.getenv("SEED_ADMIN_PASSWORD")
    if not password: raise SystemExit("SEED_ADMIN_PASSWORD is required")
    validate_password(password)
    email = os.getenv("SEED_ADMIN_EMAIL", "admin@ife.local").lower()
    with SessionLocal() as db:
        if db.scalar(select(User).where(User.email == email)): raise SystemExit(f"User {email} already exists")
        user = User(email=email, display_name="IFE Administrator", password_hash=hash_password(password), role=Role.ADMIN, is_super_admin=True)
        db.add(user); db.flush()
        workspace = db.scalar(select(Workspace).where(Workspace.slug == "default"))
        if not workspace: workspace = Workspace(name="Default Workspace", slug="default"); db.add(workspace); db.flush()
        db.add(WorkspaceMember(workspace_id=workspace.id, user_id=user.id, is_admin=True)); db.commit()
    print(f"Created super-admin {email}")


if __name__ == "__main__": main()

