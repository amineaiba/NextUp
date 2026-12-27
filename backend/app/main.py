import logging
from collections.abc import AsyncGenerator
from contextlib import asynccontextmanager

from fastapi import FastAPI, Request
from fastapi.encoders import jsonable_encoder
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from sqlalchemy.exc import IntegrityError, SQLAlchemyError

from app.core.db import engine
from app.core.exceptions import AppError
from app.core.logging import setup_logging
from app.routers import (
    auth,
    calling,
    counters,
    entries,
    public,
    queues,
    setup,
    staff,
)

setup_logging()
logger = logging.getLogger(__name__)


@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncGenerator[None, None]:
    yield
    await engine.dispose()


app = FastAPI(title="Virtual Queue", lifespan=lifespan)
app.include_router(auth.router)
app.include_router(calling.router)
app.include_router(counters.router)
app.include_router(entries.router)
app.include_router(public.router)
app.include_router(queues.router)
app.include_router(setup.router)
app.include_router(staff.router)


@app.exception_handler(AppError)
async def handle_app_error(request: Request, exc: AppError) -> JSONResponse:
    return JSONResponse(
        status_code=exc.status_code,
        content={"detail": exc.detail},
        headers=exc.headers,
    )


@app.exception_handler(RequestValidationError)
async def handle_validation_error(
    request: Request, exc: RequestValidationError
) -> JSONResponse:
    # FastAPI's own answer echoes the input: a typed password would come back, and
    # a lone surrogate cannot be encoded, which turns the 422 into a 500.
    errors = [
        {key: value for key, value in error.items() if key != "input"}
        for error in exc.errors()
    ]
    return JSONResponse(status_code=422, content={"detail": jsonable_encoder(errors)})


@app.exception_handler(IntegrityError)
async def handle_integrity_error(request: Request, exc: IntegrityError) -> JSONResponse:
    logger.warning("constraint violated on %s", request.url.path, exc_info=exc)
    return JSONResponse(
        status_code=409, content={"detail": "Conflict with existing data"}
    )


@app.exception_handler(SQLAlchemyError)
async def handle_db_error(request: Request, exc: SQLAlchemyError) -> JSONResponse:
    # The traceback goes to the log, never to the client: an error body must
    # not leak SQL or table names.
    logger.exception("database error on %s", request.url.path)
    return JSONResponse(status_code=500, content={"detail": "Database unavailable"})


@app.get("/health")
async def health() -> dict[str, str]:
    return {"status": "ok"}
