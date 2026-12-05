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