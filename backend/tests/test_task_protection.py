from uuid import uuid4

import pytest

from fastapi.testclient import TestClient
from sqlalchemy import delete, select

from app.main import app
from app.database import SessionLocal

from app.models.user import User
from app.models.task import Task


@pytest.fixture
def task_setup():

    client = TestClient(app)

    suffix = uuid4().hex[:12]

    email = f"task-test-{suffix}@example.com"

    password = "TemporaryTestPassword123"

    user_id = None
    workspace_url = None
    headers = None

    try:

        response = client.post(
            "/auth/register",
            json={
                "full_name": "Task Protection Test",
                "email": email,
                "password": password,
            },
        )

        assert response.status_code == 201

        user_id = response.json()["id"]

        response = client.post(
            "/auth/login",
            json={
                "email": email,
                "password": password,
            },
        )

        assert response.status_code == 200

        headers = {
            "Authorization": (
                f"Bearer {response.json()['access_token']}"
            ),
        }

        response = client.post(
            "/workspaces",
            headers=headers,
            json={
                "name": f"Task Test {suffix}",
            },
        )

        assert response.status_code == 201

        workspace_id = response.json()["id"]

        workspace_url = f"/workspaces/{workspace_id}"

        response = client.post(
            f"{workspace_url}/projects",
            headers=headers,
            json={
                "name": "Task Protection Project",
            },
        )

        assert response.status_code == 201

        project_id = response.json()["id"]

        project_url = (
            f"{workspace_url}/projects/{project_id}"
        )

        columns_url = f"{project_url}/columns"

        response = client.get(
            columns_url,
            headers=headers,
        )

        assert response.status_code == 200

        todo_id = next(
            column["id"]
            for column in response.json()
            if column["name"] == "To Do"
        )

        response = client.post(
            columns_url,
            headers=headers,
            json={"name": "Testing"},
        )

        assert response.status_code == 201

        custom_column_id = response.json()["id"]

        yield {
            "client": client,
            "headers": headers,
            "workspace_url": workspace_url,
            "project_url": project_url,
            "project_id": project_id,
            "columns_url": columns_url,
            "tasks_url": f"{project_url}/tasks",
            "todo_id": todo_id,
            "custom_column_id": custom_column_id,
        }

    finally:

        if user_id:

            with SessionLocal() as db:

                # Remove only tasks created by this test user.
                db.execute(
                    delete(Task).where(
                        Task.created_by == user_id
                    )
                )

                db.commit()

        if workspace_url and headers:

            response = client.delete(
                workspace_url,
                headers=headers,
            )

            assert response.status_code in (200, 404)

        if user_id:

            with SessionLocal() as db:

                db.execute(
                    delete(User).where(
                        User.id == user_id
                    )
                )

                db.commit()

        client.close()


def create_test_task(setup):

    response = setup["client"].post(
        setup["tasks_url"],
        headers=setup["headers"],
        json={
            "title": "Test task",
            "column_id": setup["custom_column_id"],
            "priority": "high",
        },
    )

    assert response.status_code == 201

    return response.json()


def test_non_empty_column_cannot_be_deleted(
    task_setup,
):

    task = create_test_task(task_setup)

    column_id = task_setup["custom_column_id"]

    response = task_setup["client"].delete(
        f"{task_setup['columns_url']}/{column_id}",
        headers=task_setup["headers"],
    )

    assert response.status_code == 409

    response = task_setup["client"].get(
        f"{task_setup['tasks_url']}/{task['id']}",
        headers=task_setup["headers"],
    )

    assert response.status_code == 200

    assert response.json()["column_id"] == column_id


def test_column_can_be_deleted_after_moving_task(
    task_setup,
):

    task = create_test_task(task_setup)

    response = task_setup["client"].patch(
        f"{task_setup['tasks_url']}/{task['id']}",
        headers=task_setup["headers"],
        json={
            "column_id": task_setup["todo_id"],
        },
    )

    assert response.status_code == 200

    column_id = task_setup["custom_column_id"]

    response = task_setup["client"].delete(
        f"{task_setup['columns_url']}/{column_id}",
        headers=task_setup["headers"],
    )

    assert response.status_code == 200


def test_column_can_be_deleted_after_deleting_task(
    task_setup,
):

    task = create_test_task(task_setup)

    response = task_setup["client"].delete(
        f"{task_setup['tasks_url']}/{task['id']}",
        headers=task_setup["headers"],
    )

    assert response.status_code == 200

    column_id = task_setup["custom_column_id"]

    response = task_setup["client"].delete(
        f"{task_setup['columns_url']}/{column_id}",
        headers=task_setup["headers"],
    )

    assert response.status_code == 200


def test_project_deletion_with_tasks(task_setup):

    task = create_test_task(task_setup)

    response = task_setup["client"].delete(
        task_setup["project_url"],
        headers=task_setup["headers"],
    )

    assert response.status_code == 200

    with SessionLocal() as db:

        assert db.get(Task, task["id"]) is None


def test_workspace_deletion_with_tasks(task_setup):

    create_test_task(task_setup)

    response = task_setup["client"].delete(
        task_setup["workspace_url"],
        headers=task_setup["headers"],
    )

    assert response.status_code == 200

    with SessionLocal() as db:

        remaining_task = db.scalar(
            select(Task.id).where(
                Task.project_id == task_setup["project_id"]
            )
        )

        assert remaining_task is None