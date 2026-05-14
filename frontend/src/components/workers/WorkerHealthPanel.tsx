import { useWorkerHealth } from '@/hooks/useScans'
import { WorkerCard } from './WorkerCard'
import { EmptyState } from '@/components/shared/EmptyState'
import { Cpu, Loader2, RefreshCw } from 'lucide-react'

export function WorkerHealthPanel() {
  const { data: workers, isLoading, refetch } = useWorkerHealth()

  const active = (workers ?? []).filter((w) => w.effective_status === 'active').length
  const dead = (workers ?? []).filter((w) => w.effective_status === 'dead').length

  return (
    <div className="flex flex-col h-full">
      <div className="flex items-center justify-between border-b border-border px-3 py-2 shrink-0">
        <span className="text-xs font-semibold uppercase tracking-wider text-muted-foreground">
          Workers
          {workers && workers.length > 0 && (
            <span className="ml-2 font-mono text-foreground">
              {active} active
              {dead > 0 && <span className="ml-1 text-red-400">{dead} dead</span>}
            </span>
          )}
        </span>
        <button
          onClick={() => refetch()}
          className="flex items-center gap-1 text-[10px] text-muted-foreground hover:text-foreground transition-colors"
        >
          <RefreshCw className="h-3 w-3" /> Refresh
        </button>
      </div>
      <div className="flex-1 overflow-y-auto p-3 space-y-2">
        {isLoading && (
          <div className="flex items-center justify-center py-8 text-xs text-muted-foreground">
            <Loader2 className="h-4 w-4 animate-spin mr-2" /> Loading…
          </div>
        )}
        {!isLoading && (!workers || workers.length === 0) && (
          <EmptyState
            icon={Cpu}
            title="No active workers"
            description="The scan worker process reports here when active"
          />
        )}
        {workers?.map((w) => (
          <WorkerCard key={w.worker_id} worker={w} />
        ))}
      </div>
    </div>
  )
}
