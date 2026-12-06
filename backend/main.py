from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from core.config import APP_TITLE, APP_SUBTITLE, APP_VERSION
from backend.routers.analytics import router as analytics_router

app = FastAPI(
    title=f"{APP_TITLE} API",
    description=APP_SUBTITLE,
    version=APP_VERSION,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(analytics_router)


@app.get("/")
def root():
    return {
        "platform": APP_TITLE,
        "subtitle": APP_SUBTITLE,
        "version": APP_VERSION,
        "docs": "/docs",
    }


@app.get("/health")
def health():
    return {"status": "healthy", "service": APP_TITLE}
