import uuid
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select

from app.core.database import get_async_session
from app.domains.identity.dependencies import current_active_user
from app.infra.db.models.identity import User, Profile

router = APIRouter(prefix="/admin", tags=["admin"])

def require_admin(user: User):
    if not user.is_superuser:
        raise HTTPException(status_code=403, detail="Admin only")

@router.get("/users")
async def list_users(
    session: AsyncSession = Depends(get_async_session),
    user: User = Depends(current_active_user),
):
    require_admin(user)
    stmt = select(User, Profile).outerjoin(Profile, Profile.user_id == User.id).limit(500)
    res = await session.execute(stmt)
    out = []
    for u, p in res.all():
        out.append({
            "id": str(u.id),
            "email": u.email,
            "is_active": u.is_active,
            "is_superuser": u.is_superuser,
            "is_verified": u.is_verified,
            "nickname": (p.nickname if p else (u.email.split("@")[0] if u.email else "user")),
            "avatar_url": (p.avatar_url if p else None),
        })
    return {"items": out}

@router.patch("/users/{user_id}/active")
async def set_user_active(
    user_id: uuid.UUID,
    active: bool,
    session: AsyncSession = Depends(get_async_session),
    user: User = Depends(current_active_user),
):
    require_admin(user)

    if user_id == user.id:
        raise HTTPException(status_code=400, detail="You can't deactivate yourself")

    res = await session.execute(select(User).where(User.id == user_id))
    target = res.scalar_one_or_none()
    if not target:
        raise HTTPException(status_code=404, detail="User not found")

    target.is_active = active
    await session.commit()
    return {"status": "ok", "id": str(target.id), "is_active": target.is_active}
