from fastapi import FastAPI, HTTPException, status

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
    dashboard,
    calendar,
    activity,
    ai_planner,
    ai_review,
)


app = FastAPI(
    title="ProjectFlow API",
    version="0.1.0",
)


app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://localhost:5173",
        "http://127.0.0.1:5173",
    ],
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

app.include_router(dashboard.router)

app.include_router(calendar.router)

app.include_router(activity.router)

app.include_router(ai_planner.router)

app.include_router(ai_review.router)


@app.get("/")
def root():

    return {
        "message": "Welcome to ProjectFlow API"
    }


@app.get("/health")
def health():

    return {
        "status": "ok"
    }


@app.get("/health/database")
def database_health():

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

        raise HTTPException(
            status_code=(
                status.HTTP_503_SERVICE_UNAVAILABLE
            ),
            detail="Database connection failed.",
        ) from None