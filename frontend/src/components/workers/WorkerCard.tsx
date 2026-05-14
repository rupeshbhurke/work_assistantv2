import { StatusBadge } from '@/components/shared/StatusBadge'
import type { WorkerHealth } from '@/api/types'
import { Cpu, Clock } from 'lucide-react'
import { cn } from '@/lib/utils'

interface WorkerCardProps {
  worker: WorkerHealth
}

export function WorkerCard({ worker }: WorkerCardProps) {
  const isAlive = worker.physical_alive
  const isStale = !isAlive && worker.effective_status === 'stale'
  const isDead = worker.effective_status === 'dead'

  return (
    <div className={cn(
      'rounded-md border bg-card p-3',
      isDead ? 'border-red-500/30' :
      isStale ? 'border-orange-500/30' :
      isAlive ? 'border-green-500/30' :
      'border-border'
    )}>
      <div className="flex items-start gap-2">
        <Cpu className={cn(
          'h-4 w-4 mt-0.5 shrink-0',
          isDead ? 'text-red-400' :
          isStale ? 'text-orange-400' :
          'text-green-400'
        )} />
        <div className="flex-1 min-w-0">
          <div className="flex items-center gap-2">
            <span className="truncate font-mono text-xs" title={worker.worker_id}>
              {worker.worker_id.length > 32 ? worker.worker_id.slice(0, 32) + '…' : worker.worker_id}
            </span>
            <StatusBadge status={worker.effective_status} variant="worker" className="shrink-0" />
          </div>
          <div className="mt-1 flex flex-wrap gap-x-3 gap-y-0.5 text-[10px] text-muted-foreground">
            <span>host: <strong className="font-mono text-foreground">{worker.host_name}</strong></span>
            {worker.process_id != null && (
              <span>pid: <strong className="font-mono text-foreground">{worker.process_id}</strong></span>
            )}
            <span>db: <strong className="font-mono text-foreground">{worker.status}</strong></span>
            <span>
              process: <strong className={isAlive ? 'text-green-400' : 'text-red-400'}>
                {isAlive ? 'alive' : 'dead'}
              </strong>
            </span>
            {worker.heartbeat_age_seconds != null && (
              <span className="flex items-center gap-0.5">
                <Clock className="h-2.5 w-2.5" />
                heartbeat: <strong className={cn(
                  'ml-0.5 font-mono',
                  worker.heartbeat_age_seconds > 60 ? 'text-red-400' :
                  worker.heartbeat_age_seconds > 30 ? 'text-orange-400' :
                  'text-foreground'
                )}>
                  {Math.round(worker.heartbeat_age_seconds)}s ago
                </strong>
              </span>
            )}
          </div>
        </div>
      </div>
    </div>
  )
}
