import { cn } from '@/lib/utils'
import type { ChatMessage } from '@/api/types'
import { formatRelativeTime } from '@/lib/utils'
import { Bot, User, Wrench } from 'lucide-react'

interface MessageBubbleProps {
  message: ChatMessage
}

export function MessageBubble({ message }: MessageBubbleProps) {
  const isUser = message.role === 'user'
  const isAssistant = message.role === 'assistant'
  const isTool = message.role === 'tool'

  if (isTool) {
    return (
      <div className="flex items-start gap-2 px-3 py-1.5">
        <div className="mt-0.5 flex h-5 w-5 shrink-0 items-center justify-center rounded bg-muted">
          <Wrench className="h-3 w-3 text-muted-foreground" />
        </div>
        <details className="flex-1 text-xs">
          <summary className="cursor-pointer text-muted-foreground hover:text-foreground">
            Tool result
          </summary>
          <pre className="mt-1 overflow-x-auto rounded bg-muted p-2 font-mono text-[11px] text-foreground whitespace-pre-wrap">
            {message.content ?? '(empty)'}
          </pre>
        </details>
      </div>
    )
  }

  return (
    <div className={cn('flex items-start gap-2 px-3 py-2', isUser && 'flex-row-reverse')}>
      <div className={cn(
        'flex h-6 w-6 shrink-0 items-center justify-center rounded-full text-xs',
        isUser ? 'bg-primary text-primary-foreground' : 'bg-secondary text-secondary-foreground'
      )}>
        {isUser ? <User className="h-3.5 w-3.5" /> : <Bot className="h-3.5 w-3.5" />}
      </div>
      <div className={cn('flex max-w-[85%] flex-col gap-0.5', isUser && 'items-end')}>
        <div className={cn(
          'rounded-lg px-3 py-2 text-sm leading-relaxed',
          isUser
            ? 'bg-primary text-primary-foreground'
            : 'bg-card border border-border text-foreground'
        )}>
          {isAssistant && !message.content && message.tool_calls ? (
            <span className="flex items-center gap-1 text-xs text-muted-foreground">
              <Wrench className="h-3 w-3" />
              calling tool…
            </span>
          ) : (
            <p className="whitespace-pre-wrap break-words">{message.content ?? ''}</p>
          )}
        </div>
        <span className="text-[10px] text-muted-foreground opacity-60">
          {formatRelativeTime(message.created_at)}
        </span>
      </div>
    </div>
  )
}
