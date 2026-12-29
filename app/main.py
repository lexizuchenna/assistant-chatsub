from fastapi import FastAPI

from lib.env import settings

app = FastAPI(title="ChatSub Assistant")


@app.get("/health")
async def health() -> dict[str, str]:
    return {"status": "ok", "service": "assistant", "environment": settings.app_env}
