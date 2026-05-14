import { useState } from 'react'
import { StatusBadge } from '@/components/shared/StatusBadge'
import { RootScanActions } from './ScanActions'
import { ScanProgressBar } from './ScanProgressBar'
import { WorkingCopyJobList } from './WorkingCopyJobList'
import { useScanWebSocket } from '@/hooks/useScanWebSocket'
import { useAllScanStatus } from '@/hooks/useScans'
import { truncatePath, formatRelativeTime } from '@/lib/utils'
import type { RootScanJob } from '@/api/types'
import { ChevronDown, ChevronRight, FolderOpen, Clock } from 'lucide-react'
import { cn } from '@/lib/utils'

interface RootScanCardProps {
  job: RootScanJob
  defaultExpanded?: boolean
}

export function RootScanCard({ job, defaultExpanded = false }: RootScanCardProps) {
  const [expanded, setExpanded] = useState(defaultExpanded)
  const { progress } = useScanWebSocket(
    ['running', 'monitoring_child_jobs', 'spawning_child_jobs'].includes(job.status)
      ? job.root_scan_job_id
      : null
  )
  const { data: allStatus } = useAllScanStatus()

  const childJobs = (allStatus?.working_copy_scan_jobs ?? []).filter(
    (j) => j.job_id && job.queued_child_job_count !== undefined
  )

  const statusCounts = progress?.status_counts ?? {}
  const totalJobs = progress?.total_jobs ?? job.queued_child_job_count ?? 0

  return (
    <div className="rounded-md border border-border bg-card overflow-hidden">
      {/* Header */}
      <div
        className="flex items-center gap-2 px-3 py-2.5 cursor-pointer hover:bg-accent/30 transition-colors"
        onClick={() => setExpanded((e) => !e)}
      >
        <span className="text-muted-foreground">
          {expanded ? <ChevronDown className="h-3.5 w-3.5" /> : <ChevronRight className="h-3.5 w-3.5" />}
        </span>
        <FolderOpen className="h-3.5 w-3.5 shrink-0 text-muted-foreground" />
        <span className="flex-1 min-w-0 font-mono text-xs truncate" title={job.root_path}>
          {truncatePath(job.root_path, 48)}
        </span>
        <StatusBadge status={job.status} />
        {job.last_heartbeat_at && (
          <span className="flex items-center gap-0.5 text-[10px] text-muted-foreground opacity-60 shrink-0">
            <Clock className="h-2.5 w-2.5" />
            {formatRelativeTime(job.last_heartbeat_at)}
          </span>
        )}
        <RootScanActions rootScanJobId={job.root_scan_job_id} status={job.status} />
      </div>

      {/* Stats row */}
      <div className="flex flex-wrap gap-x-4 gap-y-0.5 border-t border-border/50 px-3 py-1.5 text-[10px] text-muted-foreground">
        {job.discovered_repo_count != null && (
          <span>discovered: <strong className="text-foreground">{job.discovered_repo_count}</strong></span>
        )}
        {job.queued_child_job_count != null && (
          <span>child jobs: <strong className="text-foreground">{job.queued_child_job_count}</strong></span>
        )}
        {job.completed_child_job_count != null && (
          <span>done: <strong className="text-green-400">{job.completed_child_job_count}</strong></span>
        )}
        {job.failed_child_job_count != null && job.failed_child_job_count > 0 && (
          <span>failed: <strong className="text-red-400">{job.failed_child_job_count}</strong></span>
        )}
        {job.abandoned_child_job_count != null && job.abandoned_child_job_count > 0 && (
          <span>abandoned: <strong className="text-orange-400">{job.abandoned_child_job_count}</strong></span>
        )}
        {job.phase && <span>phase: <strong className="text-foreground">{job.phase}</strong></span>}
      </div>

      {/* Progress bar (live from WS or polling) */}
      {totalJobs > 0 && (
        <div className="border-t border-border/50 px-3 py-2">
          <ScanProgressBar total={totalJobs} counts={statusCounts} />
        </div>
      )}

      {/* Error */}
      {job.error_message && (
        <div className="border-t border-border/50 px-3 py-1.5">
          <p className="text-xs text-red-400">{job.error_message}</p>
        </div>
      )}

      {/* Expanded: child jobs */}
      {expanded && childJobs.length > 0 && (
        <div className={cn('border-t border-border/50 px-3 pb-2')}>
          <WorkingCopyJobList jobs={childJobs} />
        </div>
      )}
    </div>
  )
}
