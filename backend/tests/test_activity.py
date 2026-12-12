import pytest


@pytest.fixture
def activity_setup(two_project_environment):
    return two_project_environment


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
        activity for activity in get_activities(setup)
        if activity["entity_type"] == "task"
        and activity["entity_id"] == task_id
    ]


def update_task(setup, task_id, data, role="owner"):
    return setup["client"].patch(
        f"{setup['tasks_url']}/{task_id}",
        headers=get_headers(setup, role),
        json=data,
    )


def test_activity_requires_authentication(activity_setup):
    response = activity_setup["client"].get("/activity")

    assert response.status_code == 401


def test_owner_can_view_all_project_activity(activity_setup):
    activities = get_activities(activity_setup)
    project_ids = {item["project_id"] for item in activities}

    assert activity_setup["visible_id"] in project_ids
    assert activity_setup["restricted_id"] in project_ids


def test_member_cannot_view_restricted_project(activity_setup):
    activities = get_activities(activity_setup, role="member")
    project_ids = {item["project_id"] for item in activities}

    assert activity_setup["visible_id"] in project_ids
    assert activity_setup["restricted_id"] not in project_ids


def test_outsider_cannot_view_activity(activity_setup):
    activities = get_activities(activity_setup, role="outsider")

    assert activities == []


def test_workspace_creation_recorded(activity_setup):
    activities = get_activities(activity_setup)

    assert any(
        activity["action"] == "workspace_created"
        and activity["workspace_id"] == activity_setup["workspace_id"]
        for activity in activities
    )


def test_membership_creation_recorded(activity_setup):
    activities = get_activities(activity_setup)
    actions = {activity["action"] for activity in activities}

    assert "workspace_member_added" in actions
    assert "project_member_added" in actions


def test_task_creation_recorded(activity_setup):
    task = create_task(activity_setup)
    activities = get_task_activities(activity_setup, task["id"])

    assert any(
        activity["action"] == "task_created"
        for activity in activities
    )


def test_task_update_recorded(activity_setup):
    task = create_task(activity_setup)

    response = update_task(
        activity_setup, task["id"], {"priority": "high"}
    )

    assert response.status_code == 200

    activities = get_task_activities(activity_setup, task["id"])

    assert any(
        activity["action"] == "task_updated"
        for activity in activities
    )


def test_unchanged_task_does_not_create_activity(activity_setup):
    task = create_task(activity_setup)
    before = get_task_activities(activity_setup, task["id"])

    response = update_task(
        activity_setup, task["id"], {"priority": "medium"}
    )

    assert response.status_code == 200

    after = get_task_activities(activity_setup, task["id"])

    assert len(before) == len(after)


@pytest.mark.parametrize(
    "column_name,expected_action",
    [
        ("In Progress", "task_moved"),
        ("Done", "task_completed"),
    ],
)
def test_task_movement_recorded(
    activity_setup, column_name, expected_action
):
    task = create_task(activity_setup)

    response = update_task(
        activity_setup,
        task["id"],
        {"column_id": activity_setup["columns"][column_name]},
    )

    assert response.status_code == 200

    activities = get_task_activities(activity_setup, task["id"])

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

    activities = get_task_activities(activity_setup, task["id"])
    actions = {activity["action"] for activity in activities}

    assert "task_created" in actions
    assert "task_deleted" in actions


def test_failed_operation_does_not_create_activity(activity_setup):
    task = create_task(activity_setup)
    before = get_task_activities(activity_setup, task["id"])

    response = update_task(
        activity_setup,
        task["id"],
        {"priority": "high"},
        role="member",
    )

    assert response.status_code == 403

    after = get_task_activities(activity_setup, task["id"])

    assert len(before) == len(after)


def test_activity_limit(activity_setup):
    activities = get_activities(activity_setup, limit=1)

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

    assert ordering == sorted(ordering, reverse=True)


def test_revoked_project_access_hides_activity(activity_setup):
    member_id = activity_setup["accounts"]["member"]["id"]

    response = activity_setup["client"].delete(
        f"{activity_setup['project_url']}/members/{member_id}",
        headers=get_headers(activity_setup),
    )

    assert response.status_code == 200

    activities = get_activities(activity_setup, role="member")

    assert all(
        activity["project_id"] != activity_setup["visible_id"]
        for activity in activities
    )


def test_revoked_workspace_access_hides_activity(activity_setup):
    member_id = activity_setup["accounts"]["member"]["id"]

    response = activity_setup["client"].delete(
        f"{activity_setup['workspace_url']}/members/{member_id}",
        headers=get_headers(activity_setup),
    )

    assert response.status_code == 200

    activities = get_activities(activity_setup, role="member")

    assert activities == []