import { cn } from '@/lib/utils'
import { useConversations, useCreateConversation } from '@/hooks/useChat'
import { useUIStore } from '@/store/ui'
import { Plus, MessageSquare } from 'lucide-react'
import { formatRelativeTime } from '@/lib/utils'

export function ConversationList() {
  const { data: conversations, isLoading } = useConversations()
  const { mutate: createConversation } = useCreateConversation()
  const { activeConversationId, setActiveConversation } = useUIStore()

  const handleNew = () => {
    createConversation(undefined, {
      onSuccess: (data) => setActiveConversation(data.conversation_id),
    })
  }

  return (
    <div className="flex flex-col h-full">
      <div className="flex items-center justify-between border-b border-border px-3 py-2">
        <span className="text-xs font-semibold uppercase tracking-wider text-muted-foreground">
          Conversations
        </span>
        <button
          onClick={handleNew}
          className="flex items-center gap-1 rounded px-2 py-1 text-xs text-muted-foreground hover:bg-accent hover:text-foreground transition-colors"
        >
          <Plus className="h-3 w-3" /> New
        </button>
      </div>
      <div className="flex-1 overflow-y-auto">
        {isLoading && (
          <div className="px-3 py-4 text-xs text-muted-foreground">Loading…</div>
        )}
        {!isLoading && (!conversations || conversations.length === 0) && (
          <div className="flex flex-col items-center gap-2 py-8 text-muted-foreground">
            <MessageSquare className="h-8 w-8 opacity-30" />
            <p className="text-xs">No conversations yet</p>
          </div>
        )}
        {conversations?.map((c) => (
          <button
            key={c.conversation_id}
            onClick={() => setActiveConversation(c.conversation_id)}
            className={cn(
              'w-full flex flex-col gap-0.5 px-3 py-2 text-left hover:bg-accent/50 transition-colors border-b border-border/50',
              activeConversationId === c.conversation_id && 'bg-accent'
            )}
          >
            <span className="truncate text-sm">{c.title ?? 'Untitled'}</span>
            <span className="text-[10px] text-muted-foreground">{formatRelativeTime(c.updated_at)}</span>
          </button>
        ))}
      </div>
    </div>
  )
}
