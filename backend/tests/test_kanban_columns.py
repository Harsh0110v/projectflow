import pytest


@pytest.fixture
def kanban_setup(client, project_environment):
    return {
        **project_environment,
        "client": client,
        "accounts": project_environment["users"],
        "columns_url": f"{project_environment['project_url']}/columns",
    }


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


def rename_column(setup, column_id, name):
    return setup["client"].patch(
        f"{setup['columns_url']}/{column_id}",
        headers=get_headers(setup),
        json={"name": name},
    )


def delete_column(setup, column_id):
    return setup["client"].delete(
        f"{setup['columns_url']}/{column_id}",
        headers=get_headers(setup),
    )


def reorder_columns(setup, ids):
    return setup["client"].patch(
        f"{setup['columns_url']}/reorder",
        headers=get_headers(setup),
        json={"column_ids": ids},
    )


def create_testing_column(setup):
    response = create_column(setup, "Testing")

    assert response.status_code == 201
    return response.json()["id"]


def get_column_ids(setup):
    return [column["id"] for column in get_columns(setup)]


def test_default_columns(kanban_setup):
    columns = get_columns(kanban_setup)

    assert len(columns) == 4

    assert [c["name"] for c in columns] == [
        "To Do", "In Progress", "Review", "Done"
    ]

    assert [c["position"] for c in columns] == [1, 2, 3, 4]
    assert all(c["is_default"] for c in columns)

    assert [c["is_completed"] for c in columns] == [
        False, False, False, True
    ]


@pytest.mark.parametrize("role", ["owner", "member"])
def test_create_custom_column(kanban_setup, role):
    response = create_column(kanban_setup, "Testing", role)

    assert response.status_code == 201

    column = response.json()

    assert column["name"] == "Testing"
    assert column["is_default"] is False
    assert column["is_completed"] is False

    columns = get_columns(kanban_setup)

    assert len(columns) == 5
    assert columns[-2]["name"] == "Testing"
    assert columns[-1]["name"] == "Done"
    assert [c["position"] for c in columns] == [1, 2, 3, 4, 5]


@pytest.mark.parametrize("name", ["To Do", "to do", "  Review  "])
def test_duplicate_column_name(kanban_setup, name):
    response = create_column(kanban_setup, name)

    assert response.status_code == 409


@pytest.mark.parametrize("name", ["", "A", "   ", "A" * 101])
def test_invalid_column_name(kanban_setup, name):
    response = create_column(kanban_setup, name)

    assert response.status_code == 422


def test_rename_custom_column(kanban_setup):
    column_id = create_testing_column(kanban_setup)

    response = rename_column(
        kanban_setup, column_id, "Quality Assurance"
    )

    assert response.status_code == 200
    assert response.json()["name"] == "Quality Assurance"

    columns = get_columns(kanban_setup)

    assert columns[-2]["name"] == "Quality Assurance"


def test_rename_duplicate_column(kanban_setup):
    column_id = create_testing_column(kanban_setup)

    response = rename_column(kanban_setup, column_id, "Review")

    assert response.status_code == 409


@pytest.mark.parametrize("index", [0, 1, 2, 3])
def test_default_column_rename_protection(kanban_setup, index):
    column_id = get_column_ids(kanban_setup)[index]

    response = rename_column(
        kanban_setup, column_id, "Changed Column"
    )

    assert response.status_code == 403


@pytest.mark.parametrize("index", [0, 1, 2, 3])
def test_default_column_delete_protection(kanban_setup, index):
    column_id = get_column_ids(kanban_setup)[index]

    response = delete_column(kanban_setup, column_id)

    assert response.status_code == 403


def test_delete_custom_column(kanban_setup):
    column_id = create_testing_column(kanban_setup)

    response = delete_column(kanban_setup, column_id)

    assert response.status_code == 200

    columns = get_columns(kanban_setup)

    assert len(columns) == 4
    assert [c["position"] for c in columns] == [1, 2, 3, 4]


def test_reorder_custom_column(kanban_setup):
    create_testing_column(kanban_setup)

    ids = get_column_ids(kanban_setup)
    ids[2], ids[3] = ids[3], ids[2]

    response = reorder_columns(kanban_setup, ids)

    assert response.status_code == 200

    assert [column["name"] for column in response.json()] == [
        "To Do", "In Progress", "Testing", "Review", "Done"
    ]

    assert get_column_ids(kanban_setup) == ids


def test_invalid_default_order(kanban_setup):
    ids = get_column_ids(kanban_setup)
    ids[1], ids[2] = ids[2], ids[1]

    response = reorder_columns(kanban_setup, ids)

    assert response.status_code == 422


@pytest.mark.parametrize("edge", ["first", "last"])
def test_board_edge_protection(kanban_setup, edge):
    create_testing_column(kanban_setup)

    ids = get_column_ids(kanban_setup)
    custom_id = ids.pop(3)

    if edge == "first":
        ids.insert(0, custom_id)
    else:
        ids.append(custom_id)

    response = reorder_columns(kanban_setup, ids)

    assert response.status_code == 422


def test_duplicate_reorder_ids(kanban_setup):
    ids = get_column_ids(kanban_setup)
    ids[1] = ids[0]

    response = reorder_columns(kanban_setup, ids)

    assert response.status_code == 422


def test_missing_reorder_ids(kanban_setup):
    create_testing_column(kanban_setup)

    ids = get_column_ids(kanban_setup)
    ids.pop(3)

    response = reorder_columns(kanban_setup, ids)

    assert response.status_code == 422


def test_member_can_view_board(kanban_setup):
    columns = get_columns(kanban_setup, "member")

    assert len(columns) == 4


def test_unauthenticated_access(kanban_setup):
    response = kanban_setup["client"].get(
        kanban_setup["columns_url"]
    )

    assert response.status_code == 401


@pytest.mark.parametrize(
    "method", ["GET", "POST", "PATCH", "DELETE", "REORDER"]
)
def test_outsider_access(kanban_setup, method):
    client = kanban_setup["client"]
    url = kanban_setup["columns_url"]
    headers = get_headers(kanban_setup, "outsider")

    ids = get_column_ids(kanban_setup)
    column_id = ids[0]

    if method == "GET":
        response = client.get(url, headers=headers)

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
            json={"column_ids": ids},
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
    workspace_url = kanban_setup["workspace_url"]

    response = client.post(
        f"{workspace_url}/projects",
        headers=headers,
        json={"name": "Second Test Project"},
    )

    assert response.status_code == 201

    second_project_id = response.json()["id"]
    second_url = f"{workspace_url}/projects/{second_project_id}/columns"

    response = client.post(
        second_url,
        headers=headers,
        json={"name": "External Column"},
    )

    assert response.status_code == 201

    external_column_id = response.json()["id"]

    response = rename_column(
        kanban_setup, external_column_id, "Unauthorized Change"
    )

    assert response.status_code == 404

    response = delete_column(kanban_setup, external_column_id)

    assert response.status_code == 404

    response = client.get(second_url, headers=headers)

    assert response.status_code == 200

    assert any(
        column["id"] == external_column_id
        and column["name"] == "External Column"
        for column in response.json()
    )