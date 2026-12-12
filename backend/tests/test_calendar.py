from datetime import date, timedelta

import pytest


@pytest.fixture
def calendar_data(client, two_project_environment):
    setup = two_project_environment
    headers = setup["accounts"]["owner"]["headers"]

    today = date.today()
    yesterday = (today - timedelta(days=1)).isoformat()
    tomorrow = (today + timedelta(days=1)).isoformat()

    for project in setup["projects"]:
        response = client.patch(
            project["url"],
            headers=headers,
            json={"deadline": tomorrow},
        )

        assert response.status_code == 200

    columns = setup["columns"]

    tasks = [
        {
            "title": "Overdue Task",
            "column_id": columns["To Do"],
            "priority": "high",
            "deadline": yesterday,
            "assignee_id": setup["accounts"]["member"]["id"],
        },
        {
            "title": "Completed Task",
            "column_id": columns["Done"],
            "priority": "medium",
            "deadline": yesterday,
        },
        {
            "title": "Upcoming Task",
            "column_id": columns["To Do"],
            "priority": "low",
            "deadline": tomorrow,
        },
        {
            "title": "Undated Task",
            "column_id": columns["To Do"],
            "priority": "medium",
        },
    ]

    for task in tasks:
        response = client.post(
            setup["tasks_url"],
            headers=headers,
            json=task,
        )

        assert response.status_code == 201

    return setup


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
        event for event in result["events"]
        if event["event_type"] == "project"
    ]

    assert len(events) == 2


def test_task_deadlines_are_included(calendar_data):
    result = read_calendar(calendar_data, "owner")

    events = [
        event for event in result["events"]
        if event["event_type"] == "task"
    ]

    assert len(events) == 3


def test_undated_tasks_are_excluded(calendar_data):
    result = read_calendar(calendar_data, "owner")
    titles = [event["title"] for event in result["events"]]

    assert "Undated Task" not in titles


def test_overdue_task_is_identified(calendar_data):
    result = read_calendar(calendar_data, "owner")

    event = next(
        event for event in result["events"]
        if event["title"] == "Overdue Task"
    )

    assert event["is_overdue"] is True
    assert event["is_completed"] is False


def test_completed_task_is_not_overdue(calendar_data):
    result = read_calendar(calendar_data, "owner")

    event = next(
        event for event in result["events"]
        if event["title"] == "Completed Task"
    )

    assert event["is_completed"] is True
    assert event["is_overdue"] is False


def test_assignee_information(calendar_data):
    result = read_calendar(calendar_data, "owner")

    assert len(result["assignees"]) == 1

    assert result["assignees"][0]["id"] == (
        calendar_data["accounts"]["member"]["id"]
    )


def test_calendar_events_are_sorted(calendar_data):
    result = read_calendar(calendar_data, "owner")
    dates = [event["date"] for event in result["events"]]

    assert dates == sorted(dates)


def test_calendar_requires_authentication(client):
    response = client.get("/calendar")

    assert response.status_code == 401