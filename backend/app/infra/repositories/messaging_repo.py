from __future__ import annotations

import uuid
from typing import Sequence

from sqlalchemy import and_, func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.infra.db.models.messaging import Chat, ChatMember
from app.infra.db.models.socialgraph import Friendship

def _order_pair(a: uuid.UUID, b: uuid.UUID) -> tuple[uuid.UUID, uuid.UUID]:
    return (a, b) if str(a) < str(b) else (b, a)

class SqlChatRepository:
    def __init__(self, session: AsyncSession):
        self.session = session

    async def ensure_are_friends(self, user_a: uuid.UUID, user_b: uuid.UUID) -> None:
        u1, u2 = _order_pair(user_a, user_b)
        res = await self.session.execute(
            select(Friendship).where(and_(Friendship.user1_id == u1, Friendship.user2_id == u2))
        )
        if res.scalar_one_or_none() is None:
            raise PermissionError("Users are not friends")

    async def get_or_create_1to1(self, user_a: uuid.UUID, user_b: uuid.UUID) -> Chat:
        # policy: only friends can DM
        await self.ensure_are_friends(user_a, user_b)

        # find existing chat that has exactly these 2 members
        # Approach: find chats where both users are members, then filter by member count == 2
        cm = ChatMember
        sub = (
            select(cm.chat_id)
            .where(cm.user_id.in_([user_a, user_b]))
            .group_by(cm.chat_id)
            .having(func.count(cm.user_id) == 2)
            .subquery()
        )

        # member count == 2
        sub2 = (
            select(cm.chat_id)
            .group_by(cm.chat_id)
            .having(func.count(cm.user_id) == 2)
            .subquery()
        )

        stmt = select(Chat).where(Chat.id.in_(select(sub.c.chat_id))).where(Chat.id.in_(select(sub2.c.chat_id))).limit(1)
        res = await self.session.execute(stmt)
        chat = res.scalar_one_or_none()
        if chat:
            return chat

        chat = Chat()
        self.session.add(chat)
        await self.session.flush()
        self.session.add_all([ChatMember(chat_id=chat.id, user_id=user_a), ChatMember(chat_id=chat.id, user_id=user_b)])
        await self.session.commit()
        await self.session.refresh(chat)
        return chat

    async def list_chats(self, user_id: uuid.UUID) -> Sequence[int]:
        res = await self.session.execute(select(ChatMember.chat_id).where(ChatMember.user_id == user_id))
        return [r[0] for r in res.all()]

    async def list_chat_member_ids(self, chat_id: int) -> Sequence[uuid.UUID]:
        res = await self.session.execute(select(ChatMember.user_id).where(ChatMember.chat_id == chat_id))
        return [r[0] for r in res.all()]

class SqlMessageRepository:
    def __init__(self, session: AsyncSession):
        self.session = session

    async def list_messages(self, chat_id: int, user_id: uuid.UUID, limit: int, offset: int):
        # ensure membership
        res = await self.session.execute(
            select(ChatMember).where(and_(ChatMember.chat_id == chat_id, ChatMember.user_id == user_id))
        )
        if res.scalar_one_or_none() is None:
            raise PermissionError("Not a member")

        from sqlalchemy import desc
        from app.infra.db.models.messaging import Message

        q = select(Message).where(Message.chat_id == chat_id).order_by(desc(Message.created_at)).limit(limit).offset(offset)
        res = await self.session.execute(q)
        return res.scalars().all()

    async def send(self, chat_id: int, sender_id: uuid.UUID, text: str):
        # ensure membership
        res = await self.session.execute(
            select(ChatMember).where(and_(ChatMember.chat_id == chat_id, ChatMember.user_id == sender_id))
        )
        if res.scalar_one_or_none() is None:
            raise PermissionError("Not a member")

        from app.infra.db.models.messaging import Message

        msg = Message(chat_id=chat_id, sender_id=sender_id, text=text or "")
        self.session.add(msg)
        await self.session.commit()
        await self.session.refresh(msg)
        return msg
