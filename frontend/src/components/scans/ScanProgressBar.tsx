import { cn } from '@/lib/utils'

interface ScanProgressBarProps {
  total: number
  counts: Record<string, number>
  className?: string
}

const STATUS_COLORS: Record<string, string> = {
  completed: 'bg-green-500',
  completed_with_warnings: 'bg-yellow-500',
  skipped: 'bg-gray-500',
  running: 'bg-blue-500',
  claimed: 'bg-blue-400',
  resuming: 'bg-blue-400',
  failed: 'bg-red-500',
  abandoned: 'bg-orange-500',
  queued: 'bg-gray-400',
  cancelled: 'bg-gray-400',
}

export function ScanProgressBar({ total, counts, className }: ScanProgressBarProps) {
  if (total === 0) return null

  const segments = Object.entries(counts).map(([status, count]) => ({
    status,
    count,
    pct: (count / total) * 100,
    color: STATUS_COLORS[status] ?? 'bg-gray-400',
  }))

  return (
    <div className={cn('space-y-1', className)}>
      <div className="flex h-2 w-full overflow-hidden rounded-full bg-muted">
        {segments.map(({ status, pct, color }) => (
          <div
            key={status}
            className={cn('h-full transition-all', color)}
            style={{ width: `${pct}%` }}
          />
        ))}
      </div>
      <div className="flex flex-wrap gap-x-3 gap-y-0.5">
        {segments.map(({ status, count, color }) => (
          <span key={status} className="flex items-center gap-1 text-[10px] text-muted-foreground">
            <span className={cn('h-1.5 w-1.5 rounded-full', color)} />
            {count} {status.replace(/_/g, ' ')}
          </span>
        ))}
      </div>
    </div>
  )
}
