import type {
    ProjectRole,
} from "../types/project";

import type {
    Task,
    TaskAssignee,
} from "../types/task";


export function canManageTasks(
    role: ProjectRole,
): boolean {

    return (
        role === "owner" ||
        role === "admin" ||
        role === "manager"
    );

}


export function canEditTask(
    role: ProjectRole,
    userId: number,
    task: Task,
): boolean {

    return (
        canManageTasks(role) ||
        task.assignee_id === userId
    );

}


export function canDeleteTask(
    role: ProjectRole,
): boolean {

    return canManageTasks(role);

}


export function getAssignableUsers(
    role: ProjectRole,
    userId: number,
    assignees: TaskAssignee[],
): TaskAssignee[] {

    if (canManageTasks(role)) {

        return assignees;

    }

    return assignees.filter(
        (user) => user.id === userId
    );

}