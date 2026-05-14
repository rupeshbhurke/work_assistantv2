import { useRepository } from '@/hooks/useRepositories'
import { WorkingCopyList } from './WorkingCopyList'
import { ExternalLink, GitBranch, Loader2 } from 'lucide-react'
import { formatRelativeTime } from '@/lib/utils'

interface RepoDetailProps {
  repoId: string
}

export function RepoDetail({ repoId }: RepoDetailProps) {
  const { data: repo, isLoading } = useRepository(repoId)

  if (isLoading) {
    return (
      <div className="flex items-center justify-center py-12 text-xs text-muted-foreground">
        <Loader2 className="h-4 w-4 animate-spin mr-2" /> Loading…
      </div>
    )
  }

  if (!repo) return null

  return (
    <div className="flex flex-col h-full overflow-hidden">
      {/* Repo header */}
      <div className="border-b border-border px-3 py-3 shrink-0">
        <div className="flex items-center gap-2">
          <GitBranch className="h-4 w-4 text-primary shrink-0" />
          <span className="flex-1 font-medium text-sm truncate">{repo.repo_name}</span>
          <span className={
            repo.identity_confidence === 'high' ? 'text-[10px] font-mono text-green-400' :
            repo.identity_confidence === 'medium' ? 'text-[10px] font-mono text-yellow-400' :
            'text-[10px] font-mono text-orange-400'
          }>
            {repo.identity_confidence}
          </span>
        </div>
        {repo.normalized_remote_url && (
          <div className="mt-1 flex items-center gap-1">
            <ExternalLink className="h-3 w-3 text-muted-foreground opacity-50" />
            <span className="font-mono text-[11px] text-muted-foreground truncate">
              {repo.normalized_remote_url}
            </span>
          </div>
        )}
        <div className="mt-1.5 flex flex-wrap gap-x-4 gap-y-0.5 text-[10px] text-muted-foreground">
          {repo.provider && <span>provider: <strong className="text-foreground">{repo.provider}</strong></span>}
          {repo.identity_source && <span>identity: <strong className="text-foreground">{repo.identity_source}</strong></span>}
          {repo.first_seen_at && <span>first seen: {formatRelativeTime(repo.first_seen_at)}</span>}
          {repo.last_seen_at && <span>last seen: {formatRelativeTime(repo.last_seen_at)}</span>}
        </div>
      </div>

      {/* Working copies */}
      <div className="flex-1 overflow-hidden">
        <WorkingCopyList repoId={repoId} />
      </div>
    </div>
  )
}
