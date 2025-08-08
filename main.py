import sys, os
sys.path.append(os.path.dirname(__file__))

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from app.routes import router
from simple_routes import router as simple_router
from app.core.logging import setup_logging
from app.core.api_client import init_api_client, close_api_client
import structlog

setup_logging()
log = structlog.get_logger()

app = FastAPI(title="MCP Scripbox Mutual Fund Server")

# Add CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # Or ["http://localhost:5173"] for stricter security
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

@app.on_event("startup")
async def startup():
    await init_api_client()
    log.info("Scripbox API client initialized")

@app.on_event("shutdown")
async def shutdown():
    await close_api_client()
    log.info("Shutting down MCP Server")

app.include_router(router)
app.include_router(simple_router)

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)