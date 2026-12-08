from datetime import date

import pytest

from app.database import SessionLocal

from app.models.user import User
from app.models.workspace import Workspace
from app.models.project import Project
from app.models.kanban_column import KanbanColumn
from app.models.task import Task, TaskPriority

from app.services.task_service import get_project_tasks

from uuid import uuid4


@pytest.fixture
def sorting_setup():

    with SessionLocal() as db:

        try:

            user = User(
                full_name="Sorting Test User",
                email=f"sorting-{uuid4().hex}@example.com",
                password_hash="unused-test-password-hash",
            )

            db.add(user)
            db.flush()

            workspace = Workspace(
                name="Sorting Test Workspace",
                owner_id=user.id,
            )

            db.add(workspace)
            db.flush()

            project = Project(
                name="Sorting Test Project",
                workspace_id=workspace.id,
                created_by=user.id,
            )

            db.add(project)
            db.flush()

            column = KanbanColumn(
                project_id=project.id,
                name="To Do",
                position=1,
                is_default=True,
                is_completed=False,
            )

            db.add(column)
            db.flush()

            yield {
                "db": db,
                "user_id": user.id,
                "project_id": project.id,
                "column_id": column.id,
            }

        finally:

            db.rollback()


def add_task(
    setup,
    title,
    priority,
    deadline=None,
):

    task = Task(
        project_id=setup["project_id"],
        column_id=setup["column_id"],
        created_by=setup["user_id"],
        title=title,
        priority=priority,
        deadline=deadline,
    )

    db = setup["db"]

    db.add(task)
    db.flush()

    return task


def get_sorted_titles(setup):

    tasks = get_project_tasks(
        setup["db"],
        setup["project_id"],
    )

    return [task.title for task in tasks]


def test_tasks_sorted_by_priority(sorting_setup):

    setup = sorting_setup

    add_task(setup, "Low task", TaskPriority.LOW)

    add_task(setup, "High task", TaskPriority.HIGH)

    add_task(setup, "Medium task", TaskPriority.MEDIUM)

    assert get_sorted_titles(setup) == [
        "High task",
        "Medium task",
        "Low task",
    ]


def test_same_priority_sorted_by_deadline(sorting_setup):

    setup = sorting_setup

    add_task(
        setup,
        "Later task",
        TaskPriority.HIGH,
        date(2027, 1, 20),
    )

    add_task(
        setup,
        "Earlier task",
        TaskPriority.HIGH,
        date(2027, 1, 10),
    )

    assert get_sorted_titles(setup) == [
        "Earlier task",
        "Later task",
    ]


def test_tasks_without_deadline_appear_last(sorting_setup):

    setup = sorting_setup

    add_task(
        setup,
        "No deadline",
        TaskPriority.HIGH,
    )

    add_task(
        setup,
        "Has deadline",
        TaskPriority.HIGH,
        date(2027, 1, 10),
    )

    assert get_sorted_titles(setup) == [
        "Has deadline",
        "No deadline",
    ]


def test_priority_overrides_deadline(sorting_setup):

    setup = sorting_setup

    add_task(
        setup,
        "Low priority early deadline",
        TaskPriority.LOW,
        date(2027, 1, 1),
    )

    add_task(
        setup,
        "High priority late deadline",
        TaskPriority.HIGH,
        date(2027, 1, 30),
    )

    assert get_sorted_titles(setup) == [
        "High priority late deadline",
        "Low priority early deadline",
    ]


def test_equal_priority_and_deadline_sorted_by_id(
    sorting_setup,
):

    setup = sorting_setup

    add_task(
        setup,
        "First task",
        TaskPriority.MEDIUM,
        date(2027, 1, 10),
    )

    add_task(
        setup,
        "Second task",
        TaskPriority.MEDIUM,
        date(2027, 1, 10),
    )

    assert get_sorted_titles(setup) == [
        "First task",
        "Second task",
    ]


def test_priority_update_changes_task_order(sorting_setup):

    setup = sorting_setup

    task = add_task(
        setup,
        "Updated task",
        TaskPriority.LOW,
    )

    add_task(
        setup,
        "Medium task",
        TaskPriority.MEDIUM,
    )

    assert get_sorted_titles(setup) == [
        "Medium task",
        "Updated task",
    ]

    task.priority = TaskPriority.HIGH

    setup["db"].flush()

    assert get_sorted_titles(setup) == [
        "Updated task",
        "Medium task",
    ]