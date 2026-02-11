import uuid
from sqlalchemy.orm import Mapped, mapped_column, relationship
from sqlalchemy import ForeignKey, String

from fastapi_users_db_sqlalchemy import SQLAlchemyBaseUserTableUUID
from app.core.database import Base

class User(SQLAlchemyBaseUserTableUUID, Base):
    __tablename__ = "users"

class Profile(Base):
    __tablename__ = "profiles"

    id: Mapped[int] = mapped_column(primary_key=True)
    user_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("users.id"), unique=True, index=True)
    nickname: Mapped[str] = mapped_column(String(50), unique=True, index=True)
    avatar_url: Mapped[str | None] = mapped_column(String(255), nullable=True)

    user = relationship("User")
