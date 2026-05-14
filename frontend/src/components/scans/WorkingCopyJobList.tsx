import { StatusBadge } from '@/components/shared/StatusBadge'
import { WCScanActions } from './ScanActions'
import { truncatePath, formatRelativeTime } from '@/lib/utils'
import type { WorkingCopyScanJob } from '@/api/types'
import { Clock } from 'lucide-react'

interface WorkingCopyJobListProps {
  jobs: WorkingCopyScanJob[]
}

export function WorkingCopyJobList({ jobs }: WorkingCopyJobListProps) {
  if (jobs.length === 0) return null

  return (
    <div className="mt-2 space-y-px rounded-md overflow-hidden border border-border">
      {jobs.map((job) => (
        <div key={job.job_id} className="flex items-center gap-3 bg-card px-3 py-2 hover:bg-accent/30 transition-colors">
          <div className="flex-1 min-w-0">
            <div className="flex items-center gap-2">
              <span className="font-mono text-xs text-muted-foreground truncate">
                {truncatePath(job.working_copy_id, 24)}
              </span>
              {job.phase && (
                <span className="text-[10px] text-muted-foreground opacity-60 shrink-0">
                  {job.phase}
                </span>
              )}
            </div>
            <div className="mt-0.5 flex items-center gap-2">
              <StatusBadge status={job.status} />
              <span className="text-[10px] text-muted-foreground font-mono">
                {job.scan_mode.replace(/_/g, ' ')}
              </span>
              {job.last_heartbeat_at && (
                <span className="flex items-center gap-0.5 text-[10px] text-muted-foreground opacity-60">
                  <Clock className="h-2.5 w-2.5" />
                  {formatRelativeTime(job.last_heartbeat_at)}
                </span>
              )}
            </div>
            {job.error_message && (
              <p className="mt-0.5 truncate text-[10px] text-red-400">{job.error_message}</p>
            )}
          </div>
          <WCScanActions jobId={job.job_id} status={job.status} />
        </div>
      ))}
    </div>
  )
}
