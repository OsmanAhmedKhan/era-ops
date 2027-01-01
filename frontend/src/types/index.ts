export type UserRole = "ADMIN" | "RESPONDER" | "REPORTER";

export type SeverityLevel = "CRITICAL" | "HIGH" | "MEDIUM" | "LOW";
export type PriorityLevel = "CRITICAL" | "HIGH" | "MEDIUM" | "LOW";
export type IncidentStatus =
  | "OPEN"
  | "ACKNOWLEDGED"
  | "IN_PROGRESS"
  | "RESOLVED"
  | "CLOSED";

export interface UserProfile {
  id: string;
  email: string;
  display_name: string;
  role: UserRole;
  is_active: boolean;
  created_at: string;
  updated_at: string;
}

export interface UserSummary {
  id: string;
  display_name: string;
  email?: string;
  role?: UserRole;
}

export interface Category {
  id: string;
  name: string;
  description: string | null;
  is_active: boolean;
}

export interface Incident {
  id: string;
  incident_number: string;
  title: string;
  description: string;
  category: Category | null;
  severity: SeverityLevel;
  priority: PriorityLevel;
  status: IncidentStatus;
  reporter: UserSummary | null;
  assignee: UserSummary | null;
  due_date: string | null;
  resolved_at: string | null;
  closed_at: string | null;
  resolution_summary: string | null;
  version: number;
  created_at: string;
  updated_at: string;
}

export interface Comment {
  id: string;
  incident_id: string;
  author: UserSummary | null;
  content: string;
  created_at: string;
}

export interface AuditEvent {
  id: string;
  actor_id: string;
  action: string;
  entity_type: string;
  entity_id: string;
  previous_state: Record<string, unknown> | null;
  new_state: Record<string, unknown> | null;
  metadata: Record<string, unknown> | null;
  created_at: string;
}

export interface NotificationItem {
  id: string;
  recipient_id: string;
  incident_id: string | null;
  notification_type: string;
  message: string;
  is_read: boolean;
  created_at: string;
}

export interface PaginationMeta {
  page: number;
  per_page: number;
  total: number;
  pages: number;
  unread_count?: number;
}

export interface ApiResponse<T> {
  data: T;
  meta?: PaginationMeta;
}

export interface DashboardSummary {
  role: UserRole;
  total_incidents: number;
  open_incidents: number;
  acknowledged_incidents: number;
  in_progress_incidents: number;
  resolved_incidents: number;
  closed_incidents: number;
  critical_incidents: number;
  high_incidents: number;
  assigned_to_me?: number;
  assigned_in_progress?: number;
  assigned_requiring_attention?: number;
}

export interface DashboardStatistics {
  by_status: Record<string, number>;
  by_severity: Record<string, number>;
  by_category: Record<string, number>;
  by_assignee: Array<{
    assignee_id: string;
    display_name: string;
    count: number;
  }>;
}