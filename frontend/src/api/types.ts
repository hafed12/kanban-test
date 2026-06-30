export interface User {
  id: string;
  email: string;
  is_active: boolean;
}

export interface Board {
  id: string;
  name: string;
  description: string | null;
  project_code: string | null;
  created_at: string;
}

export type MemberRole = "owner" | "member" | "viewer";

export interface BoardMember {
  user_id: string;
  email: string;
  role: MemberRole;
  is_creator: boolean;
  joined_at: string | null;
}

export interface Task {
  id: string;
  task_number: string | null;
  name: string;
  description: string | null;
  story_points: number | null;
  estimated_hours: number | null;
  priority: number; // 1–5, 1 = low, 5 = high
  importance: number; // 1–5, 1 = low, 5 = high
  position: number;
  submission_date: string | null;
  assigned_to_id: string | null;
  review_by_id: string | null;
  owned_by_id: string | null;
  list_id: string;
  created_at: string;
  updated_at: string;
}

export type SortOrder = "creation" | "priority" | "importance" | "combined";

export interface KanbanList {
  id: string;
  name: string;
  position: number;
  sort_order: SortOrder;
  board_id: string;
  created_at: string;
  tasks: Task[];
}

export interface LoginResponse {
  access_token: string;
  token_type: string;
}
