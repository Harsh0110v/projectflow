export type TaskPriority = "high" | "medium" | "low";


export interface Task {

    id: number;

    project_id: number;

    column_id: number;

    title: string;

    description: string | null;

    assignee_id: number | null;

    created_by: number;

    priority: TaskPriority;

    deadline: string | null;

    created_at: string;

    updated_at: string;

}


export interface TaskCreate {

    title: string;

    column_id: number;

    description?: string | null;

    assignee_id?: number | null;

    priority?: TaskPriority;

    deadline?: string | null;

}


export interface TaskUpdate {

    title?: string;

    description?: string | null;

    column_id?: number;

    assignee_id?: number | null;

    priority?: TaskPriority;

    deadline?: string | null;

}


export interface TaskAssignee {

    id: number;

    full_name: string;

    email: string;

}