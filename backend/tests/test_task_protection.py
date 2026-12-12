import pytest
from sqlalchemy import select

from app.database import SessionLocal
from app.models.task import Task


@pytest.fixture
def task_setup(client, project_environment):
    setup = project_environment.copy()

    headers = setup["users"]["owner"]["headers"]
    columns_url = f"{setup['project_url']}/columns"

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

    setup.update({
        "client": client,
        "headers": headers,
        "columns_url": columns_url,
        "tasks_url": f"{setup['project_url']}/tasks",
        "todo_id": todo_id,
        "custom_column_id": response.json()["id"],
    })

    return setup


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


def delete_custom_column(setup):
    return setup["client"].delete(
        f"{setup['columns_url']}/{setup['custom_column_id']}",
        headers=setup["headers"],
    )


def test_non_empty_column_cannot_be_deleted(task_setup):
    task = create_test_task(task_setup)

    response = delete_custom_column(task_setup)

    assert response.status_code == 409

    response = task_setup["client"].get(
        f"{task_setup['tasks_url']}/{task['id']}",
        headers=task_setup["headers"],
    )

    assert response.status_code == 200

    assert response.json()["column_id"] == (
        task_setup["custom_column_id"]
    )


def test_column_can_be_deleted_after_moving_task(task_setup):
    task = create_test_task(task_setup)

    response = task_setup["client"].patch(
        f"{task_setup['tasks_url']}/{task['id']}",
        headers=task_setup["headers"],
        json={"column_id": task_setup["todo_id"]},
    )

    assert response.status_code == 200

    response = delete_custom_column(task_setup)

    assert response.status_code == 200


def test_column_can_be_deleted_after_deleting_task(task_setup):
    task = create_test_task(task_setup)

    response = task_setup["client"].delete(
        f"{task_setup['tasks_url']}/{task['id']}",
        headers=task_setup["headers"],
    )

    assert response.status_code == 200

    response = delete_custom_column(task_setup)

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