import { useState } from 'react'
import { useAllScanStatus, useStartRootScan, useRecover } from '@/hooks/useScans'
import { RootScanCard } from './RootScanCard'
import { EmptyState } from '@/components/shared/EmptyState'
import { ScanSearch, Plus, RefreshCw, Loader2 } from 'lucide-react'

export function ScanDashboard() {
  const { data: status, isLoading, refetch } = useAllScanStatus()
  const { mutate: startScan, isPending: starting } = useStartRootScan()
  const { mutate: recover, isPending: recovering } = useRecover()
  const [newRootPath, setNewRootPath] = useState('')
  const [showInput, setShowInput] = useState(false)

  const rootJobs = status?.root_scan_jobs ?? []
  const activeJobs = rootJobs.filter((j) =>
    ['running', 'discovery_started', 'monitoring_child_jobs', 'spawning_child_jobs'].includes(j.status)
  )

  const handleStart = () => {
    const path = newRootPath.trim()
    if (!path) return
    startScan(
      { rootPath: path },
      {
        onSuccess: () => {
          setNewRootPath('')
          setShowInput(false)
        },
      }
    )
  }

  return (
    <div className="flex flex-col h-full">
      {/* Toolbar */}
      <div className="flex items-center gap-2 border-b border-border px-3 py-2 shrink-0">
        <span className="flex-1 text-xs font-semibold uppercase tracking-wider text-muted-foreground">
          Scans
          {activeJobs.length > 0 && (
            <span className="ml-2 rounded-full bg-primary px-1.5 py-0.5 text-[10px] font-bold text-primary-foreground">
              {activeJobs.length} active
            </span>
          )}
        </span>
        <button
          onClick={() => recover()}
          disabled={recovering}
          title="Recover interrupted scans"
          className="flex items-center gap-1 rounded px-2 py-1 text-xs text-muted-foreground hover:bg-accent hover:text-foreground transition-colors disabled:opacity-50"
        >
          {recovering ? <Loader2 className="h-3 w-3 animate-spin" /> : <RefreshCw className="h-3 w-3" />}
          Recover
        </button>
        <button
          onClick={() => setShowInput((s) => !s)}
          className="flex items-center gap-1 rounded px-2 py-1 text-xs text-muted-foreground hover:bg-accent hover:text-foreground transition-colors"
        >
          <Plus className="h-3 w-3" /> Scan
        </button>
      </div>

      {/* New scan input */}
      {showInput && (
        <div className="flex items-center gap-2 border-b border-border bg-card/50 px-3 py-2 shrink-0">
          <input
            type="text"
            value={newRootPath}
            onChange={(e) => setNewRootPath(e.target.value)}
            onKeyDown={(e) => e.key === 'Enter' && handleStart()}
            placeholder="/path/to/repos"
            className="flex-1 rounded border border-border bg-background px-2 py-1 font-mono text-xs text-foreground placeholder:text-muted-foreground focus:border-ring focus:outline-none focus:ring-1 focus:ring-ring"
            autoFocus
          />
          <button
            onClick={handleStart}
            disabled={!newRootPath.trim() || starting}
            className="flex items-center gap-1 rounded bg-primary px-2 py-1 text-xs font-medium text-primary-foreground hover:bg-primary/90 disabled:opacity-50 transition-colors"
          >
            {starting ? <Loader2 className="h-3 w-3 animate-spin" /> : <ScanSearch className="h-3 w-3" />}
            Start
          </button>
        </div>
      )}

      {/* Scan list */}
      <div className="flex-1 overflow-y-auto p-3 space-y-2">
        {isLoading && (
          <div className="flex items-center justify-center py-8 text-xs text-muted-foreground">
            <Loader2 className="h-4 w-4 animate-spin mr-2" /> Loading…
          </div>
        )}
        {!isLoading && rootJobs.length === 0 && (
          <EmptyState
            icon={ScanSearch}
            title="No scans yet"
            description="Start a scan to discover Git repositories in a folder"
          >
            <button
              onClick={() => setShowInput(true)}
              className="flex items-center gap-1.5 rounded bg-primary px-3 py-1.5 text-xs font-medium text-primary-foreground hover:bg-primary/90 transition-colors"
            >
              <Plus className="h-3.5 w-3.5" /> Start first scan
            </button>
          </EmptyState>
        )}
        {rootJobs.map((job) => (
          <RootScanCard
            key={job.root_scan_job_id}
            job={job}
            defaultExpanded={['running', 'monitoring_child_jobs'].includes(job.status)}
          />
        ))}
      </div>

      {/* Refresh button */}
      {rootJobs.length > 0 && (
        <div className="border-t border-border px-3 py-1.5 shrink-0">
          <button
            onClick={() => refetch()}
            className="flex items-center gap-1 text-[10px] text-muted-foreground hover:text-foreground transition-colors"
          >
            <RefreshCw className="h-2.5 w-2.5" /> Refresh
          </button>
        </div>
      )}
    </div>
  )
}
