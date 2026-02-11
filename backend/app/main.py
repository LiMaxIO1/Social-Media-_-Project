import uuid
import os
from pathlib import Path
from fastapi import FastAPI
from fastapi.staticfiles import StaticFiles
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy import select
from fastapi_users.password import PasswordHelper

from app.core.config import settings
from app.core.database import engine, Base, AsyncSessionMaker
from app.api.router import router as api_router

# ensure models are imported before create_all
import app.infra.db.models  # noqa: F401

from app.infra.db.models.identity import User, Profile
from app.domains.identity.dependencies import fastapi_users
from app.domains.identity.schemas import UserRead, UserCreate, UserUpdate
from app.domains.identity.auth import auth_backend

app = FastAPI(title="Social Media API")

MEDIA_DIR = Path(os.environ.get("MEDIA_DIR", "/data/media"))
MEDIA_DIR.mkdir(parents=True, exist_ok=True)
app.mount("/media", StaticFiles(directory=str(MEDIA_DIR)), name="media")


app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(api_router, prefix="/api")

app.include_router(
    fastapi_users.get_auth_router(auth_backend),
    prefix="/api/auth/jwt",
    tags=["auth"],
)
app.include_router(
    fastapi_users.get_register_router(UserRead, UserCreate),
    prefix="/api/auth",
    tags=["auth"],
)
app.include_router(
    fastapi_users.get_users_router(UserRead, UserUpdate),
    prefix="/api/users",
    tags=["users"],
)

@app.on_event("startup")
async def on_startup():
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)

    # ensure admin exists
    async with AsyncSessionMaker() as session:
        admin_email = settings.ADMIN_EMAIL.lower().strip()
        res = await session.execute(select(User).where(User.email == admin_email))
        existing = res.scalar_one_or_none()
        password_helper = PasswordHelper()
        if existing is None:
            admin = User(
                id=uuid.uuid4(),
                email=admin_email,
                hashed_password=password_helper.hash(settings.ADMIN_PASSWORD),
                is_active=True,
                is_superuser=True,
                is_verified=True,
            )
            session.add(admin)
            session.add(Profile(user_id=admin.id, nickname=admin_email.split("@")[0], avatar_url=None))
            await session.commit()
        else:
            # DEV safety: keep admin login consistent across rebuilds/volumes
            existing.is_superuser = True
            existing.is_active = True
            existing.is_verified = True
            existing.hashed_password = password_helper.hash(settings.ADMIN_PASSWORD)
            await session.commit()


    # Backfill missing profiles (DEV safety): if users were created before Profile hook existed,
    # they should still be searchable and have a nickname.
    async with AsyncSessionMaker() as session:
        # find users without profile
        stmt = (
            select(User)
            .outerjoin(Profile, Profile.user_id == User.id)
            .where(Profile.user_id.is_(None))
        )
        res = await session.execute(stmt)
        missing = res.scalars().all()

        if missing:
            existing_nicks = set()
            # load existing nicknames to avoid extra queries
            res2 = await session.execute(select(Profile.nickname))
            for (nick,) in res2.all():
                existing_nicks.add(nick)

            for u in missing:
                base = (u.email.split("@")[0] if u.email else "user").strip() or "user"
                nick = base
                i = 0
                while nick in existing_nicks:
                    i += 1
                    nick = f"{base}{i}"
                existing_nicks.add(nick)
                session.add(Profile(user_id=u.id, nickname=nick, avatar_url=None))
            await session.commit()
