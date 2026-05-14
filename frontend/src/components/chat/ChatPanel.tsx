import { useState } from 'react'
import { useCreateConversation, useSendMessage } from '@/hooks/useChat'
import { useUIStore } from '@/store/ui'
import { MessageList } from './MessageList'
import { ChatInput } from './ChatInput'
import { ContextBar } from './ContextBar'
import { ConversationList } from './ConversationList'
import { MessageSquare, Plus } from 'lucide-react'

interface ChatPanelProps {
  conversationId: string | null
}

export function ChatPanel({ conversationId }: ChatPanelProps) {
  const { setActiveConversation, activePanel } = useUIStore()
  const { mutate: createConversation } = useCreateConversation()
  const { mutate: sendMessage, isPending } = useSendMessage()
  const [localPending, setLocalPending] = useState(false)

  const handleSend = (content: string) => {
    if (!conversationId) {
      createConversation(undefined, {
        onSuccess: (data) => {
          setActiveConversation(data.conversation_id)
          setLocalPending(true)
          sendMessage(
            { conversationId: data.conversation_id, content },
            { onSettled: () => setLocalPending(false) }
          )
        },
      })
      return
    }
    setLocalPending(true)
    sendMessage(
      { conversationId, content },
      { onSettled: () => setLocalPending(false) }
    )
  }

  if (activePanel === 'conversations' && !conversationId) {
    return (
      <div className="flex flex-col h-full">
        <ConversationList />
      </div>
    )
  }

  if (!conversationId) {
    return (
      <div className="flex flex-col h-full">
        <div className="flex items-center justify-between border-b border-border px-3 py-2">
          <span className="text-xs font-semibold uppercase tracking-wider text-muted-foreground">
            Chat
          </span>
          <button
            onClick={() =>
              createConversation(undefined, {
                onSuccess: (data) => setActiveConversation(data.conversation_id),
              })
            }
            className="flex items-center gap-1 rounded px-2 py-1 text-xs text-muted-foreground hover:bg-accent hover:text-foreground transition-colors"
          >
            <Plus className="h-3 w-3" /> New
          </button>
        </div>
        <div className="flex flex-1 flex-col items-center justify-center gap-3 text-center p-6">
          <div className="flex h-12 w-12 items-center justify-center rounded-full bg-secondary">
            <MessageSquare className="h-6 w-6 text-muted-foreground" />
          </div>
          <div>
            <p className="text-sm font-medium">No conversation selected</p>
            <p className="mt-1 text-xs text-muted-foreground">Start typing to create a new one</p>
          </div>
        </div>
        <ChatInput onSend={handleSend} isPending={isPending || localPending} />
      </div>
    )
  }

  return (
    <div className="flex flex-col h-full">
      <div className="flex items-center justify-between border-b border-border px-3 py-2 shrink-0">
        <span className="text-xs font-semibold uppercase tracking-wider text-muted-foreground">Chat</span>
        <button
          onClick={() =>
            createConversation(undefined, {
              onSuccess: (data) => setActiveConversation(data.conversation_id),
            })
          }
          className="flex items-center gap-1 rounded px-2 py-1 text-xs text-muted-foreground hover:bg-accent hover:text-foreground transition-colors"
        >
          <Plus className="h-3 w-3" /> New
        </button>
      </div>
      <ContextBar conversationId={conversationId} />
      <MessageList conversationId={conversationId} isPending={isPending || localPending} />
      <ChatInput onSend={handleSend} isPending={isPending || localPending} />
    </div>
  )
}
