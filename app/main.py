from fastapi import FastAPI
from app.api.health import router as health_router
from app.api.metadata import router as metadata_router
from app.api.context import router as context_router
from app.api.tick import router as tick_router
from app.api.reply import router as reply_router

app = FastAPI(title="Vera Merchant AI Assistant API", version="1.0.0")

# Register all API endpoints with /v1 prefix
app.include_router(health_router, prefix="/v1", tags=["Health"])
app.include_router(metadata_router, prefix="/v1", tags=["Metadata"])
app.include_router(context_router, prefix="/v1", tags=["Context"])
app.include_router(tick_router, prefix="/v1", tags=["Tick"])
app.include_router(reply_router, prefix="/v1", tags=["Reply"])
