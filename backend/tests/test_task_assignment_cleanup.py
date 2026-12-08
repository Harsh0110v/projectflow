from uuid import uuid4

import pytest

from fastapi.testclient import TestClient
from sqlalchemy import delete

from app.main import app
from app.database import SessionLocal
from app.models.user import User
from app.models.task import Task


@pytest.fixture
def assignment_setup():

    client = TestClient(app)

    suffix = uuid4().hex[:12]

    password = "TemporaryTestPassword123"

    accounts = {}

    user_ids = []

    workspace_url = None

    owner_headers = None

    try:

        for role in ["owner", "member"]:

            email = f"assignment-{role}-{suffix}@example.com"

            response = client.post(
                "/auth/register",
                json={
                    "full_name": f"Assignment Test {role}",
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

            token = response.json()["access_token"]

            accounts[role] = {
                "id": user_id,
                "email": email,
                "headers": {
                    "Authorization": f"Bearer {token}"
                },
            }

        owner_headers = accounts["owner"]["headers"]

        member_id = accounts["member"]["id"]

        response = client.post(
            "/workspaces",
            headers=owner_headers,
            json={
                "name": f"Assignment Test {suffix}"
            },
        )

        assert response.status_code == 201

        workspace_id = response.json()["id"]

        workspace_url = f"/workspaces/{workspace_id}"

        response = client.post(
            f"{workspace_url}/members",
            headers=owner_headers,
            json={
                "email": accounts["member"]["email"],
                "role": "member",
            },
        )

        assert response.status_code == 201

        projects = []

        for number in [1, 2]:

            response = client.post(
                f"{workspace_url}/projects",
                headers=owner_headers,
                json={
                    "name": f"Assignment Project {number}"
                },
            )

            assert response.status_code == 201

            project_id = response.json()["id"]

            project_url = (
                f"{workspace_url}/projects/{project_id}"
            )

            response = client.get(
                f"{project_url}/columns",
                headers=owner_headers,
            )

            assert response.status_code == 200

            todo_id = next(
                column["id"]
                for column in response.json()
                if column["name"] == "To Do"
            )

            projects.append({
                "id": project_id,
                "url": project_url,
                "todo_id": todo_id,
            })

        response = client.post(
            f"{projects[0]['url']}/members",
            headers=owner_headers,
            json={
                "email": accounts["member"]["email"],
                "role": "member",
            },
        )

        assert response.status_code == 201

        yield {
            "client": client,
            "accounts": accounts,
            "headers": owner_headers,
            "workspace_url": workspace_url,
            "member_id": member_id,
            "projects": projects,
        }

    finally:

        try:

            if workspace_url and owner_headers:

                response = client.delete(
                    workspace_url,
                    headers=owner_headers,
                )

                assert response.status_code in (200, 404)

            if user_ids:

                with SessionLocal() as db:

                    db.execute(
                        delete(User).where(
                            User.id.in_(user_ids)
                        )
                    )

                    db.commit()

        finally:

            client.close()


def create_assigned_task(setup, project_index=0):

    project = setup["projects"][project_index]

    response = setup["client"].post(
        f"{project['url']}/tasks",
        headers=setup["headers"],
        json={
            "title": "Assignment cleanup task",
            "column_id": project["todo_id"],
            "assignee_id": setup["member_id"],
            "priority": "medium",
        },
    )

    assert response.status_code == 201

    return response.json()["id"]


def get_task_assignee(task_id):

    with SessionLocal() as db:

        task = db.get(Task, task_id)

        assert task is not None

        return task.assignee_id


def promote_member(setup):

    response = setup["client"].patch(
        (
            f"{setup['workspace_url']}/members/"
            f"{setup['member_id']}"
        ),
        headers=setup["headers"],
        json={"role": "admin"},
    )

    assert response.status_code == 200


def test_project_member_removal_unassigns_tasks(
    assignment_setup,
):

    setup = assignment_setup

    task_id = create_assigned_task(setup)

    project_url = setup["projects"][0]["url"]

    response = setup["client"].delete(
        f"{project_url}/members/{setup['member_id']}",
        headers=setup["headers"],
    )

    assert response.status_code == 200

    assert get_task_assignee(task_id) is None


def test_workspace_removal_unassigns_all_tasks(
    assignment_setup,
):

    setup = assignment_setup

    promote_member(setup)

    first_task = create_assigned_task(setup, 0)

    second_task = create_assigned_task(setup, 1)

    response = setup["client"].delete(
        (
            f"{setup['workspace_url']}/members/"
            f"{setup['member_id']}"
        ),
        headers=setup["headers"],
    )

    assert response.status_code == 200

    assert get_task_assignee(first_task) is None

    assert get_task_assignee(second_task) is None


def test_admin_demotion_unassigns_inaccessible_tasks(
    assignment_setup,
):

    setup = assignment_setup

    promote_member(setup)

    accessible_task = create_assigned_task(setup, 0)

    inaccessible_task = create_assigned_task(setup, 1)

    response = setup["client"].patch(
        (
            f"{setup['workspace_url']}/members/"
            f"{setup['member_id']}"
        ),
        headers=setup["headers"],
        json={"role": "member"},
    )

    assert response.status_code == 200

    assert (
        get_task_assignee(accessible_task)
        == setup["member_id"]
    )

    assert get_task_assignee(inaccessible_task) is None


def test_admin_retains_tasks_after_project_member_removal(
    assignment_setup,
):

    setup = assignment_setup

    promote_member(setup)

    task_id = create_assigned_task(setup)

    project_url = setup["projects"][0]["url"]

    response = setup["client"].delete(
        f"{project_url}/members/{setup['member_id']}",
        headers=setup["headers"],
    )

    assert response.status_code == 200

    assert (
        get_task_assignee(task_id)
        == setup["member_id"]
    )


def test_project_manager_demotion_preserves_tasks(
    assignment_setup,
):

    setup = assignment_setup

    task_id = create_assigned_task(setup)

    project_url = setup["projects"][0]["url"]

    member_url = (
        f"{project_url}/members/{setup['member_id']}"
    )

    response = setup["client"].patch(
        member_url,
        headers=setup["headers"],
        json={"role": "manager"},
    )

    assert response.status_code == 200

    response = setup["client"].patch(
        member_url,
        headers=setup["headers"],
        json={"role": "member"},
    )

    assert response.status_code == 200

    assert (
        get_task_assignee(task_id)
        == setup["member_id"]
    )