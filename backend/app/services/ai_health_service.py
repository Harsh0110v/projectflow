from app.ai.generator import generate_structured_response
from app.ai.health_prompts import HEALTH_SYSTEM_INSTRUCTION, build_health_prompt
from app.schemas.ai_health import AIHealthAdvice, AIHealthResponse, ProjectHealthMetrics
from app.services.project_risk_service import assess_project_risk


def generate_health_advice(project_id: int, project_name: str,
                           metrics: ProjectHealthMetrics):
    risk, indicators = assess_project_risk(metrics)

    prompt = build_health_prompt(project_name, metrics, risk, indicators)

    advice = generate_structured_response(
        prompt,
        AIHealthAdvice,
        system_instruction=HEALTH_SYSTEM_INSTRUCTION,
    )

    return AIHealthResponse(
        project_id=project_id,
        risk_level=risk,
        risk_indicators=indicators,
        metrics=metrics,
        advice=advice,
    )