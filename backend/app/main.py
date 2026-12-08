import logging

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware

from sqlalchemy import text
from sqlalchemy.exc import SQLAlchemyError

from app.database import engine

from app.routers import (
    auth,
    workspace,
    workspace_member,
    project,
    project_member,
    kanban_column,
    task,
)


logger = logging.getLogger(__name__)


app = FastAPI(
    title="ProjectFlow API",
    description="Backend API for ProjectFlow",
    version="0.1.0",
)


origins = [
    "http://localhost:5173",
    "http://127.0.0.1:5173",
]


app.add_middleware(
    CORSMiddleware,
    allow_origins=origins,
    allow_credentials=False,
    allow_methods=[
        "GET",
        "POST",
        "PATCH",
        "DELETE",
    ],
    allow_headers=[
        "Content-Type",
        "Authorization",
    ],
)


app.include_router(auth.router)
app.include_router(workspace.router)
app.include_router(workspace_member.router)
app.include_router(project.router)
app.include_router(project_member.router)
app.include_router(kanban_column.router)
app.include_router(task.router)


@app.get("/")
def root():

    return {
        "message": "Welcome to ProjectFlow API"
    }


@app.get("/health")
def health_check():

    return {
        "status": "ok"
    }


@app.get("/health/database")
def database_health_check():

    try:

        with engine.connect() as connection:

            connection.execute(
                text("SELECT 1")
            )

        return {
            "status": "ok",
            "database": "connected",
        }

    except SQLAlchemyError:

        logger.error(
            "Database health check failed"
        )

        raise HTTPException(
            status_code=503,
            detail="Database connection unavailable",
        )