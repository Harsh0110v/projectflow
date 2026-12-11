from uuid import uuid4

import pytest

from fastapi.testclient import TestClient
from sqlalchemy import delete

from app.main import app
from app.database import SessionLocal

from app.models.user import User
from app.models.workspace import Workspace


@pytest.fixture
def activity_setup():

    client = TestClient(app)

    suffix = uuid4().hex[:12]

    accounts = {}
    user_ids = []
    workspace_id = None

    try:

        for role in ["owner", "member", "outsider"]:

            email = f"activity-{role}-{suffix}@example.com"

            response = client.post(
                "/auth/register",
                json={
                    "full_name": f"Activity {role}",
                    "email": email,
                    "password": "TestPassword123",
                },
            )

            assert response.status_code == 201

            user_id = response.json()["id"]

            user_ids.append(user_id)

            response = client.post(
                "/auth/login",
                json={
                    "email": email,
                    "password": "TestPassword123",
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

        headers = accounts["owner"]["headers"]

        response = client.post(
            "/workspaces",
            headers=headers,
            json={"name": "Activity Test Workspace"},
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

        projects = {}

        for name in ["Visible Project", "Restricted Project"]:

            response = client.post(
                f"{workspace_url}/projects",
                headers=headers,
                json={"name": name},
            )

            assert response.status_code == 201

            projects[name] = response.json()["id"]

        visible_id = projects["Visible Project"]
        restricted_id = projects["Restricted Project"]

        project_url = (
            f"{workspace_url}/projects/{visible_id}"
        )

        response = client.post(
            f"{project_url}/members",
            headers=headers,
            json={
                "email": accounts["member"]["email"],
                "role": "member",
            },
        )

        assert response.status_code == 201

        response = client.get(
            f"{project_url}/columns",
            headers=headers,
        )

        assert response.status_code == 200

        columns = {
            column["name"]: column["id"]
            for column in response.json()
        }

        yield {
            "client": client,
            "accounts": accounts,
            "workspace_id": workspace_id,
            "workspace_url": workspace_url,
            "project_url": project_url,
            "visible_id": visible_id,
            "restricted_id": restricted_id,
            "columns": columns,
            "tasks_url": f"{project_url}/tasks",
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


def get_headers(setup, role="owner"):

    return setup["accounts"][role]["headers"]


def get_activities(setup, role="owner", limit=100):

    response = setup["client"].get(
        f"/activity?limit={limit}",
        headers=get_headers(setup, role),
    )

    assert response.status_code == 200

    return response.json()["activities"]


def create_task(setup):

    response = setup["client"].post(
        setup["tasks_url"],
        headers=get_headers(setup),
        json={
            "title": "Activity Test Task",
            "column_id": setup["columns"]["To Do"],
            "priority": "medium",
        },
    )

    assert response.status_code == 201

    return response.json()


def get_task_activities(setup, task_id):

    return [
        activity
        for activity in get_activities(setup)
        if activity["entity_type"] == "task"
        and activity["entity_id"] == task_id
    ]


def test_activity_requires_authentication(activity_setup):

    response = activity_setup["client"].get("/activity")

    assert response.status_code == 401


def test_owner_can_view_all_project_activity(activity_setup):

    activities = get_activities(activity_setup)

    project_ids = {
        activity["project_id"]
        for activity in activities
    }

    assert activity_setup["visible_id"] in project_ids

    assert activity_setup["restricted_id"] in project_ids


def test_member_cannot_view_restricted_project(activity_setup):

    activities = get_activities(
        activity_setup,
        role="member",
    )

    project_ids = {
        activity["project_id"]
        for activity in activities
    }

    assert activity_setup["visible_id"] in project_ids

    assert activity_setup["restricted_id"] not in project_ids


def test_outsider_cannot_view_activity(activity_setup):

    activities = get_activities(
        activity_setup,
        role="outsider",
    )

    assert activities == []


def test_workspace_creation_recorded(activity_setup):

    activities = get_activities(activity_setup)

    assert any(
        activity["action"] == "workspace_created"
        and activity["workspace_id"]
        == activity_setup["workspace_id"]
        for activity in activities
    )


def test_membership_creation_recorded(activity_setup):

    activities = get_activities(activity_setup)

    actions = {
        activity["action"]
        for activity in activities
    }

    assert "workspace_member_added" in actions

    assert "project_member_added" in actions


def test_task_creation_recorded(activity_setup):

    task = create_task(activity_setup)

    activities = get_task_activities(
        activity_setup,
        task["id"],
    )

    assert any(
        activity["action"] == "task_created"
        for activity in activities
    )


def test_task_update_recorded(activity_setup):

    task = create_task(activity_setup)

    response = activity_setup["client"].patch(
        f"{activity_setup['tasks_url']}/{task['id']}",
        headers=get_headers(activity_setup),
        json={"priority": "high"},
    )

    assert response.status_code == 200

    activities = get_task_activities(
        activity_setup,
        task["id"],
    )

    assert any(
        activity["action"] == "task_updated"
        for activity in activities
    )


def test_unchanged_task_does_not_create_activity(
    activity_setup,
):

    task = create_task(activity_setup)

    before = get_task_activities(
        activity_setup,
        task["id"],
    )

    response = activity_setup["client"].patch(
        f"{activity_setup['tasks_url']}/{task['id']}",
        headers=get_headers(activity_setup),
        json={"priority": "medium"},
    )

    assert response.status_code == 200

    after = get_task_activities(
        activity_setup,
        task["id"],
    )

    assert len(before) == len(after)


@pytest.mark.parametrize(
    "column_name,expected_action",
    [
        ("In Progress", "task_moved"),
        ("Done", "task_completed"),
    ],
)
def test_task_movement_recorded(
    activity_setup,
    column_name,
    expected_action,
):

    task = create_task(activity_setup)

    response = activity_setup["client"].patch(
        f"{activity_setup['tasks_url']}/{task['id']}",
        headers=get_headers(activity_setup),
        json={
            "column_id": activity_setup["columns"][column_name],
        },
    )

    assert response.status_code == 200

    activities = get_task_activities(
        activity_setup,
        task["id"],
    )

    assert any(
        activity["action"] == expected_action
        for activity in activities
    )


def test_deleted_task_retains_activity(activity_setup):

    task = create_task(activity_setup)

    response = activity_setup["client"].delete(
        f"{activity_setup['tasks_url']}/{task['id']}",
        headers=get_headers(activity_setup),
    )

    assert response.status_code == 200

    activities = get_task_activities(
        activity_setup,
        task["id"],
    )

    actions = {
        activity["action"]
        for activity in activities
    }

    assert "task_created" in actions

    assert "task_deleted" in actions


def test_failed_operation_does_not_create_activity(
    activity_setup,
):

    task = create_task(activity_setup)

    before = get_task_activities(
        activity_setup,
        task["id"],
    )

    response = activity_setup["client"].patch(
        f"{activity_setup['tasks_url']}/{task['id']}",
        headers=get_headers(activity_setup, "member"),
        json={"priority": "high"},
    )

    assert response.status_code == 403

    after = get_task_activities(
        activity_setup,
        task["id"],
    )

    assert len(before) == len(after)


def test_activity_limit(activity_setup):

    activities = get_activities(
        activity_setup,
        limit=1,
    )

    assert len(activities) == 1


@pytest.mark.parametrize("limit", [0, -1, 101])
def test_invalid_activity_limit(activity_setup, limit):

    response = activity_setup["client"].get(
        f"/activity?limit={limit}",
        headers=get_headers(activity_setup),
    )

    assert response.status_code == 422


def test_activity_newest_first(activity_setup):

    activities = get_activities(activity_setup)

    ordering = [
        (activity["created_at"], activity["id"])
        for activity in activities
    ]

    assert ordering == sorted(
        ordering,
        reverse=True,
    )


def test_revoked_project_access_hides_activity(
    activity_setup,
):

    member_id = activity_setup["accounts"]["member"]["id"]

    response = activity_setup["client"].delete(
        f"{activity_setup['project_url']}/members/{member_id}",
        headers=get_headers(activity_setup),
    )

    assert response.status_code == 200

    activities = get_activities(
        activity_setup,
        role="member",
    )

    assert all(
        activity["project_id"]
        != activity_setup["visible_id"]
        for activity in activities
    )


def test_revoked_workspace_access_hides_activity(
    activity_setup,
):

    member_id = activity_setup["accounts"]["member"]["id"]

    response = activity_setup["client"].delete(
        f"{activity_setup['workspace_url']}/members/{member_id}",
        headers=get_headers(activity_setup),
    )

    assert response.status_code == 200

    activities = get_activities(
        activity_setup,
        role="member",
    )

    assert activities == []