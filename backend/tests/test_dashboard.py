from datetime import date, timedelta

import pytest


@pytest.fixture
def dashboard_setup(client, two_project_environment):
    setup = two_project_environment
    headers = setup["accounts"]["owner"]["headers"]
    member_id = setup["accounts"]["member"]["id"]

    visible, restricted = setup["projects"]
    yesterday = (date.today() - timedelta(days=1)).isoformat()

    tasks = [
        {
            "title": "Overdue assigned task",
            "column_id": visible["columns"]["To Do"],
            "assignee_id": member_id,
            "priority": "high",
            "deadline": yesterday,
        },
        {
            "title": "Completed assigned task",
            "column_id": visible["columns"]["Done"],
            "assignee_id": member_id,
            "priority": "medium",
            "deadline": yesterday,
        },
    ]

    for task in tasks:
        response = client.post(
            f"{visible['url']}/tasks",
            headers=headers,
            json=task,
        )

        assert response.status_code == 201

    response = client.post(
        f"{restricted['url']}/tasks",
        headers=headers,
        json={
            "title": "Restricted task",
            "column_id": restricted["columns"]["To Do"],
            "priority": "low",
        },
    )

    assert response.status_code == 201

    return setup


def read_dashboard(setup, role):
    response = setup["client"].get(
        "/dashboard",
        headers=setup["accounts"][role]["headers"],
    )

    assert response.status_code == 200
    return response.json()


def test_owner_can_view_all_projects(dashboard_setup):
    dashboard = read_dashboard(dashboard_setup, "owner")
    summary = dashboard["summary"]

    assert summary["total_workspaces"] == 1
    assert summary["total_projects"] == 2
    assert summary["total_tasks"] == 3


def test_member_only_sees_assigned_projects(dashboard_setup):
    dashboard = read_dashboard(dashboard_setup, "member")

    assert dashboard["summary"]["total_projects"] == 1
    assert dashboard["summary"]["total_tasks"] == 2
    assert len(dashboard["projects"]) == 1

    assert dashboard["projects"][0]["project_id"] == (
        dashboard_setup["projects"][0]["id"]
    )


def test_outsider_cannot_view_workspace_data(dashboard_setup):
    dashboard = read_dashboard(dashboard_setup, "outsider")
    summary = dashboard["summary"]

    assert summary["total_workspaces"] == 0
    assert summary["total_projects"] == 0
    assert summary["total_tasks"] == 0
    assert dashboard["projects"] == []
    assert dashboard["my_tasks"] == []


def test_dashboard_completion_statistics(dashboard_setup):
    dashboard = read_dashboard(dashboard_setup, "member")
    summary = dashboard["summary"]

    assert summary["completed_tasks"] == 1
    assert summary["pending_tasks"] == 1
    assert summary["completion_percentage"] == 50.0


def test_completed_tasks_are_not_overdue(dashboard_setup):
    dashboard = read_dashboard(dashboard_setup, "member")

    assert dashboard["summary"]["overdue_tasks"] == 1


def test_my_tasks_only_contains_assigned_tasks(dashboard_setup):
    dashboard = read_dashboard(dashboard_setup, "member")
    tasks = dashboard["my_tasks"]

    assert len(tasks) == 2
    assert tasks[0]["title"] == "Overdue assigned task"
    assert tasks[1]["title"] == "Completed assigned task"
    assert tasks[0]["is_overdue"] is True
    assert tasks[1]["is_overdue"] is False


def test_owner_my_tasks_is_empty(dashboard_setup):
    dashboard = read_dashboard(dashboard_setup, "owner")

    assert dashboard["my_tasks"] == []


def test_task_status_distribution(dashboard_setup):
    dashboard = read_dashboard(dashboard_setup, "member")

    counts = {
        item["status"]: item["count"]
        for item in dashboard["task_status"]
    }

    assert counts["To Do"] == 1
    assert counts["Done"] == 1
    assert counts["In Progress"] == 0
    assert counts["Review"] == 0


def test_task_priority_distribution(dashboard_setup):
    dashboard = read_dashboard(dashboard_setup, "member")

    counts = {
        item["priority"]: item["count"]
        for item in dashboard["task_priorities"]
    }

    assert counts["high"] == 1
    assert counts["medium"] == 1
    assert counts["low"] == 0


def test_dashboard_requires_authentication(client):
    response = client.get("/dashboard")

    assert response.status_code == 401