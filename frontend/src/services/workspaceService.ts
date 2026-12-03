import { apiRequest } from "./api";

import type {
  Workspace,
  WorkspaceWithRole,
  WorkspaceCreate,
  WorkspaceUpdate,
  WorkspaceMember,
  WorkspaceMemberCreate,
  WorkspaceMemberUpdate,
  MessageResponse,
} from "../types/workspace";

function authHeaders(token: string) {
  return {
    Authorization: `Bearer ${token}`,
  };
}

export function getWorkspaces(token: string) {
  return apiRequest<WorkspaceWithRole[]>("/workspaces", {
    headers: authHeaders(token),
  });
}

export function getWorkspace(
  workspaceId: number,
  token: string
) {
  return apiRequest<WorkspaceWithRole>(
    `/workspaces/${workspaceId}`,
    {
      headers: authHeaders(token),
    }
  );
}

export function createWorkspace(
  data: WorkspaceCreate,
  token: string
) {
  return apiRequest<Workspace>("/workspaces", {
    method: "POST",
    headers: authHeaders(token),
    body: JSON.stringify(data),
  });
}

export function updateWorkspace(
  workspaceId: number,
  data: WorkspaceUpdate,
  token: string
) {
  return apiRequest<Workspace>(
    `/workspaces/${workspaceId}`,
    {
      method: "PATCH",
      headers: authHeaders(token),
      body: JSON.stringify(data),
    }
  );
}

export function deleteWorkspace(
  workspaceId: number,
  token: string
) {
  return apiRequest<MessageResponse>(
    `/workspaces/${workspaceId}`,
    {
      method: "DELETE",
      headers: authHeaders(token),
    }
  );
}

export function getWorkspaceMembers(
  workspaceId: number,
  token: string
) {
  return apiRequest<WorkspaceMember[]>(
    `/workspaces/${workspaceId}/members`,
    {
      headers: authHeaders(token),
    }
  );
}

export function addWorkspaceMember(
  workspaceId: number,
  data: WorkspaceMemberCreate,
  token: string
) {
  return apiRequest<WorkspaceMember>(
    `/workspaces/${workspaceId}/members`,
    {
      method: "POST",
      headers: authHeaders(token),
      body: JSON.stringify(data),
    }
  );
}

export function updateWorkspaceMember(
  workspaceId: number,
  userId: number,
  data: WorkspaceMemberUpdate,
  token: string
) {
  return apiRequest<WorkspaceMember>(
    `/workspaces/${workspaceId}/members/${userId}`,
    {
      method: "PATCH",
      headers: authHeaders(token),
      body: JSON.stringify(data),
    }
  );
}

export function removeWorkspaceMember(
  workspaceId: number,
  userId: number,
  token: string
) {
  return apiRequest<MessageResponse>(
    `/workspaces/${workspaceId}/members/${userId}`,
    {
      method: "DELETE",
      headers: authHeaders(token),
    }
  );
}