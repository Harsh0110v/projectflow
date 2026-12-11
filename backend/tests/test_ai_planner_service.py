from copy import deepcopy
from unittest.mock import patch

import pytest

from pydantic import ValidationError

from app.ai.exceptions import AIInvalidResponseError

from app.ai.planner_prompts import (
    PLANNER_SYSTEM_INSTRUCTION,
    build_planner_prompt,
)

from app.schemas.ai_planner import (
    AIPlanRequest,
    AIProjectPlan,
)

from app.services.ai_planner_service import (
    generate_project_plan,
)


@pytest.fixture
def request_data():

    return {
        "project_description": (
            "Build a project management application "
            "with authentication and task management."
        ),
        "task_count": 3,
    }


@pytest.fixture
def sample_plan_data():

    return {
        "project_summary": (
            "A project management platform for teams."
        ),
        "recommended_first_step": (
            "Define the project requirements."
        ),
        "tasks": [
            {
                "title": "Define requirements",
                "description": (
                    "Document all functional requirements."
                ),
                "phase": "Planning",
                "suggested_order": 1,
                "priority": "high",
                "priority_reason": (
                    "Requirements guide development."
                ),
            },
            {
                "title": "Implement authentication",
                "description": (
                    "Develop secure registration and login."
                ),
                "phase": "Implementation",
                "suggested_order": 2,
                "priority": "high",
                "priority_reason": (
                    "Authentication protects user data."
                ),
            },
            {
                "title": "Test application",
                "description": (
                    "Verify all implemented features."
                ),
                "phase": "Testing",
                "suggested_order": 3,
                "priority": "medium",
                "priority_reason": (
                    "Testing ensures application quality."
                ),
            },
        ],
    }


def test_default_task_count():

    request = AIPlanRequest(
        project_description=(
            "Build a project management application."
        )
    )

    assert request.task_count == 8


@pytest.mark.parametrize(
    "task_count",
    [2, 16, 0, -1],
)
def test_invalid_task_count(
    request_data,
    task_count,
):

    request_data["task_count"] = task_count

    with pytest.raises(ValidationError):

        AIPlanRequest.model_validate(request_data)


def test_short_project_description(request_data):

    request_data["project_description"] = "Build app"

    with pytest.raises(ValidationError):

        AIPlanRequest.model_validate(request_data)


def test_description_whitespace_removed(request_data):

    description = request_data["project_description"]

    request_data["project_description"] = (
        f"   {description}   "
    )

    request = AIPlanRequest.model_validate(
        request_data
    )

    assert request.project_description == description


def test_prompt_contains_project_name():

    prompt = build_planner_prompt(
        project_name="ProjectFlow",
        project_description=(
            "Build a project management application."
        ),
        task_count=3,
    )

    assert "ProjectFlow" in prompt


def test_prompt_contains_project_description():

    description = (
        "Build a secure team collaboration platform."
    )

    prompt = build_planner_prompt(
        project_name="ProjectFlow",
        project_description=description,
        task_count=3,
    )

    assert description in prompt


def test_prompt_contains_requested_task_count():

    prompt = build_planner_prompt(
        project_name="ProjectFlow",
        project_description=(
            "Build a project management application."
        ),
        task_count=5,
    )

    assert "Generate exactly 5" in prompt


def test_valid_generated_plan(sample_plan_data):

    plan = AIProjectPlan.model_validate(
        sample_plan_data
    )

    assert len(plan.tasks) == 3

    assert plan.tasks[0].suggested_order == 1

    assert plan.tasks[0].priority.value == "high"


def test_duplicate_task_titles_rejected(
    sample_plan_data,
):

    sample_plan_data["tasks"][1]["title"] = (
        sample_plan_data["tasks"][0]["title"]
    )

    with pytest.raises(ValidationError):

        AIProjectPlan.model_validate(
            sample_plan_data
        )


def test_case_insensitive_duplicate_titles(
    sample_plan_data,
):

    sample_plan_data["tasks"][1]["title"] = (
        sample_plan_data["tasks"][0]["title"].upper()
    )

    with pytest.raises(ValidationError):

        AIProjectPlan.model_validate(
            sample_plan_data
        )


def test_duplicate_task_order_rejected(
    sample_plan_data,
):

    sample_plan_data["tasks"][1]["suggested_order"] = 1

    with pytest.raises(ValidationError):

        AIProjectPlan.model_validate(
            sample_plan_data
        )


def test_missing_task_order_rejected(
    sample_plan_data,
):

    sample_plan_data["tasks"][2]["suggested_order"] = 4

    with pytest.raises(ValidationError):

        AIProjectPlan.model_validate(
            sample_plan_data
        )


def test_generated_tasks_sorted_by_order(
    sample_plan_data,
):

    sample_plan_data["tasks"].reverse()

    plan = AIProjectPlan.model_validate(
        sample_plan_data
    )

    orders = [
        task.suggested_order
        for task in plan.tasks
    ]

    assert orders == [1, 2, 3]


def test_invalid_priority_rejected(
    sample_plan_data,
):

    sample_plan_data["tasks"][0]["priority"] = (
        "urgent"
    )

    with pytest.raises(ValidationError):

        AIProjectPlan.model_validate(
            sample_plan_data
        )


def test_missing_task_description_rejected(
    sample_plan_data,
):

    del sample_plan_data["tasks"][0]["description"]

    with pytest.raises(ValidationError):

        AIProjectPlan.model_validate(
            sample_plan_data
        )


def test_generate_project_plan(
    request_data,
    sample_plan_data,
):

    request = AIPlanRequest.model_validate(
        request_data
    )

    expected_plan = AIProjectPlan.model_validate(
        sample_plan_data
    )

    with patch(
        "app.services.ai_planner_service."
        "generate_structured_response",
        return_value=expected_plan,
    ) as generator:

        result = generate_project_plan(
            project_name="ProjectFlow",
            request=request,
        )

    assert result == expected_plan

    generator.assert_called_once()

    arguments = generator.call_args

    passed_values = (
        list(arguments.args)
        + list(arguments.kwargs.values())
    )

    assert AIProjectPlan in passed_values

    assert PLANNER_SYSTEM_INSTRUCTION in passed_values


def test_incorrect_generated_task_count(
    request_data,
    sample_plan_data,
):

    request_data = deepcopy(request_data)

    request_data["task_count"] = 5

    request = AIPlanRequest.model_validate(
        request_data
    )

    generated_plan = AIProjectPlan.model_validate(
        sample_plan_data
    )

    with patch(
        "app.services.ai_planner_service."
        "generate_structured_response",
        return_value=generated_plan,
    ):

        with pytest.raises(AIInvalidResponseError):

            generate_project_plan(
                project_name="ProjectFlow",
                request=request,
            )


def test_invalid_response_error_propagates(
    request_data,
):

    request = AIPlanRequest.model_validate(
        request_data
    )

    with patch(
        "app.services.ai_planner_service."
        "generate_structured_response",
        side_effect=AIInvalidResponseError(
            "Invalid AI response"
        ),
    ):

        with pytest.raises(AIInvalidResponseError):

            generate_project_plan(
                project_name="ProjectFlow",
                request=request,
            )