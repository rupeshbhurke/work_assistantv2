import { PanelLeftOpen, PanelLeftClose, Activity } from 'lucide-react'
import { useUIStore } from '@/store/ui'
import { ConnectionIndicator } from '@/components/shared/ConnectionIndicator'

export function Header() {
  const { sidebarOpen, toggleSidebar } = useUIStore()

  return (
    <header className="flex h-12 items-center justify-between border-b border-border bg-card px-3 shrink-0">
      <div className="flex items-center gap-2">
        <button
          onClick={toggleSidebar}
          className="rounded p-1 text-muted-foreground hover:bg-accent hover:text-foreground transition-colors"
          title={sidebarOpen ? 'Close sidebar' : 'Open sidebar'}
        >
          {sidebarOpen ? (
            <PanelLeftClose className="h-4 w-4" />
          ) : (
            <PanelLeftOpen className="h-4 w-4" />
          )}
        </button>
        <div className="flex items-center gap-1.5">
          <Activity className="h-4 w-4 text-primary" />
          <span className="text-sm font-semibold tracking-tight">WorkAssistant</span>
        </div>
      </div>
      <div className="flex items-center gap-3">
        <ConnectionIndicator />
      </div>
    </header>
  )
}
