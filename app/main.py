
from contextlib import asynccontextmanager
from langgraph.store.postgres import PostgresStore
from pathlib import Path

from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles

from fastapi import FastAPI
from langgraph.checkpoint.postgres import PostgresSaver

from app.api.threads import router
from app.graph.nodes.builder import build_graph
from app.sessions.db import pool

from fastapi import FastAPI, Request

from app.api.auth import router as auth_router
from app.config.settings import settings

@asynccontextmanager
async def lifespan(app):
    pool.open()
    checkpointer = PostgresSaver(pool)
    store=PostgresStore(pool)
    app.state.checkpointer = checkpointer
    app.state.store=store
    app.state.graph = build_graph(checkpointer)
    yield                     
    pool.close()


app = FastAPI(
    title="Healthcare Policy Assistant",
    lifespan=lifespan,
    docs_url=None if settings.env == "prod" else "/docs",
    redoc_url=None,
    openapi_url=None if settings.env == "prod" else "/openapi.json",
)
app.include_router(auth_router)
app.include_router(router)

@app.middleware("http")
async def security_headers(request: Request, call_next):
    response = await call_next(request)
    response.headers["X-Content-Type-Options"] = "nosniff"
    response.headers["X-Frame-Options"] = "DENY"
    response.headers["Referrer-Policy"] = "no-referrer"
    # The docs page loads scripts from a CDN, so it is excluded from the policy
    if not request.url.path.startswith(("/docs", "/openapi")):
        response.headers["Content-Security-Policy"] = (
            "default-src 'self'; script-src 'self' 'unsafe-inline'; "
            "style-src 'self' 'unsafe-inline'; frame-ancestors 'none'"
        )
    return response

STATIC_DIR = Path(__file__).parent / "static"
app.mount("/static", StaticFiles(directory=STATIC_DIR), name="static")


@app.get("/")
def home():
    return FileResponse(STATIC_DIR / "index.html")

@app.get("/health")
def health():
    return {"status": "ok"}