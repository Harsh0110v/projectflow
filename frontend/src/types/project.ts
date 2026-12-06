export type ProjectRole =
  | "owner"
  | "admin"
  | "manager"
  | "member";

export type AssignedProjectRole =
  | "manager"
  | "member";

export interface Project {
  id: number;
  workspace_id: number;
  name: string;
  description: string | null;
  created_by: number;
  start_date: string | null;
  deadline: string | null;
  created_at: string;
  updated_at: string;
  role: ProjectRole;
}

export interface ProjectCreate {
  name: string;
  description?: string | null;
  start_date?: string | null;
  deadline?: string | null;
}

export interface ProjectUpdate {
  name?: string;
  description?: string | null;
  start_date?: string | null;
  deadline?: string | null;
}

export interface ProjectMember {
  id: number;
  project_id: number;
  user_id: number;
  full_name: string;
  email: string;
  role: AssignedProjectRole;
  joined_at: string;
}

export interface ProjectMemberCreate {
  email: string;
  role: AssignedProjectRole;
}

export interface ProjectMemberUpdate {
  role: AssignedProjectRole;
}