import type { TaskPriority } from "./task";


export type CalendarEventType = "task" | "project";


export interface CalendarEvent {

    id: string;
    title: string;
    event_type: CalendarEventType;
    date: string;

    workspace_id: number;
    project_id: number;
    project_name: string;

    task_id: number | null;

    assignee_id: number | null;
    assignee_name: string | null;

    priority: TaskPriority | null;

    is_completed: boolean;
    is_overdue: boolean;

}


export interface CalendarProject {

    id: number;
    name: string;
    workspace_id: number;

}


export interface CalendarAssignee {

    id: number;
    full_name: string;

}


export interface CalendarResponse {

    events: CalendarEvent[];

    projects: CalendarProject[];

    assignees: CalendarAssignee[];

}


export interface CalendarFilters {

    projectId: string;

    assigneeId: string;

    eventType: "all" | CalendarEventType;

    showCompleted: boolean;

}