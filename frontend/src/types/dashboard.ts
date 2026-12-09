import type { TaskPriority } from "./task";


export interface DashboardSummary {

    total_workspaces: number;
    total_projects: number;
    total_tasks: number;
    completed_tasks: number;
    pending_tasks: number;
    overdue_tasks: number;
    completion_percentage: number;

}


export interface TaskStatusSummary {

    status: string;
    count: number;

}


export interface TaskPrioritySummary {

    priority: TaskPriority;
    count: number;

}


export interface ProjectProgress {

    project_id: number;
    workspace_id: number;
    project_name: string;
    total_tasks: number;
    completed_tasks: number;
    overdue_tasks: number;
    completion_percentage: number;
    deadline: string | null;

}


export interface DashboardTask {

    task_id: number;
    project_id: number;
    workspace_id: number;
    project_name: string;
    title: string;
    priority: TaskPriority;
    column_name: string;
    deadline: string | null;
    is_completed: boolean;
    is_overdue: boolean;

}


export interface DashboardResponse {

    summary: DashboardSummary;
    task_status: TaskStatusSummary[];
    task_priorities: TaskPrioritySummary[];
    projects: ProjectProgress[];
    my_tasks: DashboardTask[];

}