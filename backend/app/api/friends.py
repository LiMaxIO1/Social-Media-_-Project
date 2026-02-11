import uuid
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, or_
from sqlalchemy.orm import aliased

from app.core.database import get_async_session
from app.domains.identity.dependencies import current_active_user
from app.infra.db.models.identity import User, Profile
from app.infra.repositories.friends_repo import SqlFriendRepository
from app.domains.socialgraph.schemas import (
    UserBrief, UserSearchResponse, FriendRequestRead, FriendRequestsResponse, FriendsListResponse
)

router = APIRouter(prefix="/friends", tags=["friends"])

async def _brief_by_ids(session: AsyncSession, ids: list[uuid.UUID]):
    if not ids:
        return {}
    prof = aliased(Profile)
    res = await session.execute(
        select(User, prof).join(prof, prof.user_id == User.id).where(User.id.in_(ids))
    )
    m = {}
    for u, p in res.all():
        m[u.id] = UserBrief(id=u.id, email=u.email, nickname=p.nickname or "", avatar_url=p.avatar_url)
    return m

@router.get("/users/search", response_model=UserSearchResponse)
async def search_users(
    q: str,
    session: AsyncSession = Depends(get_async_session),
    user: User = Depends(current_active_user),
):
    q = q.strip()
    if len(q) < 2:
        return UserSearchResponse(items=[])

    # OUTER JOIN so users without Profile are still discoverable by email.
    stmt = (
        select(User, Profile)
        .outerjoin(Profile, Profile.user_id == User.id)
        .where(or_(User.email.ilike(f"%{q}%"), Profile.nickname.ilike(f"%{q}%")))
        .limit(20)
    )
    res = await session.execute(stmt)
    items: list[UserBrief] = []
    for u, p in res.all():
        if u.id == user.id:
            continue
        nickname = (p.nickname if p is not None else (u.email.split("@")[0] if u.email else "user"))
        avatar_url = (p.avatar_url if p is not None else None)
        items.append(UserBrief(id=u.id, email=u.email, nickname=nickname, avatar_url=avatar_url))
    return UserSearchResponse(items=items)

@router.post("/requests/send")
async def send_request(
    to_user_id: uuid.UUID,
    session: AsyncSession = Depends(get_async_session),
    user: User = Depends(current_active_user),
):
    repo = SqlFriendRepository(session)
    try:
        fr = await repo.send_request(from_user=user.id, to_user=to_user_id)
        return {"status": "ok", "request_id": fr.id}
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))

@router.get("/requests/incoming", response_model=FriendRequestsResponse)
async def incoming_requests(
    session: AsyncSession = Depends(get_async_session),
    user: User = Depends(current_active_user),
):
    repo = SqlFriendRepository(session)
    reqs = await repo.list_incoming_requests(user.id)
    return FriendRequestsResponse(
        items=[
            FriendRequestRead(
                id=r.id,
                from_user_id=r.from_user_id,
                to_user_id=r.to_user_id,
                status=r.status,
                created_at=r.created_at,
            )
            for r in reqs
        ]
    )


@router.get("/requests/outgoing", response_model=FriendRequestsResponse)
async def outgoing_requests(
    session: AsyncSession = Depends(get_async_session),
    user: User = Depends(current_active_user),
):
    repo = SqlFriendRepository(session)
    reqs = await repo.list_outgoing_requests(user.id)
    from_map = await _brief_by_ids(session, [r.from_user_id for r in reqs])
    to_map = await _brief_by_ids(session, [r.to_user_id for r in reqs])
    return FriendRequestsResponse(
        items=[
            FriendRequestRead(
                id=r.id,
                from_user_id=r.from_user_id,
                to_user_id=r.to_user_id,
                status=r.status,
                created_at=r.created_at,
                from_user=from_map.get(r.from_user_id),
                to_user=to_map.get(r.to_user_id),
            )
            for r in reqs
        ]
    )

@router.delete("/requests/{request_id}")
async def cancel_request(
    request_id: int,
    session: AsyncSession = Depends(get_async_session),
    user: User = Depends(current_active_user),
):
    repo = SqlFriendRepository(session)
    try:
        await repo.cancel_request(request_id=request_id, user_id=user.id)
        return {"status": "ok"}
    except PermissionError:
        raise HTTPException(status_code=403, detail="Not allowed")
    except ValueError as e:
        raise HTTPException(status_code=404, detail=str(e))

@router.get("/list", response_model=FriendsListResponse)
async def list_friends(
    session: AsyncSession = Depends(get_async_session),
    user: User = Depends(current_active_user),
):
    repo = SqlFriendRepository(session)
    ids = list(await repo.list_friend_ids(user.id))
    mapping = await _brief_by_ids(session, ids)
    return FriendsListResponse(items=[mapping[i] for i in ids if i in mapping])

@router.delete("/{other_user_id}")
async def remove_friend(
    other_user_id: uuid.UUID,
    session: AsyncSession = Depends(get_async_session),
    user: User = Depends(current_active_user),
):
    repo = SqlFriendRepository(session)
    try:
        await repo.remove_friend(user_id=user.id, other_user_id=other_user_id)
        return {"status": "ok"}
    except ValueError as e:
        raise HTTPException(status_code=404, detail=str(e))


@router.post("/requests/{request_id}/accept")
async def accept_request(
    request_id: int,
    session: AsyncSession = Depends(get_async_session),
    user: User = Depends(current_active_user),
):
    repo = SqlFriendRepository(session)
    try:
        await repo.accept(request_id=request_id, user_id=user.id)
        return {"status": "ok"}
    except PermissionError:
        raise HTTPException(status_code=403, detail="Not allowed")
    except ValueError as e:
        raise HTTPException(status_code=404, detail=str(e))

@router.post("/requests/{request_id}/decline")
async def decline_request(
    request_id: int,
    session: AsyncSession = Depends(get_async_session),
    user: User = Depends(current_active_user),
):
    repo = SqlFriendRepository(session)
    try:
        await repo.decline(request_id=request_id, user_id=user.id)
        return {"status": "ok"}
    except PermissionError:
        raise HTTPException(status_code=403, detail="Not allowed")
    except ValueError as e:
        raise HTTPException(status_code=404, detail=str(e))
