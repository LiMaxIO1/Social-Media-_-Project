"""Optional manual admin creation (if you change env vars).

Usage:
docker compose exec backend python -m app.scripts.create_admin
"""

import asyncio
import uuid
from sqlalchemy import select
from fastapi_users.password import PasswordHelper

from app.core.config import settings
from app.core.database import engine, Base, AsyncSessionMaker
import app.infra.db.models  # noqa: F401
from app.infra.db.models.identity import User, Profile

async def main():
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)

    async with AsyncSessionMaker() as session:
        admin_email = settings.ADMIN_EMAIL.lower().strip()
        res = await session.execute(select(User).where(User.email == admin_email))
        if res.scalar_one_or_none():
            print("Admin already exists:", admin_email)
            return

        password_helper = PasswordHelper()
        admin = User(
            id=uuid.uuid4(),
            email=admin_email,
            hashed_password=password_helper.hash(settings.ADMIN_PASSWORD),
            is_active=True,
            is_superuser=True,
            is_verified=True,
        )
        session.add(admin)
        session.add(Profile(user_id=admin.id, nickname=admin_email.split('@')[0], avatar_url=None))
        await session.commit()
        print("Admin created:", admin_email)

if __name__ == "__main__":
    asyncio.run(main())
