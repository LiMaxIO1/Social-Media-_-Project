import uuid
from fastapi_users import FastAPIUsers

from app.infra.db.models.identity import User
from app.domains.identity.user_manager import get_user_manager
from app.domains.identity.auth import auth_backend

fastapi_users = FastAPIUsers[User, uuid.UUID](get_user_manager, [auth_backend])

current_active_user = fastapi_users.current_user(active=True)
current_superuser = fastapi_users.current_user(active=True, superuser=True)
