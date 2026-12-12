import pytest

from app.database import SessionLocal
from app.models.task import Task


@pytest.fixture
def assignment_setup(two_project_environment):
    setup = two_project_environment.copy()

    setup["headers"] = setup["accounts"]["owner"]["headers"]
    setup["member_id"] = setup["accounts"]["member"]["id"]

    return setup


def create_assigned_task(setup, project_index=0):
    project = setup["projects"][project_index]

    response = setup["client"].post(
        f"{project['url']}/tasks",
        headers=setup["headers"],
        json={
            "title": "Assignment cleanup task",
            "column_id": project["columns"]["To Do"],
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


def workspace_member_url(setup):
    return (
        f"{setup['workspace_url']}/members/{setup['member_id']}"
    )


def project_member_url(setup):
    return (
        f"{setup['projects'][0]['url']}/members/{setup['member_id']}"
    )


def promote_member(setup):
    response = setup["client"].patch(
        workspace_member_url(setup),
        headers=setup["headers"],
        json={"role": "admin"},
    )

    assert response.status_code == 200


def test_project_member_removal_unassigns_tasks(assignment_setup):
    setup = assignment_setup
    task_id = create_assigned_task(setup)

    response = setup["client"].delete(
        project_member_url(setup),
        headers=setup["headers"],
    )

    assert response.status_code == 200
    assert get_task_assignee(task_id) is None


def test_workspace_removal_unassigns_all_tasks(assignment_setup):
    setup = assignment_setup
    promote_member(setup)

    first_task = create_assigned_task(setup, 0)
    second_task = create_assigned_task(setup, 1)

    response = setup["client"].delete(
        workspace_member_url(setup),
        headers=setup["headers"],
    )

    assert response.status_code == 200
    assert get_task_assignee(first_task) is None
    assert get_task_assignee(second_task) is None


def test_admin_demotion_unassigns_inaccessible_tasks(assignment_setup):
    setup = assignment_setup
    promote_member(setup)

    accessible_task = create_assigned_task(setup, 0)
    inaccessible_task = create_assigned_task(setup, 1)

    response = setup["client"].patch(
        workspace_member_url(setup),
        headers=setup["headers"],
        json={"role": "member"},
    )

    assert response.status_code == 200
    assert get_task_assignee(accessible_task) == setup["member_id"]
    assert get_task_assignee(inaccessible_task) is None


def test_admin_retains_tasks_after_project_member_removal(
    assignment_setup,
):
    setup = assignment_setup
    promote_member(setup)

    task_id = create_assigned_task(setup)

    response = setup["client"].delete(
        project_member_url(setup),
        headers=setup["headers"],
    )

    assert response.status_code == 200
    assert get_task_assignee(task_id) == setup["member_id"]


def test_project_manager_demotion_preserves_tasks(assignment_setup):
    setup = assignment_setup
    task_id = create_assigned_task(setup)

    for role in ["manager", "member"]:
        response = setup["client"].patch(
            project_member_url(setup),
            headers=setup["headers"],
            json={"role": role},
        )

        assert response.status_code == 200

    assert get_task_assignee(task_id) == setup["member_id"]