from datetime import date, timedelta
from uuid import uuid4

import pytest

from fastapi.testclient import TestClient
from sqlalchemy import delete

from app.main import app
from app.database import SessionLocal
from app.models.user import User
from app.models.workspace import Workspace


@pytest.fixture
def dashboard_setup():

    client = TestClient(app)

    suffix = uuid4().hex[:12]

    accounts = {}

    user_ids = []

    workspace_id = None

    try:

        for role in ["owner", "member", "outsider"]:

            email = f"dashboard-{role}-{suffix}@example.com"

            response = client.post(
                "/auth/register",
                json={
                    "full_name": f"Dashboard {role}",
                    "email": email,
                    "password": "TemporaryTestPassword123",
                },
            )

            assert response.status_code == 201

            user_id = response.json()["id"]

            user_ids.append(user_id)

            response = client.post(
                "/auth/login",
                json={
                    "email": email,
                    "password": "TemporaryTestPassword123",
                },
            )

            assert response.status_code == 200

            token = response.json()["access_token"]

            accounts[role] = {
                "id": user_id,
                "email": email,
                "headers": {
                    "Authorization": f"Bearer {token}",
                },
            }

        headers = accounts["owner"]["headers"]

        response = client.post(
            "/workspaces",
            headers=headers,
            json={
                "name": "Dashboard Test Workspace",
            },
        )

        assert response.status_code == 201

        workspace_id = response.json()["id"]

        workspace_url = f"/workspaces/{workspace_id}"

        response = client.post(
            f"{workspace_url}/members",
            headers=headers,
            json={
                "email": accounts["member"]["email"],
                "role": "member",
            },
        )

        assert response.status_code == 201

        projects = []

        for name in ["Visible Project", "Restricted Project"]:

            response = client.post(
                f"{workspace_url}/projects",
                headers=headers,
                json={"name": name},
            )

            assert response.status_code == 201

            project_id = response.json()["id"]

            project_url = (
                f"{workspace_url}/projects/{project_id}"
            )

            response = client.get(
                f"{project_url}/columns",
                headers=headers,
            )

            assert response.status_code == 200

            columns = {
                column["name"]: column["id"]
                for column in response.json()
            }

            projects.append({
                "id": project_id,
                "url": project_url,
                "columns": columns,
            })

        visible_project = projects[0]

        response = client.post(
            f"{visible_project['url']}/members",
            headers=headers,
            json={
                "email": accounts["member"]["email"],
                "role": "member",
            },
        )

        assert response.status_code == 201

        yesterday = (
            date.today() - timedelta(days=1)
        ).isoformat()

        tasks = [

            {
                "title": "Overdue assigned task",
                "column_id": visible_project["columns"]["To Do"],
                "assignee_id": accounts["member"]["id"],
                "priority": "high",
                "deadline": yesterday,
            },

            {
                "title": "Completed assigned task",
                "column_id": visible_project["columns"]["Done"],
                "assignee_id": accounts["member"]["id"],
                "priority": "medium",
                "deadline": yesterday,
            },

        ]

        for task in tasks:

            response = client.post(
                f"{visible_project['url']}/tasks",
                headers=headers,
                json=task,
            )

            assert response.status_code == 201

        restricted_project = projects[1]

        response = client.post(
            f"{restricted_project['url']}/tasks",
            headers=headers,
            json={
                "title": "Restricted task",
                "column_id": restricted_project["columns"]["To Do"],
                "priority": "low",
            },
        )

        assert response.status_code == 201

        yield {
            "client": client,
            "accounts": accounts,
            "projects": projects,
        }

    finally:

        try:

            with SessionLocal() as db:

                if workspace_id is not None:

                    db.execute(
                        delete(Workspace).where(
                            Workspace.id == workspace_id
                        )
                    )

                if user_ids:

                    db.execute(
                        delete(User).where(
                            User.id.in_(user_ids)
                        )
                    )

                db.commit()

        finally:

            client.close()


def read_dashboard(setup, role):

    response = setup["client"].get(
        "/dashboard",
        headers=setup["accounts"][role]["headers"],
    )

    assert response.status_code == 200

    return response.json()


def test_owner_can_view_all_projects(dashboard_setup):

    dashboard = read_dashboard(
        dashboard_setup,
        "owner",
    )

    summary = dashboard["summary"]

    assert summary["total_workspaces"] == 1
    assert summary["total_projects"] == 2
    assert summary["total_tasks"] == 3


def test_member_only_sees_assigned_projects(dashboard_setup):

    dashboard = read_dashboard(
        dashboard_setup,
        "member",
    )

    assert dashboard["summary"]["total_projects"] == 1

    assert dashboard["summary"]["total_tasks"] == 2

    assert len(dashboard["projects"]) == 1

    assert dashboard["projects"][0]["project_id"] == (
        dashboard_setup["projects"][0]["id"]
    )


def test_outsider_cannot_view_workspace_data(dashboard_setup):

    dashboard = read_dashboard(
        dashboard_setup,
        "outsider",
    )

    assert dashboard["summary"]["total_workspaces"] == 0
    assert dashboard["summary"]["total_projects"] == 0
    assert dashboard["summary"]["total_tasks"] == 0

    assert dashboard["projects"] == []
    assert dashboard["my_tasks"] == []


def test_dashboard_completion_statistics(dashboard_setup):

    dashboard = read_dashboard(
        dashboard_setup,
        "member",
    )

    summary = dashboard["summary"]

    assert summary["completed_tasks"] == 1
    assert summary["pending_tasks"] == 1
    assert summary["completion_percentage"] == 50.0


def test_completed_tasks_are_not_overdue(dashboard_setup):

    dashboard = read_dashboard(
        dashboard_setup,
        "member",
    )

    assert dashboard["summary"]["overdue_tasks"] == 1


def test_my_tasks_only_contains_assigned_tasks(dashboard_setup):

    dashboard = read_dashboard(
        dashboard_setup,
        "member",
    )

    tasks = dashboard["my_tasks"]

    assert len(tasks) == 2

    assert tasks[0]["title"] == "Overdue assigned task"

    assert tasks[1]["title"] == "Completed assigned task"

    assert tasks[0]["is_overdue"] is True

    assert tasks[1]["is_overdue"] is False


def test_owner_my_tasks_is_empty(dashboard_setup):

    dashboard = read_dashboard(
        dashboard_setup,
        "owner",
    )

    assert dashboard["my_tasks"] == []


def test_task_status_distribution(dashboard_setup):

    dashboard = read_dashboard(
        dashboard_setup,
        "member",
    )

    counts = {
        item["status"]: item["count"]
        for item in dashboard["task_status"]
    }

    assert counts["To Do"] == 1
    assert counts["Done"] == 1
    assert counts["In Progress"] == 0
    assert counts["Review"] == 0


def test_task_priority_distribution(dashboard_setup):

    dashboard = read_dashboard(
        dashboard_setup,
        "member",
    )

    counts = {
        item["priority"]: item["count"]
        for item in dashboard["task_priorities"]
    }

    assert counts["high"] == 1
    assert counts["medium"] == 1
    assert counts["low"] == 0


def test_dashboard_requires_authentication():

    with TestClient(app) as client:

        response = client.get("/dashboard")

        assert response.status_code == 401