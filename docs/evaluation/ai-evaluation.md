# AI Evaluation

ProjectFlow uses Gemini for project planning and project health advice.

## Project Planner

Three different project descriptions were tested.

| Scenario | Tasks requested | Response time | Result |
|---|---:|---|---|
| E-commerce website | 8 | Around 10s | Passed |
| University management system | 8 | Around 10s | Passed |
| Small business website | 5 | Around 10s | Passed |

The generated plans were manually reviewed for relevance,
requirement coverage, priority and task ordering.

## Health Advisor

| Scenario | Expected risk | Result |
|---|---|---|
| All tasks completed | Low | Passed |
| Two overdue tasks | Medium | Passed |
| Four pending high-priority tasks | Medium | Passed |

The project metrics and risk levels matched the expected results.

## Results

All six manual evaluation scenarios passed.

The planner generated relevant tasks, while the health advisor
provided recommendations based on project metrics.

## Limitations

- AI responses may vary between requests.
- Free API usage has limits.
- Generated tasks require human approval.
- Risk levels are based on predefined rules.
- The evaluation uses a small number of scenarios.
- AI recommendations do not guarantee project success.

## Conclusion

The AI features performed as expected in the tested scenarios.
Human review remains necessary before applying AI suggestions.