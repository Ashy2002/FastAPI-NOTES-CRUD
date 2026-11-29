from contextlib import asynccontextmanager

from fastapi import FastAPI

from app.config import get_settings
from app.database import engine, init_db
from app.routers import auth, notes


@asynccontextmanager
async def lifespan(app: FastAPI):
    init_db()  # create tables on startup
    yield
    engine.dispose()


app = FastAPI(
    title=get_settings().app_name,
    description="Notes API with JWT authentication, tags, search and pagination.",
    version="2.0.0",
    lifespan=lifespan,
)
app.include_router(auth.router)
app.include_router(notes.router)


@app.get("/health", tags=["meta"])
def health():
    """Used by Docker / hosting platforms to check the app is alive."""
    return {"status": "ok"}
