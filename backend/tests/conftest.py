from uuid import uuid4

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import delete

from app.main import app
from app.database import SessionLocal
from app.models.user import User
from app.models.workspace import Workspace


@pytest.fixture
def client():
    with TestClient(app) as test_client:
        yield test_client


@pytest.fixture
def project_environment(client):
    suffix = uuid4().hex[:12]
    users = {}
    workspace_id = None
    password = "TestPassword123"

    roles = [
        "owner", "admin", "manager",
        "member", "unassigned", "outsider",
    ]

    try:
        for role in roles:
            email = f"pf-test-{role}-{suffix}@example.com"

            response = client.post("/auth/register", json={
                "full_name": f"Test {role}",
                "email": email,
                "password": password,
            })
            assert response.status_code == 201

            users[role] = {
                "id": response.json()["id"],
                "email": email,
            }

            response = client.post("/auth/login", json={
                "email": email,
                "password": password,
            })
            assert response.status_code == 200

            token = response.json()["access_token"]
            users[role]["token"] = token
            users[role]["headers"] = {
                "Authorization": f"Bearer {token}"
            }

        headers = users["owner"]["headers"]

        response = client.post("/workspaces", headers=headers, json={
            "name": f"Test Workspace {suffix}",
        })
        assert response.status_code == 201

        workspace_id = response.json()["id"]
        workspace_url = f"/workspaces/{workspace_id}"

        for role in ["admin", "manager", "member", "unassigned"]:
            response = client.post(
                f"{workspace_url}/members",
                headers=headers,
                json={
                    "email": users[role]["email"],
                    "role": "admin" if role == "admin" else "member",
                },
            )
            assert response.status_code == 201

        response = client.post(
            f"{workspace_url}/projects",
            headers=headers,
            json={"name": "Test Project"},
        )
        assert response.status_code == 201

        project_id = response.json()["id"]
        project_url = f"{workspace_url}/projects/{project_id}"

        for role in ["manager", "member"]:
            response = client.post(
                f"{project_url}/members",
                headers=headers,
                json={
                    "email": users[role]["email"],
                    "role": role,
                },
            )
            assert response.status_code == 201

        yield {
            "users": users,
            "workspace_id": workspace_id,
            "workspace_url": workspace_url,
            "project_id": project_id,
            "project_url": project_url,
            "planner_url": f"{project_url}/ai-planner",
        }

    finally:
        with SessionLocal() as db:
            if workspace_id is not None:
                db.execute(
                    delete(Workspace).where(
                        Workspace.id == workspace_id
                    )
                )

            user_ids = [user["id"] for user in users.values()]

            if user_ids:
                db.execute(
                    delete(User).where(User.id.in_(user_ids))
                )

            db.commit()


@pytest.fixture
def two_project_environment(client, project_environment):
    context = project_environment.copy()
    headers = context["users"]["owner"]["headers"]

    response = client.patch(
        context["project_url"],
        headers=headers,
        json={"name": "Visible Project"},
    )
    assert response.status_code == 200

    response = client.post(
        f"{context['workspace_url']}/projects",
        headers=headers,
        json={"name": "Restricted Project"},
    )
    assert response.status_code == 201

    restricted_id = response.json()["id"]
    restricted_url = (
        f"{context['workspace_url']}/projects/{restricted_id}"
    )

    projects = []

    for project_id, url in [
        (context["project_id"], context["project_url"]),
        (restricted_id, restricted_url),
    ]:
        response = client.get(
            f"{url}/columns",
            headers=headers,
        )
        assert response.status_code == 200

        projects.append({
            "id": project_id,
            "url": url,
            "columns": {
                column["name"]: column["id"]
                for column in response.json()
            },
        })

    context["client"] = client
    context["accounts"] = context["users"]
    context["projects"] = projects
    context["visible_id"] = context["project_id"]
    context["restricted_id"] = restricted_id
    context["columns"] = projects[0]["columns"]
    context["tasks_url"] = f"{context['project_url']}/tasks"

    return context


@pytest.fixture
def sample_plan_data():
    return {
        "project_summary": "A project management platform for teams.",
        "recommended_first_step": "Define the project requirements.",
        "tasks": [
            {
                "title": "Define requirements",
                "description": "Document all functional requirements.",
                "phase": "Planning",
                "suggested_order": 1,
                "priority": "high",
                "priority_reason": "Requirements guide development.",
            },
            {
                "title": "Implement authentication",
                "description": "Develop secure registration and login.",
                "phase": "Development",
                "suggested_order": 2,
                "priority": "high",
                "priority_reason": "Authentication protects user data.",
            },
            {
                "title": "Test application",
                "description": "Verify all implemented features.",
                "phase": "Testing",
                "suggested_order": 3,
                "priority": "medium",
                "priority_reason": "Testing ensures application quality.",
            },
        ],
    }


@pytest.fixture
def request_data():
    return {
        "project_description": (
            "Build a project management application "
            "with authentication and task management."
        ),
        "task_count": 3,
    }