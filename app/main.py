import os
from contextlib import asynccontextmanager
from fastapi import FastAPI

from app.interfaces.controllers.invoice_controller import router as invoice_router
from app.middleware.auth import verify_token
from app.config.logger import logger


@asynccontextmanager
async def lifespan(app: FastAPI):
    yield


app = FastAPI(
    title="Invoice Service",
    version="1.0.0",
    docs_url="/docs",
    redoc_url="/redoc",
    lifespan=lifespan,
)

app.include_router(invoice_router)


@app.get("/health")
async def health():
    return {"status": "ok", "service": "invoice"}


app.middleware("http")(verify_token)
