from app.ai.generator import generate_structured_response

from app.ai.exceptions import AIInvalidResponseError

from app.ai.planner_prompts import (
    PLANNER_SYSTEM_INSTRUCTION,
    build_planner_prompt,
)

from app.schemas.ai_planner import (
    AIPlanRequest,
    AIProjectPlan,
)


def generate_project_plan(
    project_name: str,
    request: AIPlanRequest,
) -> AIProjectPlan:

    prompt = build_planner_prompt(
        project_name=project_name,
        project_description=request.project_description,
        task_count=request.task_count,
    )

    plan = generate_structured_response(
        prompt=prompt,
        response_model=AIProjectPlan,
        system_instruction=PLANNER_SYSTEM_INSTRUCTION,
    )

    if len(plan.tasks) != request.task_count:

        raise AIInvalidResponseError(
            "The AI generated an incorrect number of tasks. "
            "Please try again."
        )

    return plan