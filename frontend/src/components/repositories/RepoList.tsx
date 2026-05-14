import { useRepositories } from '@/hooks/useRepositories'
import { useUIStore } from '@/store/ui'
import { EmptyState } from '@/components/shared/EmptyState'
import { formatRelativeTime } from '@/lib/utils'
import { GitBranch, ExternalLink, Loader2 } from 'lucide-react'
import { cn } from '@/lib/utils'

export function RepoList() {
  const { data: repos, isLoading } = useRepositories()
  const { activeRepoId, setActiveRepo } = useUIStore()

  return (
    <div className="flex flex-col h-full">
      <div className="border-b border-border px-3 py-2 shrink-0">
        <span className="text-xs font-semibold uppercase tracking-wider text-muted-foreground">
          Repositories {repos && `(${repos.length})`}
        </span>
      </div>
      <div className="flex-1 overflow-y-auto">
        {isLoading && (
          <div className="flex items-center justify-center py-8 text-xs text-muted-foreground">
            <Loader2 className="h-4 w-4 animate-spin mr-2" /> Loading…
          </div>
        )}
        {!isLoading && (!repos || repos.length === 0) && (
          <EmptyState
            icon={GitBranch}
            title="No repositories"
            description="Start a scan to discover repositories"
          />
        )}
        {repos?.map((repo) => (
          <div
            key={repo.id}
            onClick={() => setActiveRepo(repo.id)}
            className={cn(
              'flex flex-col gap-1 border-b border-border/50 px-3 py-2.5 cursor-pointer hover:bg-accent/40 transition-colors',
              activeRepoId === repo.id && 'bg-accent'
            )}
          >
            <div className="flex items-center gap-2">
              <GitBranch className="h-3.5 w-3.5 shrink-0 text-muted-foreground" />
              <span className="flex-1 truncate text-sm font-medium">{repo.repo_name}</span>
              {repo.identity_confidence && (
                <span className={cn(
                  'text-[10px] font-mono',
                  repo.identity_confidence === 'high' ? 'text-green-400' :
                  repo.identity_confidence === 'medium' ? 'text-yellow-400' : 'text-orange-400'
                )}>
                  {repo.identity_confidence}
                </span>
              )}
            </div>
            {repo.normalized_remote_url && (
              <div className="flex items-center gap-1 pl-5">
                <ExternalLink className="h-2.5 w-2.5 shrink-0 text-muted-foreground opacity-50" />
                <span className="truncate font-mono text-[10px] text-muted-foreground">
                  {repo.normalized_remote_url}
                </span>
              </div>
            )}
            <div className="flex items-center gap-3 pl-5 text-[10px] text-muted-foreground">
              {repo.provider && <span>{repo.provider}</span>}
              {repo.identity_source && <span>{repo.identity_source}</span>}
              {repo.last_seen_at && <span>last seen {formatRelativeTime(repo.last_seen_at)}</span>}
            </div>
          </div>
        ))}
      </div>
    </div>
  )
}
