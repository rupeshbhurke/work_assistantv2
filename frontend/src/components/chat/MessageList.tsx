import { useEffect, useRef } from 'react'
import { useMessages } from '@/hooks/useChat'
import { MessageBubble } from './MessageBubble'
import { Bot } from 'lucide-react'

interface MessageListProps {
  conversationId: string
  isPending?: boolean
}

export function MessageList({ conversationId, isPending }: MessageListProps) {
  const { data: messages, isLoading } = useMessages(conversationId)
  const bottomRef = useRef<HTMLDivElement>(null)

  useEffect(() => {
    bottomRef.current?.scrollIntoView({ behavior: 'smooth' })
  }, [messages?.length, isPending])

  if (isLoading) {
    return <div className="flex-1 flex items-center justify-center text-xs text-muted-foreground">Loading…</div>
  }

  return (
    <div className="flex-1 overflow-y-auto py-2">
      {(!messages || messages.length === 0) && (
        <div className="flex flex-col items-center justify-center gap-3 py-16 text-center">
          <div className="flex h-12 w-12 items-center justify-center rounded-full bg-secondary">
            <Bot className="h-6 w-6 text-muted-foreground" />
          </div>
          <div>
            <p className="text-sm font-medium">WorkAssistant</p>
            <p className="mt-1 text-xs text-muted-foreground max-w-xs">
              Ask me about your repositories, scan status, or start a new scan.
            </p>
          </div>
        </div>
      )}
      {messages?.map((msg) => (
        <MessageBubble key={msg.id} message={msg} />
      ))}
      {isPending && (
        <div className="flex items-start gap-2 px-3 py-2">
          <div className="flex h-6 w-6 shrink-0 items-center justify-center rounded-full bg-secondary">
            <Bot className="h-3.5 w-3.5 text-muted-foreground" />
          </div>
          <div className="flex items-center gap-1 rounded-lg border border-border bg-card px-3 py-2">
            <span className="h-1.5 w-1.5 animate-bounce rounded-full bg-muted-foreground [animation-delay:0ms]" />
            <span className="h-1.5 w-1.5 animate-bounce rounded-full bg-muted-foreground [animation-delay:150ms]" />
            <span className="h-1.5 w-1.5 animate-bounce rounded-full bg-muted-foreground [animation-delay:300ms]" />
          </div>
        </div>
      )}
      <div ref={bottomRef} />
    </div>
  )
}
