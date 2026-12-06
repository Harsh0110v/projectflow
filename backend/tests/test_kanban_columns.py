from uuid import uuid4

import pytest

from fastapi.testclient import TestClient
from sqlalchemy import delete

from app.main import app
from app.database import SessionLocal
from app.models.user import User


@pytest.fixture
def kanban_setup():

    client = TestClient(app)

    suffix = uuid4().hex[:12]

    password = "TemporaryTestPassword123"

    user_ids = []
    workspace_url = None
    owner_headers = None

    accounts = {}

    try:

        for role in ["owner", "member", "outsider"]:

            email = f"kanban-test-{role}-{suffix}@example.com"

            response = client.post(
                "/auth/register",
                json={
                    "full_name": f"Kanban Test {role}",
                    "email": email,
                    "password": password,
                },
            )

            assert response.status_code == 201

            user_ids.append(response.json()["id"])

            response = client.post(
                "/auth/login",
                json={
                    "email": email,
                    "password": password,
                },
            )

            assert response.status_code == 200

            accounts[role] = {
                "email": email,
                "headers": {
                    "Authorization": (
                        f"Bearer {response.json()['access_token']}"
                    ),
                },
            }

        owner_headers = accounts["owner"]["headers"]

        response = client.post(
            "/workspaces",
            headers=owner_headers,
            json={
                "name": f"Kanban Test {suffix}",
            },
        )

        assert response.status_code == 201

        workspace_id = response.json()["id"]

        workspace_url = f"/workspaces/{workspace_id}"

        response = client.post(
            f"{workspace_url}/members",
            headers=owner_headers,
            json={
                "email": accounts["member"]["email"],
                "role": "member",
            },
        )

        assert response.status_code == 201

        response = client.post(
            f"{workspace_url}/projects",
            headers=owner_headers,
            json={
                "name": "Kanban Test Project",
            },
        )

        assert response.status_code == 201

        project_id = response.json()["id"]

        project_url = (
            f"{workspace_url}/projects/{project_id}"
        )

        response = client.post(
            f"{project_url}/members",
            headers=owner_headers,
            json={
                "email": accounts["member"]["email"],
                "role": "member",
            },
        )

        assert response.status_code == 201

        yield {
            "client": client,
            "accounts": accounts,
            "workspace_url": workspace_url,
            "project_url": project_url,
            "columns_url": f"{project_url}/columns",
            "project_id": project_id,
        }

    finally:

        if workspace_url and owner_headers:

            response = client.delete(
                workspace_url,
                headers=owner_headers,
            )

            assert response.status_code == 200

        if user_ids:

            with SessionLocal() as db:

                db.execute(
                    delete(User).where(
                        User.id.in_(user_ids)
                    )
                )

                db.commit()

        client.close()


def get_headers(setup, role="owner"):

    return setup["accounts"][role]["headers"]


def get_columns(setup, role="owner"):

    response = setup["client"].get(
        setup["columns_url"],
        headers=get_headers(setup, role),
    )

    assert response.status_code == 200

    return response.json()


def create_column(setup, name, role="owner"):

    return setup["client"].post(
        setup["columns_url"],
        headers=get_headers(setup, role),
        json={"name": name},
    )


def test_default_columns(kanban_setup):

    columns = get_columns(kanban_setup)

    assert len(columns) == 4

    assert [c["name"] for c in columns] == [
        "To Do",
        "In Progress",
        "Review",
        "Done",
    ]

    assert [c["position"] for c in columns] == [
        1, 2, 3, 4
    ]

    assert all(c["is_default"] for c in columns)

    assert [c["is_completed"] for c in columns] == [
        False,
        False,
        False,
        True,
    ]


@pytest.mark.parametrize(
    "role",
    ["owner", "member"],
)
def test_create_custom_column(kanban_setup, role):

    response = create_column(
        kanban_setup,
        "Testing",
        role,
    )

    assert response.status_code == 201

    column = response.json()

    assert column["name"] == "Testing"
    assert column["is_default"] is False
    assert column["is_completed"] is False

    columns = get_columns(kanban_setup)

    assert len(columns) == 5

    assert columns[-2]["name"] == "Testing"
    assert columns[-1]["name"] == "Done"

    assert [c["position"] for c in columns] == [
        1, 2, 3, 4, 5
    ]


@pytest.mark.parametrize(
    "name",
    ["To Do", "to do", "  Review  "],
)
def test_duplicate_column_name(kanban_setup, name):

    response = create_column(
        kanban_setup,
        name,
    )

    assert response.status_code == 409


@pytest.mark.parametrize(
    "name",
    ["", "A", "   ", "A" * 101],
)
def test_invalid_column_name(kanban_setup, name):

    response = create_column(
        kanban_setup,
        name,
    )

    assert response.status_code == 422


def test_rename_custom_column(kanban_setup):

    response = create_column(
        kanban_setup,
        "Testing",
    )

    assert response.status_code == 201

    column_id = response.json()["id"]

    response = kanban_setup["client"].patch(
        f"{kanban_setup['columns_url']}/{column_id}",
        headers=get_headers(kanban_setup),
        json={
            "name": "Quality Assurance",
        },
    )

    assert response.status_code == 200

    assert response.json()["name"] == (
        "Quality Assurance"
    )

    columns = get_columns(kanban_setup)

    assert columns[-2]["name"] == (
        "Quality Assurance"
    )


def test_rename_duplicate_column(kanban_setup):

    response = create_column(
        kanban_setup,
        "Testing",
    )

    assert response.status_code == 201

    column_id = response.json()["id"]

    response = kanban_setup["client"].patch(
        f"{kanban_setup['columns_url']}/{column_id}",
        headers=get_headers(kanban_setup),
        json={"name": "Review"},
    )

    assert response.status_code == 409


@pytest.mark.parametrize(
    "index",
    [0, 1, 2, 3],
)
def test_default_column_rename_protection(
    kanban_setup,
    index,
):

    columns = get_columns(kanban_setup)

    column_id = columns[index]["id"]

    response = kanban_setup["client"].patch(
        f"{kanban_setup['columns_url']}/{column_id}",
        headers=get_headers(kanban_setup),
        json={"name": "Changed Column"},
    )

    assert response.status_code == 403


@pytest.mark.parametrize(
    "index",
    [0, 1, 2, 3],
)
def test_default_column_delete_protection(
    kanban_setup,
    index,
):

    columns = get_columns(kanban_setup)

    column_id = columns[index]["id"]

    response = kanban_setup["client"].delete(
        f"{kanban_setup['columns_url']}/{column_id}",
        headers=get_headers(kanban_setup),
    )

    assert response.status_code == 403


def test_delete_custom_column(kanban_setup):

    response = create_column(
        kanban_setup,
        "Testing",
    )

    assert response.status_code == 201

    column_id = response.json()["id"]

    response = kanban_setup["client"].delete(
        f"{kanban_setup['columns_url']}/{column_id}",
        headers=get_headers(kanban_setup),
    )

    assert response.status_code == 200

    columns = get_columns(kanban_setup)

    assert len(columns) == 4

    assert [c["position"] for c in columns] == [
        1, 2, 3, 4
    ]


def test_reorder_custom_column(kanban_setup):

    response = create_column(
        kanban_setup,
        "Testing",
    )

    assert response.status_code == 201

    columns = get_columns(kanban_setup)

    ids = [column["id"] for column in columns]

    ids[2], ids[3] = ids[3], ids[2]

    response = kanban_setup["client"].patch(
        f"{kanban_setup['columns_url']}/reorder",
        headers=get_headers(kanban_setup),
        json={"column_ids": ids},
    )

    assert response.status_code == 200

    assert [
        column["name"]
        for column in response.json()
    ] == [
        "To Do",
        "In Progress",
        "Testing",
        "Review",
        "Done",
    ]

    assert [
        column["id"]
        for column in get_columns(kanban_setup)
    ] == ids


def test_invalid_default_order(kanban_setup):

    columns = get_columns(kanban_setup)

    ids = [column["id"] for column in columns]

    ids[1], ids[2] = ids[2], ids[1]

    response = kanban_setup["client"].patch(
        f"{kanban_setup['columns_url']}/reorder",
        headers=get_headers(kanban_setup),
        json={"column_ids": ids},
    )

    assert response.status_code == 422


@pytest.mark.parametrize(
    "edge",
    ["first", "last"],
)
def test_board_edge_protection(kanban_setup, edge):

    response = create_column(
        kanban_setup,
        "Testing",
    )

    assert response.status_code == 201

    columns = get_columns(kanban_setup)

    ids = [column["id"] for column in columns]

    custom_id = ids.pop(3)

    if edge == "first":

        ids.insert(0, custom_id)

    else:

        ids.append(custom_id)

    response = kanban_setup["client"].patch(
        f"{kanban_setup['columns_url']}/reorder",
        headers=get_headers(kanban_setup),
        json={"column_ids": ids},
    )

    assert response.status_code == 422


def test_duplicate_reorder_ids(kanban_setup):

    columns = get_columns(kanban_setup)

    ids = [column["id"] for column in columns]

    ids[1] = ids[0]

    response = kanban_setup["client"].patch(
        f"{kanban_setup['columns_url']}/reorder",
        headers=get_headers(kanban_setup),
        json={"column_ids": ids},
    )

    assert response.status_code == 422


def test_missing_reorder_ids(kanban_setup):

    response = create_column(
        kanban_setup,
        "Testing",
    )

    assert response.status_code == 201

    columns = get_columns(kanban_setup)

    ids = [column["id"] for column in columns]

    ids.pop(3)

    response = kanban_setup["client"].patch(
        f"{kanban_setup['columns_url']}/reorder",
        headers=get_headers(kanban_setup),
        json={"column_ids": ids},
    )

    assert response.status_code == 422


def test_member_can_view_board(kanban_setup):

    columns = get_columns(
        kanban_setup,
        "member",
    )

    assert len(columns) == 4


def test_unauthenticated_access(kanban_setup):

    response = kanban_setup["client"].get(
        kanban_setup["columns_url"],
    )

    assert response.status_code == 401


@pytest.mark.parametrize(
    "method",
    ["GET", "POST", "PATCH", "DELETE", "REORDER"],
)
def test_outsider_access(kanban_setup, method):

    client = kanban_setup["client"]

    url = kanban_setup["columns_url"]

    headers = get_headers(
        kanban_setup,
        "outsider",
    )

    columns = get_columns(kanban_setup)

    column_id = columns[0]["id"]

    if method == "GET":

        response = client.get(
            url,
            headers=headers,
        )

    elif method == "POST":

        response = client.post(
            url,
            headers=headers,
            json={"name": "Testing"},
        )

    elif method == "PATCH":

        response = client.patch(
            f"{url}/{column_id}",
            headers=headers,
            json={"name": "Changed"},
        )

    elif method == "REORDER":

        response = client.patch(
            f"{url}/reorder",
            headers=headers,
            json={
                "column_ids": [
                    c["id"] for c in columns
                ],
            },
        )

    else:

        response = client.delete(
            f"{url}/{column_id}",
            headers=headers,
        )

    assert response.status_code == 404


def test_cross_project_column_access(kanban_setup):

    client = kanban_setup["client"]

    headers = get_headers(kanban_setup)

    response = client.post(
        f"{kanban_setup['workspace_url']}/projects",
        headers=headers,
        json={"name": "Second Test Project"},
    )

    assert response.status_code == 201

    second_project_id = response.json()["id"]

    second_url = (
        f"{kanban_setup['workspace_url']}"
        f"/projects/{second_project_id}/columns"
    )

    response = client.post(
        second_url,
        headers=headers,
        json={"name": "External Column"},
    )

    assert response.status_code == 201

    external_column_id = response.json()["id"]

    original_url = kanban_setup["columns_url"]

    response = client.patch(
        f"{original_url}/{external_column_id}",
        headers=headers,
        json={"name": "Unauthorized Change"},
    )

    assert response.status_code == 404

    response = client.delete(
        f"{original_url}/{external_column_id}",
        headers=headers,
    )

    assert response.status_code == 404

    response = client.get(
        second_url,
        headers=headers,
    )

    assert response.status_code == 200

    assert any(
        column["id"] == external_column_id
        and column["name"] == "External Column"
        for column in response.json()
    )
    