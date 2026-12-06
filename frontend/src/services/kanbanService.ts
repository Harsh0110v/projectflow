import { apiRequest } from "./api";

import type {
  KanbanColumn,
  KanbanColumnCreate,
  KanbanColumnUpdate,
  KanbanColumnReorder,
} from "../types/kanban";

import type {
  MessageResponse,
} from "../types/workspace";


function authHeaders(token: string) {

  return {
    Authorization: `Bearer ${token}`,
  };

}


function columnEndpoint(
  workspaceId: number,
  projectId: number,
): string {

  return `/workspaces/${workspaceId}/projects/${projectId}/columns`;

}


export async function getColumns(
  workspaceId: number,
  projectId: number,
  token: string,
): Promise<KanbanColumn[]> {

  return apiRequest<KanbanColumn[]>(
    columnEndpoint(workspaceId, projectId),
    {
      method: "GET",
      headers: authHeaders(token),
    },
  );

}


export async function createColumn(
  workspaceId: number,
  projectId: number,
  data: KanbanColumnCreate,
  token: string,
): Promise<KanbanColumn> {

  return apiRequest<KanbanColumn>(
    columnEndpoint(workspaceId, projectId),
    {
      method: "POST",
      headers: authHeaders(token),
      body: JSON.stringify(data),
    },
  );

}


export async function renameColumn(
  workspaceId: number,
  projectId: number,
  columnId: number,
  data: KanbanColumnUpdate,
  token: string,
): Promise<KanbanColumn> {

  return apiRequest<KanbanColumn>(
    `${columnEndpoint(workspaceId, projectId)}/${columnId}`,
    {
      method: "PATCH",
      headers: authHeaders(token),
      body: JSON.stringify(data),
    },
  );

}


export async function reorderColumns(
  workspaceId: number,
  projectId: number,
  data: KanbanColumnReorder,
  token: string,
): Promise<KanbanColumn[]> {

  return apiRequest<KanbanColumn[]>(
    `${columnEndpoint(workspaceId, projectId)}/reorder`,
    {
      method: "PATCH",
      headers: authHeaders(token),
      body: JSON.stringify(data),
    },
  );

}


export async function deleteColumn(
  workspaceId: number,
  projectId: number,
  columnId: number,
  token: string,
): Promise<MessageResponse> {

  return apiRequest<MessageResponse>(
    `${columnEndpoint(workspaceId, projectId)}/${columnId}`,
    {
      method: "DELETE",
      headers: authHeaders(token),
    },
  );

}