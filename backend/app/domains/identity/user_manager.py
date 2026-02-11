import uuid
from typing import Optional
from fastapi import Depends, Request
from fastapi_users import BaseUserManager, UUIDIDMixin

from app.core.config import settings
from app.infra.db.models.identity import User
from app.domains.identity.user_db import get_user_db

class UserManager(UUIDIDMixin, BaseUserManager[User, uuid.UUID]):
    reset_password_token_secret = settings.SECRET
    verification_token_secret = settings.SECRET

    async def on_after_register(self, user: User, request: Optional[Request] = None):
        # later: create Profile, etc.
        pass

async def get_user_manager(user_db=Depends(get_user_db)):
    yield UserManager(user_db)
