# Architecture

ProjectFlow uses a client-server architecture.

## Components

- React provides the user interface.
- FastAPI handles requests and business logic.
- SQLAlchemy manages database operations.
- MySQL stores application data.
- Gemini generates AI suggestions.

## Application Flow

User -> React -> FastAPI -> MySQL

FastAPI -> Gemini API

## AI Workflow

1. The user enters a project description.
2. The backend sends a prompt to Gemini.
3. Gemini returns structured JSON.
4. The backend validates the response.
5. The user reviews the suggested tasks.
6. Approved tasks are saved to the database.

The health advisor uses project metrics to calculate risk
and Gemini to provide recommendations.

## Security

Passwords are hashed using Argon2.
JWT tokens are used for authentication.
Backend permission checks restrict access to workspaces
and projects.

## Database

The main entities are users, workspaces, projects,
columns and tasks.

Membership tables manage workspace and project permissions.