from fastapi import APIRouter
from app.api.health import router as health_router
from app.api.posts import router as posts_router
from app.api.friends import router as friends_router
from app.api.messages import router as messages_router
from app.api.moderation import router as moderation_router
from app.api.admin import router as admin_router
from app.api.profile import router as profile_router

router = APIRouter()
router.include_router(health_router)
router.include_router(posts_router)
router.include_router(friends_router)
router.include_router(messages_router)
router.include_router(moderation_router)
router.include_router(admin_router)
router.include_router(profile_router)
