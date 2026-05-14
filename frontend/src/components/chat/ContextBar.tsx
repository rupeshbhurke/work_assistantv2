import { useConversationState } from '@/hooks/useChat'
import { useUIStore } from '@/store/ui'
import { shortSha, truncatePath } from '@/lib/utils'
import { FolderOpen, GitCommit, ScanSearch, Layers, Wrench } from 'lucide-react'

interface ContextBarProps {
  conversationId: string
}

export function ContextBar({ conversationId }: ContextBarProps) {
  const { data: state } = useConversationState(conversationId)
  const { setActiveRootScan } = useUIStore()

  if (!state) return null

  const hasContext =
    state.active_root_path ||
    state.active_root_scan_job_id ||
    state.active_logical_repository_id ||
    state.last_tool_called

  if (!hasContext) return null

  return (
    <div className="border-b border-border bg-card/60 px-3 py-1.5 text-xs">
      <div className="flex flex-wrap items-center gap-x-4 gap-y-1">
        {state.active_root_path && (
          <span className="flex items-center gap-1 text-muted-foreground">
            <FolderOpen className="h-3 w-3 shrink-0" />
            <span className="font-mono">{truncatePath(state.active_root_path)}</span>
          </span>
        )}
        {state.active_root_scan_job_id && (
          <button
            onClick={() => setActiveRootScan(state.active_root_scan_job_id!)}
            className="flex items-center gap-1 text-primary hover:underline"
          >
            <ScanSearch className="h-3 w-3 shrink-0" />
            <span className="font-mono">{shortSha(state.active_root_scan_job_id)}</span>
          </button>
        )}
        {state.active_logical_repository_id && (
          <span className="flex items-center gap-1 text-muted-foreground">
            <Layers className="h-3 w-3 shrink-0" />
            <span className="font-mono">{shortSha(state.active_logical_repository_id)}</span>
          </span>
        )}
        {state.active_working_copy_id && (
          <span className="flex items-center gap-1 text-muted-foreground">
            <GitCommit className="h-3 w-3 shrink-0" />
            <span className="font-mono">{shortSha(state.active_working_copy_id)}</span>
          </span>
        )}
        {state.last_tool_called && (
          <span className="flex items-center gap-1 text-muted-foreground">
            <Wrench className="h-3 w-3 shrink-0" />
            <span className="font-mono opacity-70">{state.last_tool_called}</span>
          </span>
        )}
      </div>
      {state.last_tool_result_summary && (
        <p className="mt-0.5 truncate text-[10px] text-muted-foreground opacity-60">
          {state.last_tool_result_summary}
        </p>
      )}
    </div>
  )
}
