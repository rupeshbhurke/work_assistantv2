import { useWorkingCopies } from '@/hooks/useRepositories'
import { StatusBadge } from '@/components/shared/StatusBadge'
import { EmptyState } from '@/components/shared/EmptyState'
import { truncatePath, shortSha, formatRelativeTime } from '@/lib/utils'
import { FolderOpen, GitCommit, Loader2, AlertTriangle } from 'lucide-react'
import { cn } from '@/lib/utils'

interface WorkingCopyListProps {
  rootPath?: string
  repoId?: string
}

export function WorkingCopyList({ rootPath, repoId }: WorkingCopyListProps) {
  const { data: wcs, isLoading } = useWorkingCopies(rootPath)

  const filtered = repoId
    ? (wcs ?? []).filter((w) => w.logical_repository_id === repoId)
    : wcs ?? []

  return (
    <div className="flex flex-col h-full">
      <div className="border-b border-border px-3 py-2 shrink-0">
        <span className="text-xs font-semibold uppercase tracking-wider text-muted-foreground">
          Working Copies {filtered.length > 0 && `(${filtered.length})`}
        </span>
      </div>
      <div className="flex-1 overflow-y-auto">
        {isLoading && (
          <div className="flex items-center justify-center py-8 text-xs text-muted-foreground">
            <Loader2 className="h-4 w-4 animate-spin mr-2" /> Loading…
          </div>
        )}
        {!isLoading && filtered.length === 0 && (
          <EmptyState
            icon={FolderOpen}
            title="No working copies"
            description="Scan a root folder to discover Git repositories"
          />
        )}
        {filtered.map((wc) => (
          <div
            key={wc.id}
            className={cn(
              'flex flex-col gap-1 border-b border-border/50 px-3 py-2.5',
              wc.is_missing && 'opacity-50'
            )}
          >
            <div className="flex items-center gap-2">
              {wc.is_missing ? (
                <AlertTriangle className="h-3.5 w-3.5 shrink-0 text-orange-400" />
              ) : (
                <FolderOpen className="h-3.5 w-3.5 shrink-0 text-muted-foreground" />
              )}
              <span className="flex-1 truncate font-mono text-xs" title={wc.folder_path}>
                {truncatePath(wc.folder_path, 40)}
              </span>
              <StatusBadge status={wc.status} />
            </div>
            <div className="flex flex-wrap items-center gap-x-3 gap-y-0.5 pl-5 text-[10px] text-muted-foreground">
              {wc.current_branch && (
                <span className="flex items-center gap-0.5 font-mono">
                  @ {wc.current_branch}
                </span>
              )}
              {wc.current_head_sha && (
                <span className="flex items-center gap-0.5 font-mono">
                  <GitCommit className="h-2.5 w-2.5" />
                  {shortSha(wc.current_head_sha)}
                </span>
              )}
              {wc.is_dirty && <span className="text-yellow-400">dirty</span>}
              {wc.last_scanned_at && (
                <span>scanned {formatRelativeTime(wc.last_scanned_at)}</span>
              )}
            </div>
          </div>
        ))}
      </div>
    </div>
  )
}
