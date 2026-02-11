from __future__ import annotations

import uuid
from typing import Sequence

from sqlalchemy import and_, or_, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.infra.db.models.socialgraph import FriendRequest, Friendship

def _order_pair(a: uuid.UUID, b: uuid.UUID) -> tuple[uuid.UUID, uuid.UUID]:
    # Stable ordering to avoid duplicate friendships (A,B) vs (B,A)
    return (a, b) if str(a) < str(b) else (b, a)

class SqlFriendRepository:
    def __init__(self, session: AsyncSession):
        self.session = session

    async def send_request(self, from_user: uuid.UUID, to_user: uuid.UUID) -> FriendRequest:
        if from_user == to_user:
            raise ValueError("Cannot friend yourself")

        u1, u2 = _order_pair(from_user, to_user)

        # already friends?
        res = await self.session.execute(
            select(Friendship).where(and_(Friendship.user1_id == u1, Friendship.user2_id == u2))
        )
        if res.scalar_one_or_none():
            raise ValueError("Already friends")

        # existing pending in either direction?
        res = await self.session.execute(
            select(FriendRequest).where(
                or_(
                    and_(FriendRequest.from_user_id == from_user, FriendRequest.to_user_id == to_user),
                    and_(FriendRequest.from_user_id == to_user, FriendRequest.to_user_id == from_user),
                )
            )
        )
        fr = res.scalar_one_or_none()
        if fr and fr.status == "pending":
            raise ValueError("Request already pending")

        fr = FriendRequest(from_user_id=from_user, to_user_id=to_user, status="pending")
        self.session.add(fr)
        await self.session.commit()
        await self.session.refresh(fr)
        return fr

    async def list_incoming_requests(self, user_id: uuid.UUID) -> Sequence[FriendRequest]:
        res = await self.session.execute(
            select(FriendRequest)
            .where(and_(FriendRequest.to_user_id == user_id, FriendRequest.status == "pending"))
            .order_by(FriendRequest.created_at.desc())
        )
        return res.scalars().all()

    async def accept(self, request_id: int, user_id: uuid.UUID) -> None:
        res = await self.session.execute(select(FriendRequest).where(FriendRequest.id == request_id))
        fr = res.scalar_one_or_none()
        if fr is None:
            raise ValueError("Request not found")
        if fr.to_user_id != user_id:
            raise PermissionError("Not allowed")

        fr.status = "accepted"
        u1, u2 = _order_pair(fr.from_user_id, fr.to_user_id)

        # create friendship if not exists
        res2 = await self.session.execute(
            select(Friendship).where(and_(Friendship.user1_id == u1, Friendship.user2_id == u2))
        )
        if res2.scalar_one_or_none() is None:
            self.session.add(Friendship(user1_id=u1, user2_id=u2))

        await self.session.commit()

    async def decline(self, request_id: int, user_id: uuid.UUID) -> None:
        res = await self.session.execute(select(FriendRequest).where(FriendRequest.id == request_id))
        fr = res.scalar_one_or_none()
        if fr is None:
            raise ValueError("Request not found")
        if fr.to_user_id != user_id:
            raise PermissionError("Not allowed")

        fr.status = "declined"
        await self.session.commit()

    
    async def list_outgoing_requests(self, user_id: uuid.UUID) -> Sequence[FriendRequest]:
        res = await self.session.execute(
            select(FriendRequest)
            .where(and_(FriendRequest.from_user_id == user_id, FriendRequest.status == "pending"))
            .order_by(FriendRequest.created_at.desc())
        )
        return list(res.scalars().all())

    async def cancel_request(self, request_id: int, user_id: uuid.UUID) -> None:
        res = await self.session.execute(select(FriendRequest).where(FriendRequest.id == request_id))
        fr = res.scalar_one_or_none()
        if fr is None:
            raise ValueError("Request not found")
        if fr.from_user_id != user_id:
            raise PermissionError("Not allowed")
        if fr.status != "pending":
            raise ValueError("Request is not pending")
        # Delete row to avoid introducing new statuses
        await self.session.delete(fr)
        await self.session.commit()

    async def remove_friend(self, user_id: uuid.UUID, other_user_id: uuid.UUID) -> None:
        a, b = _order_pair(user_id, other_user_id)
        res = await self.session.execute(
            select(Friendship).where(and_(Friendship.user1_id == a, Friendship.user2_id == b))
        )
        f = res.scalar_one_or_none()
        if f is None:
            raise ValueError("Friendship not found")
        await self.session.delete(f)
        await self.session.commit()


    async def list_friend_ids(self, user_id: uuid.UUID) -> Sequence[uuid.UUID]:
        res = await self.session.execute(
            select(Friendship).where(or_(Friendship.user1_id == user_id, Friendship.user2_id == user_id))
        )
        rows = res.scalars().all()
        out: list[uuid.UUID] = []
        for f in rows:
            out.append(f.user2_id if f.user1_id == user_id else f.user1_id)
        return out
