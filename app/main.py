from fastapi import FastAPI

from app.api.endpoints import router as admissions_router
from app.core.config import APP_NAME, APP_VERSION

app = FastAPI(title=APP_NAME, version=APP_VERSION)
app.include_router(admissions_router)


@app.get("/")
def root() -> dict:
    return {
        "service": APP_NAME,
        "version": APP_VERSION,
        "status": "ok",
    }