import { apiRequest } from "./api";
import type { AIHealthResponse } from "../types/aiHealth";

export function analyzeProjectHealth(
  workspaceId: number, projectId: number, token: string,
) {
  return apiRequest<AIHealthResponse>(
    `/workspaces/${workspaceId}/projects/${projectId}/ai-health/analyze`,
    {
      method: "POST",
      headers: { Authorization: `Bearer ${token}` },
    },
  );
}