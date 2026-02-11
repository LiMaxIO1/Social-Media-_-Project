import uuid

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import and_, desc, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_async_session
from app.domains.identity.dependencies import current_active_user
from app.domains.messaging.schemas import ChatRead, ChatList, CreateChatResponse, MessageRead, MessageList
from app.domains.socialgraph.schemas import UserBrief
from app.infra.db.models.identity import Profile, User
from app.infra.db.models.messaging import ChatMember, Message
from app.infra.repositories.messaging_repo import SqlChatRepository, SqlMessageRepository

router = APIRouter(prefix="/messages", tags=["messages"])

async def _user_brief_by_id(session: AsyncSession, user_id: uuid.UUID) -> UserBrief | None:
    res = await session.execute(
        select(User, Profile)
        .outerjoin(Profile, Profile.user_id == User.id)
        .where(User.id == user_id)
    )
    row = res.first()
    if not row:
        return None
    u, p = row
    nickname = (p.nickname if p is not None and p.nickname else (u.email.split("@")[0] if u.email else "user"))
    avatar_url = (p.avatar_url if p is not None else None)
    return UserBrief(id=u.id, email=u.email, nickname=nickname, avatar_url=avatar_url)

async def _chat_last_message(session: AsyncSession, chat_id: int) -> Message | None:
    res = await session.execute(
        select(Message).where(Message.chat_id == chat_id).order_by(desc(Message.created_at)).limit(1)
    )
    return res.scalar_one_or_none()

async def _ensure_member(session: AsyncSession, chat_id: int, user_id: uuid.UUID) -> None:
    res = await session.execute(
        select(ChatMember).where(and_(ChatMember.chat_id == chat_id, ChatMember.user_id == user_id))
    )
    if res.scalar_one_or_none() is None:
        raise PermissionError("Not a member")


@router.post("/chats/with/{other_user_id}", response_model=CreateChatResponse)
async def get_or_create_chat(
    other_user_id: uuid.UUID,
    session: AsyncSession = Depends(get_async_session),
    user: User = Depends(current_active_user),
):
    repo = SqlChatRepository(session)
    try:
        chat = await repo.get_or_create_1to1(user.id, other_user_id)
        members = await repo.list_chat_member_ids(chat.id)

        other = await _user_brief_by_id(session, other_user_id)
        last = await _chat_last_message(session, chat.id)

        return CreateChatResponse(
            chat=ChatRead(
                id=chat.id,
                member_ids=list(members),
                other_user=other,
                last_message_text=(last.text if last else None),
                last_message_at=(last.created_at if last else None),
            )
        )
    except PermissionError as e:
        raise HTTPException(status_code=403, detail=str(e))


@router.get("/chats", response_model=ChatList)
async def list_chats(
    session: AsyncSession = Depends(get_async_session),
    user: User = Depends(current_active_user),
):
    repo = SqlChatRepository(session)
    chat_ids = await repo.list_chats(user.id)

    items: list[ChatRead] = []
    for cid in chat_ids:
        members = await repo.list_chat_member_ids(cid)
        other_id = next((mid for mid in members if mid != user.id), None)
        other = await _user_brief_by_id(session, other_id) if other_id else None
        last = await _chat_last_message(session, cid)

        items.append(
            ChatRead(
                id=cid,
                member_ids=list(members),
                other_user=other,
                last_message_text=(last.text if last else None),
                last_message_at=(last.created_at if last else None),
            )
        )

    items.sort(key=lambda c: c.last_message_at or c.id, reverse=True)
    return ChatList(items=items)


@router.get("/chats/{chat_id}", response_model=ChatRead)
async def get_chat(
    chat_id: int,
    session: AsyncSession = Depends(get_async_session),
    user: User = Depends(current_active_user),
):
    try:
        await _ensure_member(session, chat_id, user.id)
    except PermissionError as e:
        raise HTTPException(status_code=403, detail=str(e))

    repo = SqlChatRepository(session)
    members = await repo.list_chat_member_ids(chat_id)
    other_id = next((mid for mid in members if mid != user.id), None)
    other = await _user_brief_by_id(session, other_id) if other_id else None
    last = await _chat_last_message(session, chat_id)
    return ChatRead(
        id=chat_id,
        member_ids=list(members),
        other_user=other,
        last_message_text=(last.text if last else None),
        last_message_at=(last.created_at if last else None),
    )


@router.get("/chats/{chat_id}/messages", response_model=MessageList)
async def list_messages(
    chat_id: int,
    limit: int = 50,
    offset: int = 0,
    session: AsyncSession = Depends(get_async_session),
    user: User = Depends(current_active_user),
):
    repo = SqlMessageRepository(session)
    try:
        msgs = await repo.list_messages(chat_id, user.id, limit, offset)
        return MessageList(
            items=[
                MessageRead(
                    id=m.id,
                    chat_id=m.chat_id,
                    sender_id=m.sender_id,
                    text=m.text,
                    created_at=m.created_at,
                )
                for m in msgs
            ],
            limit=limit,
            offset=offset,
        )
    except PermissionError as e:
        raise HTTPException(status_code=403, detail=str(e))


@router.post("/chats/{chat_id}/messages", response_model=MessageRead)
async def send_message(
    chat_id: int,
    text: str,
    session: AsyncSession = Depends(get_async_session),
    user: User = Depends(current_active_user),
):
    repo = SqlMessageRepository(session)
    try:
        m = await repo.send(chat_id, user.id, text)
        return MessageRead(id=m.id, chat_id=m.chat_id, sender_id=m.sender_id, text=m.text, created_at=m.created_at)
    except PermissionError as e:
        raise HTTPException(status_code=403, detail=str(e))
