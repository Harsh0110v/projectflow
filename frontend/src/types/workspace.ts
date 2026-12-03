export type WorkspaceRole = "owner" | "admin" | "member";

export interface Workspace {
  id: number;
  name: string;
  description: string | null;
  owner_id: number;
  created_at: string;
  updated_at: string;
}

export interface WorkspaceWithRole extends Workspace {
  role: WorkspaceRole;
}

export interface WorkspaceCreate {
  name: string;
  description?: string | null;
}

export interface WorkspaceUpdate {
  name?: string;
  description?: string | null;
}

export interface WorkspaceMember {
  id: number;
  workspace_id: number;
  user_id: number;
  full_name: string;
  email: string;
  role: WorkspaceRole;
  joined_at: string;
}

export interface WorkspaceMemberCreate {
  email: string;
  role: "admin" | "member";
}

export interface WorkspaceMemberUpdate {
  role: "admin" | "member";
}

export interface MessageResponse {
  message: string;
}