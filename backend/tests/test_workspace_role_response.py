import pytest


@pytest.mark.parametrize("role", ["owner", "admin", "member"])
def test_workspace_response_role(client, project_environment, role):
    env = project_environment
    headers = env["users"][role]["headers"]

    response = client.get(env["workspace_url"], headers=headers)

    assert response.status_code == 200
    assert response.json()["role"] == role


def test_workspace_response_outsider(client, project_environment):
    env = project_environment
    headers = env["users"]["outsider"]["headers"]

    response = client.get(env["workspace_url"], headers=headers)

    assert response.status_code == 404