from unittest.mock import patch

import pytest

from app.core.security import create_access_token


@pytest.mark.parametrize("headers", [
    {},
    {"Authorization": "Bearer invalid-token"},
    {"Authorization": "Basic invalid-token"},
])
def test_invalid_authentication(client, headers):
    response = client.get("/auth/me", headers=headers)
    assert response.status_code == 401


def test_nonexistent_user(client):
    token = create_access_token(2147483647)
    response = client.get(
        "/auth/me",
        headers={"Authorization": f"Bearer {token}"},
    )
    assert response.status_code == 401


def test_inactive_user(client):
    token = create_access_token(1)

    with patch("app.core.dependencies.Session.get") as mock:
        mock.return_value.is_active = False

        response = client.get(
            "/auth/me",
            headers={"Authorization": f"Bearer {token}"},
        )

    assert response.status_code == 401