import { apiRequest } from "./api";

import type {
  Project,
  ProjectCreate,
  ProjectUpdate,
} from "../types/project";

import type { MessageResponse } from "../types/workspace";


function authHeaders(token: string) {
  return {
    Authorization: `Bearer ${token}`,
  };
}


export function getProjects(
  workspaceId: number,
  token: string,
) {
  return apiRequest<Project[]>(
    `/workspaces/${workspaceId}/projects`,
    {
      method: "GET",
      headers: authHeaders(token),
    },
  );
}


export function getProject(
  workspaceId: number,
  projectId: number,
  token: string,
) {
  return apiRequest<Project>(
    `/workspaces/${workspaceId}/projects/${projectId}`,
    {
      method: "GET",
      headers: authHeaders(token),
    },
  );
}


export function createProject(
  workspaceId: number,
  data: ProjectCreate,
  token: string,
) {
  return apiRequest<Project>(
    `/workspaces/${workspaceId}/projects`,
    {
      method: "POST",
      headers: authHeaders(token),
      body: JSON.stringify(data),
    },
  );
}


export function updateProject(
  workspaceId: number,
  projectId: number,
  data: ProjectUpdate,
  token: string,
) {
  return apiRequest<Project>(
    `/workspaces/${workspaceId}/projects/${projectId}`,
    {
      method: "PATCH",
      headers: authHeaders(token),
      body: JSON.stringify(data),
    },
  );
}


export function deleteProject(
  workspaceId: number,
  projectId: number,
  token: string,
) {
  return apiRequest<MessageResponse>(
    `/workspaces/${workspaceId}/projects/${projectId}`,
    {
      method: "DELETE",
      headers: authHeaders(token),
    },
  );
}