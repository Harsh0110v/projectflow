from uuid import uuid4

import pytest
from fastapi.testclient import TestClient

from app.main import app


@pytest.fixture(scope="module")
def environment():

    with TestClient(app) as client:

        suffix = uuid4().hex[:12]
        password = "TemporaryTestPassword123"

        accounts = {}
        workspace_id = None

        def create_account(role):

            email = f"pf-test-{role}-{suffix}@example.com"

            response = client.post(
                "/auth/register",
                json={
                    "full_name": f"Permission Test {role}",
                    "email": email,
                    "password": password,
                },
            )

            assert response.status_code == 201, response.text

            user_id = response.json()["id"]

            response = client.post(
                "/auth/login",
                json={
                    "email": email,
                    "password": password,
                },
            )

            assert response.status_code == 200, response.text

            token = response.json()["access_token"]

            accounts[role] = {
                "id": user_id,
                "email": email,
                "headers": {
                    "Authorization": f"Bearer {token}"
                },
            }

        try:

            for role in (
                "owner",
                "admin",
                "manager",
                "member",
                "unassigned",
                "outsider",
            ):
                create_account(role)

            owner_headers = accounts["owner"]["headers"]

            response = client.post(
                "/workspaces",
                headers=owner_headers,
                json={
                    "name": f"Permission Test {suffix}"
                },
            )

            assert response.status_code == 201, response.text

            workspace_id = response.json()["id"]

            workspace_url = f"/workspaces/{workspace_id}"

            for role in (
                "admin",
                "manager",
                "member",
                "unassigned",
            ):

                response = client.post(
                    f"{workspace_url}/members",
                    headers=owner_headers,
                    json={
                        "email": accounts[role]["email"],
                        "role": (
                            "admin"
                            if role == "admin"
                            else "member"
                        ),
                    },
                )

                assert response.status_code == 201, response.text

            response = client.post(
                f"{workspace_url}/projects",
                headers=owner_headers,
                json={"name": "Permission Test Project"},
            )

            assert response.status_code == 201, response.text

            project_id = response.json()["id"]

            project_url = (
                f"{workspace_url}/projects/{project_id}"
            )

            for role in ("manager", "member"):

                response = client.post(
                    f"{project_url}/members",
                    headers=owner_headers,
                    json={
                        "email": accounts[role]["email"],
                        "role": role,
                    },
                )

                assert response.status_code == 201, response.text

            yield {
                "client": client,
                "accounts": accounts,
                "workspace_url": workspace_url,
                "project_url": project_url,
                "project_id": project_id,
            }

        finally:

            if workspace_id is not None:

                response = client.delete(
                    f"/workspaces/{workspace_id}",
                    headers=accounts["owner"]["headers"],
                )

                assert response.status_code == 200, response.text


@pytest.mark.parametrize(
    "role, expected_status",
    [
        ("owner", 200),
        ("admin", 200),
        ("manager", 200),
        ("member", 200),
        ("unassigned", 404),
        ("outsider", 404),
    ],
)
def test_project_access(
    environment,
    role,
    expected_status,
):

    response = environment["client"].get(
        environment["project_url"],
        headers=environment["accounts"][role]["headers"],
    )

    assert response.status_code == expected_status

    if expected_status == 200:
        assert response.json()["role"] == role


@pytest.mark.parametrize(
    "role, expected_status",
    [
        ("owner", 200),
        ("admin", 200),
        ("manager", 200),
        ("member", 403),
        ("unassigned", 404),
        ("outsider", 404),
    ],
)
def test_project_update(
    environment,
    role,
    expected_status,
):

    response = environment["client"].patch(
        environment["project_url"],
        headers=environment["accounts"][role]["headers"],
        json={
            "description": "Automated permission test"
        },
    )

    assert response.status_code == expected_status


@pytest.mark.parametrize(
    "role, expected_status",
    [
        ("manager", 403),
        ("member", 403),
        ("unassigned", 404),
        ("outsider", 404),
    ],
)
def test_unauthorized_project_deletion(
    environment,
    role,
    expected_status,
):

    response = environment["client"].delete(
        environment["project_url"],
        headers=environment["accounts"][role]["headers"],
    )

    assert response.status_code == expected_status


@pytest.mark.parametrize(
    "role, expected_status",
    [
        ("owner", 200),
        ("admin", 200),
        ("manager", 200),
        ("member", 200),
        ("unassigned", 404),
        ("outsider", 404),
    ],
)
def test_project_members_visibility(
    environment,
    role,
    expected_status,
):

    response = environment["client"].get(
        f'{environment["project_url"]}/members',
        headers=environment["accounts"][role]["headers"],
    )

    assert response.status_code == expected_status


def test_missing_authentication(environment):

    response = environment["client"].get(
        environment["project_url"]
    )

    assert response.status_code == 401


def test_unassigned_project_list(environment):

    response = environment["client"].get(
        f'{environment["workspace_url"]}/projects',
        headers=environment["accounts"]["unassigned"]["headers"],
    )

    assert response.status_code == 200
    assert response.json() == []


def test_assigned_project_list(environment):

    response = environment["client"].get(
        f'{environment["workspace_url"]}/projects',
        headers=environment["accounts"]["manager"]["headers"],
    )

    assert response.status_code == 200

    project_ids = [
        project["id"]
        for project in response.json()
    ]

    assert environment["project_id"] in project_ids


def test_duplicate_project_member(environment):

    accounts = environment["accounts"]

    response = environment["client"].post(
        f'{environment["project_url"]}/members',
        headers=accounts["owner"]["headers"],
        json={
            "email": accounts["member"]["email"],
            "role": "member",
        },
    )

    assert response.status_code == 409


def test_manager_cannot_assign_manager(environment):

    accounts = environment["accounts"]

    response = environment["client"].post(
        f'{environment["project_url"]}/members',
        headers=accounts["manager"]["headers"],
        json={
            "email": accounts["unassigned"]["email"],
            "role": "manager",
        },
    )

    assert response.status_code == 403


def test_manager_cannot_change_roles(environment):

    accounts = environment["accounts"]
    member_id = accounts["member"]["id"]

    response = environment["client"].patch(
        f'{environment["project_url"]}/members/{member_id}',
        headers=accounts["manager"]["headers"],
        json={"role": "manager"},
    )

    assert response.status_code == 403


def test_member_cannot_assign_users(environment):

    accounts = environment["accounts"]

    response = environment["client"].post(
        f'{environment["project_url"]}/members',
        headers=accounts["member"]["headers"],
        json={
            "email": accounts["unassigned"]["email"],
            "role": "member",
        },
    )

    assert response.status_code == 403


def test_outsider_cannot_be_assigned(environment):

    accounts = environment["accounts"]

    response = environment["client"].post(
        f'{environment["project_url"]}/members',
        headers=accounts["owner"]["headers"],
        json={
            "email": accounts["outsider"]["email"],
            "role": "member",
        },
    )

    assert response.status_code == 400


def test_manager_can_manage_members(environment):

    client = environment["client"]
    accounts = environment["accounts"]
    members_url = f'{environment["project_url"]}/members'

    response = client.post(
        members_url,
        headers=accounts["manager"]["headers"],
        json={
            "email": accounts["unassigned"]["email"],
            "role": "member",
        },
    )

    assert response.status_code == 201

    user_id = accounts["unassigned"]["id"]

    response = client.delete(
        f"{members_url}/{user_id}",
        headers=accounts["manager"]["headers"],
    )

    assert response.status_code == 200


def test_manager_cannot_remove_manager(environment):

    accounts = environment["accounts"]
    manager_id = accounts["manager"]["id"]

    response = environment["client"].delete(
        f'{environment["project_url"]}/members/{manager_id}',
        headers=accounts["manager"]["headers"],
    )

    assert response.status_code == 403


def test_workspace_membership_revocation(environment):

    client = environment["client"]
    accounts = environment["accounts"]

    workspace_url = environment["workspace_url"]
    project_url = environment["project_url"]

    member_id = accounts["member"]["id"]
    owner_headers = accounts["owner"]["headers"]

    response = client.delete(
        f"{workspace_url}/members/{member_id}",
        headers=owner_headers,
    )

    assert response.status_code == 200

    response = client.get(
        project_url,
        headers=accounts["member"]["headers"],
    )

    assert response.status_code == 404

    response = client.post(
        f"{workspace_url}/members",
        headers=owner_headers,
        json={
            "email": accounts["member"]["email"],
            "role": "member",
        },
    )

    assert response.status_code == 201

    response = client.get(
        project_url,
        headers=accounts["member"]["headers"],
    )

    assert response.status_code == 404

    response = client.get(
        f"{project_url}/members",
        headers=owner_headers,
    )

    assert response.status_code == 200

    member_ids = [
        member["user_id"]
        for member in response.json()
    ]

    assert member_id not in member_ids