from concurrent.futures import ThreadPoolExecutor
from threading import Barrier
from unittest.mock import patch

from app.schemas.ai_planner import AIProjectPlan


def test_concurrent_proposal_approval(
    client, project_environment, sample_plan_data, request_data
):
    env = project_environment
    headers = env["users"]["owner"]["headers"]
    url = env["planner_url"]

    with patch(
        "app.services.ai_planner_service.generate_structured_response"
    ) as mock:
        mock.return_value = AIProjectPlan.model_validate(sample_plan_data)

        response = client.post(
            f"{url}/generate", headers=headers, json=request_data
        )

    assert response.status_code == 201
    proposal_id = response.json()["id"]
    barrier = Barrier(2)

    def approve():
        barrier.wait(timeout=10)
        return client.post(
            f"{url}/proposals/{proposal_id}/approve",
            headers=headers,
            json={"tasks": sample_plan_data["tasks"]},
        ).status_code

    with ThreadPoolExecutor(max_workers=2) as executor:
        results = list(executor.map(lambda _: approve(), range(2)))

    assert sorted(results) == [200, 409]

    response = client.get(
        f"{env['project_url']}/tasks", headers=headers
    )

    assert response.status_code == 200
    assert len(response.json()) == 3