import pytest


@pytest.fixture
def environment(client, project_environment):
    return {
        **project_environment,
        "client": client,
        "accounts": project_environment["users"],
    }


def get_headers(environment, role="owner"):
    return environment["accounts"][role]["headers"]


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
def test_project_access(client, environment, role, expected_status):
    response = client.get(
        environment["project_url"],
        headers=get_headers(environment, role),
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
def test_project_update(client, environment, role, expected_status):
    response = client.patch(
        environment["project_url"],
        headers=get_headers(environment, role),
        json={"description": "Automated permission test"},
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
    client, environment, role, expected_status
):
    response = client.delete(
        environment["project_url"],
        headers=get_headers(environment, role),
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
    client, environment, role, expected_status
):
    response = client.get(
        f"{environment['project_url']}/members",
        headers=get_headers(environment, role),
    )

    assert response.status_code == expected_status


def test_missing_authentication(client, environment):
    response = client.get(environment["project_url"])

    assert response.status_code == 401


def test_unassigned_project_list(client, environment):
    response = client.get(
        f"{environment['workspace_url']}/projects",
        headers=get_headers(environment, "unassigned"),
    )

    assert response.status_code == 200
    assert response.json() == []


def test_assigned_project_list(client, environment):
    response = client.get(
        f"{environment['workspace_url']}/projects",
        headers=get_headers(environment, "manager"),
    )

    assert response.status_code == 200

    project_ids = [project["id"] for project in response.json()]

    assert environment["project_id"] in project_ids


def test_duplicate_project_member(client, environment):
    response = client.post(
        f"{environment['project_url']}/members",
        headers=get_headers(environment),
        json={
            "email": environment["accounts"]["member"]["email"],
            "role": "member",
        },
    )

    assert response.status_code == 409


def test_manager_cannot_assign_manager(client, environment):
    response = client.post(
        f"{environment['project_url']}/members",
        headers=get_headers(environment, "manager"),
        json={
            "email": environment["accounts"]["unassigned"]["email"],
            "role": "manager",
        },
    )

    assert response.status_code == 403


def test_manager_cannot_change_roles(client, environment):
    member_id = environment["accounts"]["member"]["id"]

    response = client.patch(
        f"{environment['project_url']}/members/{member_id}",
        headers=get_headers(environment, "manager"),
        json={"role": "manager"},
    )

    assert response.status_code == 403


def test_member_cannot_assign_users(client, environment):
    response = client.post(
        f"{environment['project_url']}/members",
        headers=get_headers(environment, "member"),
        json={
            "email": environment["accounts"]["unassigned"]["email"],
            "role": "member",
        },
    )

    assert response.status_code == 403


def test_outsider_cannot_be_assigned(client, environment):
    response = client.post(
        f"{environment['project_url']}/members",
        headers=get_headers(environment),
        json={
            "email": environment["accounts"]["outsider"]["email"],
            "role": "member",
        },
    )

    assert response.status_code == 400


def test_manager_can_manage_members(client, environment):
    account = environment["accounts"]["unassigned"]
    members_url = f"{environment['project_url']}/members"
    headers = get_headers(environment, "manager")

    response = client.post(
        members_url,
        headers=headers,
        json={
            "email": account["email"],
            "role": "member",
        },
    )

    assert response.status_code == 201

    response = client.delete(
        f"{members_url}/{account['id']}",
        headers=headers,
    )

    assert response.status_code == 200


def test_manager_cannot_remove_manager(client, environment):
    manager_id = environment["accounts"]["manager"]["id"]

    response = client.delete(
        f"{environment['project_url']}/members/{manager_id}",
        headers=get_headers(environment, "manager"),
    )

    assert response.status_code == 403


def test_workspace_membership_revocation(client, environment):
    workspace_url = environment["workspace_url"]
    project_url = environment["project_url"]
    member = environment["accounts"]["member"]

    owner_headers = get_headers(environment)
    member_headers = get_headers(environment, "member")

    response = client.delete(
        f"{workspace_url}/members/{member['id']}",
        headers=owner_headers,
    )

    assert response.status_code == 200

    response = client.get(
        project_url,
        headers=member_headers,
    )

    assert response.status_code == 404

    response = client.post(
        f"{workspace_url}/members",
        headers=owner_headers,
        json={
            "email": member["email"],
            "role": "member",
        },
    )

    assert response.status_code == 201

    response = client.get(
        project_url,
        headers=member_headers,
    )

    assert response.status_code == 404

    response = client.get(
        f"{project_url}/members",
        headers=owner_headers,
    )

    assert response.status_code == 200

    member_ids = [
        item["user_id"] for item in response.json()
    ]

    assert member["id"] not in member_ids