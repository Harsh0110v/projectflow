import { apiRequest } from "./api";

import type {
    Task,
    TaskCreate,
    TaskUpdate,
    TaskAssignee,
} from "../types/task";

import type {
    MessageResponse,
} from "../types/workspace";


function authHeaders(token: string) {

    return {
        Authorization: `Bearer ${token}`,
    };

}


function taskEndpoint(
    workspaceId: number,
    projectId: number,
) {

    return `/workspaces/${workspaceId}/projects/${projectId}/tasks`;

}


export function getTasks(
    workspaceId: number,
    projectId: number,
    token: string,
) {

    return apiRequest<Task[]>(
        taskEndpoint(workspaceId, projectId),
        {
            headers: authHeaders(token),
        },
    );

}


export function getTask(
    workspaceId: number,
    projectId: number,
    taskId: number,
    token: string,
) {

    return apiRequest<Task>(
        `${taskEndpoint(workspaceId, projectId)}/${taskId}`,
        {
            headers: authHeaders(token),
        },
    );

}


export function createTask(
    workspaceId: number,
    projectId: number,
    data: TaskCreate,
    token: string,
) {

    return apiRequest<Task>(
        taskEndpoint(workspaceId, projectId),
        {
            method: "POST",
            headers: authHeaders(token),
            body: JSON.stringify(data),
        },
    );

}


export function updateTask(
    workspaceId: number,
    projectId: number,
    taskId: number,
    data: TaskUpdate,
    token: string,
) {

    return apiRequest<Task>(
        `${taskEndpoint(workspaceId, projectId)}/${taskId}`,
        {
            method: "PATCH",
            headers: authHeaders(token),
            body: JSON.stringify(data),
        },
    );

}


export function deleteTask(
    workspaceId: number,
    projectId: number,
    taskId: number,
    token: string,
) {

    return apiRequest<MessageResponse>(
        `${taskEndpoint(workspaceId, projectId)}/${taskId}`,
        {
            method: "DELETE",
            headers: authHeaders(token),
        },
    );

}


export function getTaskAssignees(
    workspaceId: number,
    projectId: number,
    token: string,
) {

    return apiRequest<TaskAssignee[]>(
        `${taskEndpoint(workspaceId, projectId)}/assignees`,
        {
            headers: authHeaders(token),
        },
    );

}