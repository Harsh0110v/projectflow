export interface KanbanColumn {
  id: number;
  project_id: number;
  name: string;
  position: number;
  is_default: boolean;
  is_completed: boolean;
  created_at: string;
  updated_at: string;
}


export interface KanbanColumnCreate {
  name: string;
}


export interface KanbanColumnUpdate {
  name: string;
}


export interface KanbanColumnReorder {
  column_ids: number[];
}