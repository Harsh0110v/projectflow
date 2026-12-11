import { apiRequest } from "./api";

import type {
    AIPlanRequest,
    AIProposal,
} from "../types/aiPlanner";


function getPlannerUrl(
    workspaceId: number,
    projectId: number,
): string {

    return (
        `/workspaces/${workspaceId}` +
        `/projects/${projectId}/ai-planner`
    );
}


export async function generateAIPlan(
    workspaceId: number,
    projectId: number,
    data: AIPlanRequest,
    token: string,
): Promise<AIProposal> {

    return apiRequest<AIProposal>(
        `${getPlannerUrl(workspaceId, projectId)}/generate`,
        {
            method: "POST",
            headers: {
                Authorization: `Bearer ${token}`,
            },
            body: JSON.stringify(data),
        },
    );
}


export async function getAIProposals(
    workspaceId: number,
    projectId: number,
    token: string,
    limit = 20,
): Promise<AIProposal[]> {

    return apiRequest<AIProposal[]>(
        `${getPlannerUrl(workspaceId, projectId)}` +
        `/proposals?limit=${limit}`,
        {
            method: "GET",
            headers: {
                Authorization: `Bearer ${token}`,
            },
        },
    );
}


export async function getAIProposal(
    workspaceId: number,
    projectId: number,
    proposalId: number,
    token: string,
): Promise<AIProposal> {

    return apiRequest<AIProposal>(
        `${getPlannerUrl(workspaceId, projectId)}` +
        `/proposals/${proposalId}`,
        {
            method: "GET",
            headers: {
                Authorization: `Bearer ${token}`,
            },
        },
    );
}