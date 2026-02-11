# Import all SQLAlchemy models here so Base.metadata.create_all sees them.
from app.infra.db.models.identity import User, Profile
from app.infra.db.models.content import Post, Comment, Like, Report
from app.infra.db.models.socialgraph import FriendRequest, Friendship
from app.infra.db.models.messaging import Chat, ChatMember, Message

__all__ = [
    "User","Profile",
    "Post","Comment","Like","Report",
    "FriendRequest","Friendship",
    "Chat","ChatMember","Message",
]
