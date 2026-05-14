import { cn } from '@/lib/utils'
import { useUIStore, type ActivePanel } from '@/store/ui'
import {
  ScanSearch,
  GitBranch,
  Cpu,
  MessageSquare,
  Settings,
  ChevronRight,
} from 'lucide-react'
import { useConversations } from '@/hooks/useChat'
import { useAllScanStatus } from '@/hooks/useScans'

const navItems: { id: ActivePanel; label: string; icon: React.ElementType }[] = [
  { id: 'scans', label: 'Scans', icon: ScanSearch },
  { id: 'repositories', label: 'Repositories', icon: GitBranch },
  { id: 'workers', label: 'Workers', icon: Cpu },
  { id: 'conversations', label: 'Conversations', icon: MessageSquare },
  { id: 'settings', label: 'Settings', icon: Settings },
]

export function Sidebar() {
  const { sidebarOpen, activePanel, setActivePanel, activeConversationId, setActiveConversation } = useUIStore()
  const { data: conversations } = useConversations()
  const { data: scanStatus } = useAllScanStatus()

  const activeScans = (scanStatus?.root_scan_jobs ?? []).filter(
    (j) => ['running', 'discovery_started', 'monitoring_child_jobs', 'spawning_child_jobs'].includes(j.status)
  ).length

  if (!sidebarOpen) return null

  return (
    <aside className="flex w-56 shrink-0 flex-col border-r border-border bg-card">
      {/* Navigation */}
      <nav className="flex flex-col gap-0.5 p-2 pt-3">
        {navItems.map(({ id, label, icon: Icon }) => (
          <button
            key={id}
            onClick={() => setActivePanel(id)}
            className={cn(
              'flex w-full items-center gap-2.5 rounded px-2.5 py-1.5 text-sm transition-colors',
              activePanel === id
                ? 'bg-accent text-foreground'
                : 'text-muted-foreground hover:bg-accent/50 hover:text-foreground'
            )}
          >
            <Icon className="h-4 w-4 shrink-0" />
            <span className="flex-1 text-left">{label}</span>
            {id === 'scans' && activeScans > 0 && (
              <span className="flex h-4 min-w-4 items-center justify-center rounded-full bg-primary px-1 text-[10px] font-bold text-primary-foreground">
                {activeScans}
              </span>
            )}
            {activePanel === id && <ChevronRight className="h-3 w-3 opacity-50" />}
          </button>
        ))}
      </nav>

      {/* Recent Conversations quick-list */}
      {activePanel === 'conversations' && conversations && conversations.length > 0 && (
        <div className="mt-1 border-t border-border px-2 py-2">
          <p className="mb-1 px-2 text-[10px] font-semibold uppercase tracking-widest text-muted-foreground">
            Recent
          </p>
          <div className="flex flex-col gap-0.5">
            {conversations.slice(0, 8).map((c) => (
              <button
                key={c.conversation_id}
                onClick={() => setActiveConversation(c.conversation_id)}
                className={cn(
                  'truncate rounded px-2.5 py-1 text-left text-xs transition-colors',
                  activeConversationId === c.conversation_id
                    ? 'bg-accent text-foreground'
                    : 'text-muted-foreground hover:bg-accent/50 hover:text-foreground'
                )}
              >
                {c.title ?? 'Untitled'}
              </button>
            ))}
          </div>
        </div>
      )}
    </aside>
  )
}
