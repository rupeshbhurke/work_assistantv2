// API base path is proxied to the backend in both Vite dev and the nginx container.
export const API_BASE = ''
export const WS_BASE = ''

export const POLL_INTERVAL_ACTIVE = 3000
export const POLL_INTERVAL_IDLE = 10000

export const WS_RECONNECT_BASE_MS = 1000
export const WS_RECONNECT_MAX_MS = 30000

export const SCAN_STATUS_COLORS: Record<string, string> = {
  created: 'text-gray-400',
  discovery_started: 'text-blue-400',
  discovery_completed: 'text-blue-400',
  spawning_child_jobs: 'text-blue-400',
  monitoring_child_jobs: 'text-blue-400',
  completed: 'text-green-400',
  completed_with_errors: 'text-yellow-400',
  cancelled: 'text-gray-400',
  failed: 'text-red-400',
  abandoned: 'text-orange-400',
  queued: 'text-gray-400',
  claimed: 'text-blue-400',
  running: 'text-blue-400',
  completed_with_warnings: 'text-yellow-400',
  retry_pending: 'text-orange-400',
  resuming: 'text-blue-400',
  skipped: 'text-gray-400',
}

export const EFFECTIVE_STATUS_COLORS: Record<string, string> = {
  actually_running: 'text-green-400',
  queued: 'text-gray-400',
  stale: 'text-orange-400',
  abandoned: 'text-orange-400',
  dead_worker: 'text-red-400',
  no_progress: 'text-yellow-400',
  completed: 'text-green-400',
  failed: 'text-red-400',
  active: 'text-green-400',
  dead: 'text-red-400',
  unknown: 'text-gray-400',
}
