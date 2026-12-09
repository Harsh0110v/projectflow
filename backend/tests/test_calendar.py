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
def calendar_data():

    client = TestClient(app)

    suffix = uuid4().hex[:10]

    accounts = {}

    user_ids = []

    workspace_id = None

    today = date.today()

    yesterday = today - timedelta(days=1)

    tomorrow = today + timedelta(days=1)

    try:

        for role in ["owner", "member", "outsider"]:

            email = f"calendar-{role}-{suffix}@example.com"

            password = "CalendarTest123"

            response = client.post(
                "/auth/register",
                json={
                    "full_name": f"Calendar {role}",
                    "email": email,
                    "password": password,
                },
            )

            assert response.status_code == 201

            user_id = response.json()["id"]

            user_ids.append(user_id)

            response = client.post(
                "/auth/login",
                json={
                    "email": email,
                    "password": password,
                },
            )

            assert response.status_code == 200

            accounts[role] = {
                "id": user_id,
                "email": email,
                "headers": {
                    "Authorization": (
                        f"Bearer {response.json()['access_token']}"
                    ),
                },
            }

        owner_headers = accounts["owner"]["headers"]

        response = client.post(
            "/workspaces",
            headers=owner_headers,
            json={
                "name": f"Calendar Test {suffix}",
            },
        )

        assert response.status_code == 201

        workspace_id = response.json()["id"]

        workspace_path = f"/workspaces/{workspace_id}"

        response = client.post(
            f"{workspace_path}/members",
            headers=owner_headers,
            json={
                "email": accounts["member"]["email"],
                "role": "member",
            },
        )

        assert response.status_code == 201

        projects = {}

        for name in ["Visible Project", "Restricted Project"]:

            response = client.post(
                f"{workspace_path}/projects",
                headers=owner_headers,
                json={
                    "name": name,
                    "deadline": tomorrow.isoformat(),
                },
            )

            assert response.status_code == 201

            projects[name] = response.json()["id"]

        visible_id = projects["Visible Project"]

        project_path = (
            f"{workspace_path}/projects/{visible_id}"
        )

        response = client.post(
            f"{project_path}/members",
            headers=owner_headers,
            json={
                "email": accounts["member"]["email"],
                "role": "member",
            },
        )

        assert response.status_code == 201

        response = client.get(
            f"{project_path}/columns",
            headers=owner_headers,
        )

        assert response.status_code == 200

        columns = {
            column["name"]: column["id"]
            for column in response.json()
        }

        task_payloads = [

            {
                "title": "Overdue Task",
                "column_id": columns["To Do"],
                "priority": "high",
                "deadline": yesterday.isoformat(),
                "assignee_id": accounts["member"]["id"],
            },

            {
                "title": "Completed Task",
                "column_id": columns["Done"],
                "priority": "medium",
                "deadline": yesterday.isoformat(),
            },

            {
                "title": "Upcoming Task",
                "column_id": columns["To Do"],
                "priority": "low",
                "deadline": tomorrow.isoformat(),
            },

            {
                "title": "Undated Task",
                "column_id": columns["To Do"],
                "priority": "medium",
            },

        ]

        for payload in task_payloads:

            response = client.post(
                f"{project_path}/tasks",
                headers=owner_headers,
                json=payload,
            )

            assert response.status_code == 201

        yield {
            "client": client,
            "accounts": accounts,
            "projects": projects,
        }

    finally:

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

        client.close()


def read_calendar(data, role):

    response = data["client"].get(
        "/calendar",
        headers=data["accounts"][role]["headers"],
    )

    assert response.status_code == 200

    return response.json()


def test_owner_can_view_all_projects(calendar_data):

    result = read_calendar(calendar_data, "owner")

    assert len(result["projects"]) == 2


def test_member_can_only_view_assigned_projects(calendar_data):

    result = read_calendar(calendar_data, "member")

    assert len(result["projects"]) == 1

    assert result["projects"][0]["name"] == "Visible Project"


def test_outsider_has_empty_calendar(calendar_data):

    result = read_calendar(calendar_data, "outsider")

    assert result["events"] == []

    assert result["projects"] == []

    assert result["assignees"] == []


def test_project_deadlines_are_included(calendar_data):

    result = read_calendar(calendar_data, "owner")

    events = [
        event
        for event in result["events"]
        if event["event_type"] == "project"
    ]

    assert len(events) == 2


def test_task_deadlines_are_included(calendar_data):

    result = read_calendar(calendar_data, "owner")

    events = [
        event
        for event in result["events"]
        if event["event_type"] == "task"
    ]

    assert len(events) == 3


def test_undated_tasks_are_excluded(calendar_data):

    result = read_calendar(calendar_data, "owner")

    titles = [
        event["title"]
        for event in result["events"]
    ]

    assert "Undated Task" not in titles


def test_overdue_task_is_identified(calendar_data):

    result = read_calendar(calendar_data, "owner")

    event = next(
        event
        for event in result["events"]
        if event["title"] == "Overdue Task"
    )

    assert event["is_overdue"] is True

    assert event["is_completed"] is False


def test_completed_task_is_not_overdue(calendar_data):

    result = read_calendar(calendar_data, "owner")

    event = next(
        event
        for event in result["events"]
        if event["title"] == "Completed Task"
    )

    assert event["is_completed"] is True

    assert event["is_overdue"] is False


def test_assignee_information(calendar_data):

    result = read_calendar(calendar_data, "owner")

    assert len(result["assignees"]) == 1

    assert (
        result["assignees"][0]["id"]
        == calendar_data["accounts"]["member"]["id"]
    )


def test_calendar_events_are_sorted(calendar_data):

    result = read_calendar(calendar_data, "owner")

    dates = [
        event["date"]
        for event in result["events"]
    ]

    assert dates == sorted(dates)


def test_calendar_requires_authentication():

    with TestClient(app) as client:

        response = client.get("/calendar")

        assert response.status_code == 401