import os
import uuid
from pathlib import Path

from fastapi import APIRouter, Depends, File, Form, HTTPException, UploadFile
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_async_session
from app.domains.identity.dependencies import current_active_user
from app.infra.db.models.identity import Profile, User

router = APIRouter(prefix="/profile", tags=["profile"])

MEDIA_DIR = Path(os.getenv("MEDIA_DIR", "/app/media"))
AVATAR_DIR = MEDIA_DIR / "avatars"
AVATAR_DIR.mkdir(parents=True, exist_ok=True)

def _avatar_url(path: str | None) -> str | None:
    if not path:
        return None
    return f"/media/{path}"

def _ensure_unique_nick(existing: set[str], base: str) -> str:
    base = (base or "user").strip() or "user"
    nick = base
    i = 0
    while nick in existing:
        i += 1
        nick = f"{base}{i}"
    return nick

@router.get("/me")
async def get_my_profile(
    session: AsyncSession = Depends(get_async_session),
    user: User = Depends(current_active_user),
):
    res = await session.execute(select(Profile).where(Profile.user_id == user.id))
    p = res.scalar_one_or_none()
    if p is None:
        # DEV safety: create lazily (startup already backfills, but keep endpoint robust)
        res2 = await session.execute(select(Profile.nickname))
        existing = {n for (n,) in res2.all()}
        base = (user.email.split("@")[0] if user.email else "user")
        nick = _ensure_unique_nick(existing, base)
        p = Profile(user_id=user.id, nickname=nick, avatar_url=None)
        session.add(p)
        await session.commit()
        await session.refresh(p)

    return {
        "user_id": str(user.id),
        "email": user.email,
        "nickname": p.nickname,
        "avatar_url": p.avatar_url,
        "is_admin": bool(user.is_superuser),
    }

@router.patch("/me")
async def update_my_profile(
    nickname: str = Form(...),
    session: AsyncSession = Depends(get_async_session),
    user: User = Depends(current_active_user),
):
    nickname = nickname.strip()
    if len(nickname) < 3 or len(nickname) > 50:
        raise HTTPException(status_code=422, detail="Nickname must be 3..50 chars")

    res = await session.execute(select(Profile).where(Profile.user_id == user.id))
    p = res.scalar_one_or_none()
    if p is None:
        p = Profile(user_id=user.id, nickname=nickname, avatar_url=None)
        session.add(p)
        await session.commit()
        await session.refresh(p)
        return {"status": "ok", "nickname": p.nickname}

    # uniqueness check
    res2 = await session.execute(select(Profile).where(Profile.nickname == nickname, Profile.user_id != user.id))
    if res2.scalar_one_or_none() is not None:
        raise HTTPException(status_code=409, detail="Nickname already taken")

    p.nickname = nickname
    await session.commit()
    return {"status": "ok", "nickname": p.nickname}

@router.post("/me/avatar")
async def upload_avatar(
    file: UploadFile = File(...),
    session: AsyncSession = Depends(get_async_session),
    user: User = Depends(current_active_user),
):
    allowed = {"image/png", "image/jpeg", "image/webp", "image/gif"}
    if file.content_type not in allowed:
        raise HTTPException(status_code=415, detail=f"Unsupported file type: {file.content_type}")

    data = await file.read()
    if len(data) > 5 * 1024 * 1024:
        raise HTTPException(status_code=413, detail="File too large (max 5MB)")

    ext = Path(file.filename or "").suffix.lower()[:10] or ".bin"
    filename = f"{uuid.uuid4().hex}{ext}"
    rel_path = f"avatars/{filename}"
    out_path = MEDIA_DIR / rel_path
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_bytes(data)

    res = await session.execute(select(Profile).where(Profile.user_id == user.id))
    p = res.scalar_one_or_none()
    if p is None:
        base = (user.email.split("@")[0] if user.email else "user")
        p = Profile(user_id=user.id, nickname=base, avatar_url=_avatar_url(rel_path))
        session.add(p)
        await session.commit()
        await session.refresh(p)
        return {"status": "ok", "avatar_url": p.avatar_url}

    # remove old avatar file if it was ours under /media/avatars/
    if p.avatar_url and p.avatar_url.startswith("/media/avatars/"):
        old_rel = p.avatar_url.replace("/media/", "", 1)
        old_path = MEDIA_DIR / old_rel
        try:
            if old_path.exists():
                old_path.unlink()
        except Exception:
            pass

    p.avatar_url = _avatar_url(rel_path)
    await session.commit()
    return {"status": "ok", "avatar_url": p.avatar_url}

@router.delete("/me/avatar")
async def delete_avatar(
    session: AsyncSession = Depends(get_async_session),
    user: User = Depends(current_active_user),
):
    res = await session.execute(select(Profile).where(Profile.user_id == user.id))
    p = res.scalar_one_or_none()
    if p is None:
        return {"status": "ok"}

    if p.avatar_url and p.avatar_url.startswith("/media/avatars/"):
        rel = p.avatar_url.replace("/media/", "", 1)
        path = MEDIA_DIR / rel
        try:
            if path.exists():
                path.unlink()
        except Exception:
            pass

    p.avatar_url = None
    await session.commit()
    return {"status": "ok"}
