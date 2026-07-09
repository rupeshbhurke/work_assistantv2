export interface RootScanJob {
  root_scan_job_id: string
  root_path: string
  status: string
  phase?: string
  started_at?: string
  completed_at?: string
  discovered_repo_count?: number
  new_working_copy_count?: number
  changed_working_copy_count?: number
  unchanged_working_copy_count?: number
  missing_working_copy_count?: number
  queued_child_job_count?: number
  completed_child_job_count?: number
  failed_child_job_count?: number
  abandoned_child_job_count?: number
  error_message?: string
  worker_id?: string
  last_heartbeat_at?: string
}

export interface WorkingCopyScanJob {
  job_id: string
  root_scan_job_id?: string
  working_copy_id: string
  logical_repository_id?: string
  scan_mode: string
  status: string
  phase?: string
  attempt_count: number
  started_at?: string
  completed_at?: string
  last_heartbeat_at?: string
  checkpoint_summary?: string
  error_message?: string
  worker_id?: string
}

export interface ScanStatus {
  root_scan_jobs: RootScanJob[]
  working_copy_scan_jobs: WorkingCopyScanJob[]
}

export interface ScanHealthRecord {
  job_id: string
  db_status: string
  phase?: string
  worker_id?: string
  worker_heartbeat_age_seconds?: number
  job_heartbeat_age_seconds?: number
  physical_process_alive: boolean
  effective_status: string
  recommended_action: string
}

export interface WorkerHealth {
  worker_id: string
  host_name: string
  process_id?: number
  status: string
  heartbeat_age_seconds?: number
  physical_alive: boolean
  effective_status: string
}

export interface LogicalRepository {
  id: string
  repo_name: string
  normalized_remote_url?: string
  provider?: string
  identity_source?: string
  identity_confidence?: string
  last_seen_at?: string
}

export interface LogicalRepositoryDetail extends LogicalRepository {
  remote_url?: string
  first_seen_at?: string
}

export interface WorkingCopy {
  id: string
  folder_path: string
  folder_name: string
  logical_repository_id?: string
  current_branch?: string
  current_head_sha?: string
  is_dirty: boolean
  is_missing: boolean
  status: string
  last_scanned_at?: string
  last_successful_scan_at?: string
}

export interface Conversation {
  conversation_id: string
  title?: string
  status: string
  created_at: string
  updated_at: string
}

export interface ChatMessage {
  id: string
  role: 'user' | 'assistant' | 'tool'
  content?: string
  tool_calls?: unknown
  tool_call_id?: string
  model_name?: string
  created_at: string
}

export interface ConversationState {
  conversation_id: string
  active_root_scan_job_id?: string
  active_working_copy_scan_job_id?: string
  active_root_path?: string
  active_working_copy_id?: string
  active_logical_repository_id?: string
  last_user_intent?: string
  last_tool_called?: string
  last_tool_result_summary?: string
  updated_at: string
}

export interface ScanProgressWS {
  root_scan_job_id: string
  total_jobs: number
  status_counts: Record<string, number>
}
