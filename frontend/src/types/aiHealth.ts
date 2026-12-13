export interface ProjectHealthMetrics {
  total_tasks: number;
  completed_tasks: number;
  pending_tasks: number;
  overdue_tasks: number;
  high_priority_pending: number;
  unassigned_tasks: number;
  completion_percentage: number;
  days_until_deadline: number | null;
  workload: Record<string, number>;
}

export interface AIHealthAdvice {
  summary: string;
  concerns: string[];
  recommendations: string[];
}

export interface AIHealthResponse {
  project_id: number;
  risk_level: "low" | "medium" | "high";
  risk_indicators: string[];
  metrics: ProjectHealthMetrics;
  advice: AIHealthAdvice;
}