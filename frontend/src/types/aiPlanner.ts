import type { Task, TaskPriority } from "./task";

export type AIProposalStatus = "pending" | "approved" | "rejected";

export interface AIPlanRequest {
  project_description: string;
  task_count: number;
}

export interface AIGeneratedTask {
  title: string;
  description: string;
  phase: string;
  suggested_order: number;
  priority: TaskPriority;
  priority_reason: string;
}

export interface AIProjectPlan {
  project_summary: string;
  recommended_first_step: string;
  tasks: AIGeneratedTask[];
}

export interface AIProposalApproval {
  tasks: AIGeneratedTask[];
}

export interface AIProposal {
  id: number;
  project_id: number;
  requested_by: number;
  project_description: string;
  generated_plan: AIProjectPlan;
  provider: string;
  model_name: string;
  status: AIProposalStatus;
  approved_plan: AIProposalApproval | null;
  reviewed_by: number | null;
  reviewed_at: string | null;
  created_at: string;
  updated_at: string;
}

export interface AIProposalApprovalResponse {
  proposal: AIProposal;
  created_tasks: Task[];
  created_task_count: number;
}