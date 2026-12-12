import { apiRequest } from "./api";

import type {
  AIPlanRequest,
  AIProposal,
  AIProposalApproval,
  AIProposalApprovalResponse,
} from "../types/aiPlanner";

function getPlannerUrl(workspaceId: number, projectId: number) {
  return `/workspaces/${workspaceId}/projects/${projectId}/ai-planner`;
}

export function generateAIPlan(
  workspaceId: number,
  projectId: number,
  data: AIPlanRequest,
  token: string,
) {
  return apiRequest<AIProposal>(
    `${getPlannerUrl(workspaceId, projectId)}/generate`,
    {
      method: "POST",
      headers: { Authorization: `Bearer ${token}` },
      body: JSON.stringify(data),
    },
  );
}

export function getAIProposals(
  workspaceId: number,
  projectId: number,
  token: string,
  limit = 20,
) {
  return apiRequest<AIProposal[]>(
    `${getPlannerUrl(workspaceId, projectId)}/proposals?limit=${limit}`,
    {
      headers: { Authorization: `Bearer ${token}` },
    },
  );
}

export function getAIProposal(
  workspaceId: number,
  projectId: number,
  proposalId: number,
  token: string,
) {
  return apiRequest<AIProposal>(
    `${getPlannerUrl(workspaceId, projectId)}/proposals/${proposalId}`,
    {
      headers: { Authorization: `Bearer ${token}` },
    },
  );
}

export function approveAIProposal(
  workspaceId: number,
  projectId: number,
  proposalId: number,
  data: AIProposalApproval,
  token: string,
) {
  return apiRequest<AIProposalApprovalResponse>(
    `${getPlannerUrl(workspaceId, projectId)}/proposals/${proposalId}/approve`,
    {
      method: "POST",
      headers: { Authorization: `Bearer ${token}` },
      body: JSON.stringify(data),
    },
  );
}

export function rejectAIProposal(
  workspaceId: number,
  projectId: number,
  proposalId: number,
  token: string,
) {
  return apiRequest<AIProposal>(
    `${getPlannerUrl(workspaceId, projectId)}/proposals/${proposalId}/reject`,
    {
      method: "POST",
      headers: { Authorization: `Bearer ${token}` },
    },
  );
}