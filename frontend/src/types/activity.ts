export interface Activity {
  id: number;

  workspace_id: number;
  workspace_name: string;

  project_id: number | null;
  project_name: string | null;

  actor_id: number | null;
  actor_name: string;

  action: string;

  entity_type: string;
  entity_id: number;
  entity_name: string;

  description: string;

  created_at: string;
}

export interface RecentActivityResponse {
  activities: Activity[];
}