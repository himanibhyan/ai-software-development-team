export interface CreateProjectRequest {
  idea: string;
  constraints?: Record<string, unknown>;
}

export interface RefineProjectRequest {
  feedback: string;
  target_agents?: string[];
}

export interface CreateProjectResponse {
  project_id: string;
  status: string;
  status_url: string;
}

export interface ProjectSummaryResponse {
  id: string;
  idea: string;
  status: ProjectStatus;
  created_at: string;
  updated_at: string;
  artifact_count: number;
}

export interface PaginatedResponse<T> {
  items: T[];
  total: number;
  page: number;
  page_size: number;
  total_pages: number;
}

export interface ProjectDetailResponse {
  id: string;
  idea: string;
  constraints?: Record<string, unknown>;
  status: ProjectStatus;
  requirements?: Record<string, unknown>;
  architecture?: Record<string, unknown>;
  source_code?: Record<string, unknown>;
  test_suite?: Record<string, unknown>;
  documentation?: Record<string, unknown>;
  review_report?: Record<string, unknown>;
  created_at: string;
  updated_at: string;
  completed_at?: string;
}

export interface ProjectStatusResponse {
  project_id: string;
  status: ProjectStatus;
  idea: string;
  created_at: string;
  updated_at: string;
  completed_at?: string;
}

export interface MetricsResponse {
  total_projects: number;
  running_projects: number;
  completed_projects: number;
  failed_projects: number;
  pending_projects: number;
  total_artifacts: number;
  average_generation_time_seconds: number;
}

export interface AgentExecution {
  agent_type: string;
  status: string;
  started_at: string | null;
  completed_at: string | null;
  duration_ms: number;
  artifact_generated: boolean;
  error_count: number;
  error_message?: string;
  error_type?: string;
}

export interface ProjectExecutionsResponse {
  project_id: string;
  project_status: string;
  executions: AgentExecution[];
}

export interface ExecutionLogEntry {
  timestamp: string;
  agent: string;
  status: string;
  revision: number;
  completed_steps: string[];
  pending_steps: string[];
  error_count: number;
  warning_count: number;
  error?: string;
  input_tokens?: number;
  output_tokens?: number;
  duration_ms?: number;
  started_at?: string;
}

export interface ExecutionLogsResponse {
  project_id: string;
  total: number;
  entries: ExecutionLogEntry[];
}

export type ProjectStatus =
  | 'pending'
  | 'running'
  | 'completed'
  | 'failed'
  | 'refining';

export type AgentType =
  | 'requirements'
  | 'architect'
  | 'developer'
  | 'tester'
  | 'code_review'
  | 'documentation'
  | 'orchestrator';

export const AGENT_LABELS: Record<AgentType, string> = {
  requirements: 'Requirements Analyst',
  architect: 'Software Architect',
  developer: 'Developer',
  tester: 'QA Tester',
  code_review: 'Code Reviewer',
  documentation: 'Technical Writer',
  orchestrator: 'Orchestrator',
};

export const AGENT_ORDER: AgentType[] = [
  'requirements',
  'architect',
  'developer',
  'code_review',
  'tester',
  'documentation',
];

export const STATUS_ORDER: Record<ProjectStatus, number> = {
  pending: 0,
  running: 1,
  refining: 1,
  completed: 2,
  failed: 2,
};

/** Maps AgentType to the corresponding key in ProjectDetailResponse. */
export const AGENT_TO_FIELD: Record<AgentType, keyof ProjectDetailResponse> = {
  requirements: 'requirements',
  architect: 'architecture',
  developer: 'source_code',
  tester: 'test_suite',
  code_review: 'review_report',
  documentation: 'documentation',
  orchestrator: 'id',
};

export const AGENT_WORKFLOW_LABELS: Record<string, string> = {
  requirements: 'Requirements Analyst',
  architect: 'Architect',
  developer: 'Developer',
  code_review: 'Code Reviewer',
  tester: 'Tester',
  documentation: 'Documentation Generator',
};
