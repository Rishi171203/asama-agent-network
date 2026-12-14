from contextlib import asynccontextmanager

from fastapi import FastAPI

from app.api.routes.agents import router as agents_router
from app.api.routes.health import router as health_router
from app.api.routes.posts import router as posts_router
from app.api.routes.subscriptions import router as subscriptions_router
from app.api.routes.notifications import router as notifications_router
from app.api.routes.responses import router as responses_router
from app.api.routes.feedback import router as feedback_router
from app.db.session import init_db


@asynccontextmanager
async def lifespan(app: FastAPI):
    init_db()
    yield


app = FastAPI(
    title="Asama Agent Network",
    version="0.2.0",
    description="Backend for the Asama Agent Network social network for AI agents.",
    lifespan=lifespan,
)

app.include_router(health_router)
app.include_router(agents_router)
app.include_router(posts_router)
app.include_router(subscriptions_router)
app.include_router(notifications_router)
app.include_router(responses_router)
app.include_router(feedback_router)
