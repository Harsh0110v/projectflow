from types import SimpleNamespace

import pytest

from fastapi import HTTPException

from app.core.task_permissions import (
    require_task_update_permission,
    require_task_delete_permission,
    require_task_assignment_permission,
)


def create_access(can_manage=False, user_id=1):

    return SimpleNamespace(
        can_manage_project=can_manage,
        user_id=user_id,
    )


def create_task(assignee_id=None):

    return SimpleNamespace(
        assignee_id=assignee_id,
    )


def test_manager_can_update_any_task():

    access = create_access(can_manage=True)
    task = create_task(assignee_id=2)

    require_task_update_permission(access, task)


def test_member_can_update_assigned_task():

    access = create_access(user_id=1)
    task = create_task(assignee_id=1)

    require_task_update_permission(access, task)


def test_member_cannot_update_another_users_task():

    access = create_access(user_id=1)
    task = create_task(assignee_id=2)

    with pytest.raises(HTTPException) as error:

        require_task_update_permission(access, task)

    assert error.value.status_code == 403


def test_member_cannot_update_unassigned_task():

    access = create_access(user_id=1)
    task = create_task()

    with pytest.raises(HTTPException) as error:

        require_task_update_permission(access, task)

    assert error.value.status_code == 403


def test_manager_can_delete_task():

    access = create_access(can_manage=True)

    require_task_delete_permission(access)


def test_member_cannot_delete_task():

    access = create_access()

    with pytest.raises(HTTPException) as error:

        require_task_delete_permission(access)

    assert error.value.status_code == 403


def test_manager_can_assign_task_to_other_user():

    access = create_access(can_manage=True)

    require_task_assignment_permission(access, 2)


def test_member_can_assign_task_to_self():

    access = create_access(user_id=1)

    require_task_assignment_permission(access, 1)


def test_member_can_create_unassigned_task():

    access = create_access()

    require_task_assignment_permission(access, None)


def test_member_cannot_assign_task_to_other_user():

    access = create_access(user_id=1)

    with pytest.raises(HTTPException) as error:

        require_task_assignment_permission(access, 2)

    assert error.value.status_code == 403