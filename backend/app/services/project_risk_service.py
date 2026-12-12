from app.schemas.ai_health import ProjectHealthMetrics


def assess_project_risk(metrics: ProjectHealthMetrics):
    indicators = []
    risk = "low"

    if metrics.pending_tasks == 0:
        return risk, indicators

    if metrics.overdue_tasks > 0:
        indicators.append("The project has overdue tasks.")
        risk = "medium"

    if metrics.high_priority_pending > 0:
        indicators.append("High-priority tasks remain incomplete.")
        risk = "medium"

    if metrics.unassigned_tasks > 0:
        indicators.append("Some incomplete tasks have no assignee.")
        risk = "medium"

    if metrics.days_until_deadline is not None:
        if metrics.days_until_deadline < 0:
            indicators.append("The project deadline has passed.")
            risk = "high"
        elif metrics.days_until_deadline <= 7:
            indicators.append("The project deadline is approaching.")
            risk = "high"

    if metrics.overdue_tasks >= 3:
        risk = "high"

    return risk, indicators