import { useUIStore } from '@/store/ui'
import { ScanDashboard } from '@/components/scans/ScanDashboard'
import { RepoList } from '@/components/repositories/RepoList'
import { RepoDetail } from '@/components/repositories/RepoDetail'
import { WorkerHealthPanel } from '@/components/workers/WorkerHealthPanel'
import { ConversationList } from '@/components/chat/ConversationList'
import { WorkingCopyList } from '@/components/repositories/WorkingCopyList'

export function CompanionPane() {
  const { activePanel, companionView, activeRepoId } = useUIStore()

  // Context-driven: if companion view is set, show that
  if (companionView === 'repo-detail' && activeRepoId) {
    return <RepoDetail repoId={activeRepoId} />
  }

  // Panel-driven: show what matches the active sidebar panel
  switch (activePanel) {
    case 'scans':
      return <ScanDashboard />
    case 'repositories':
      return (
        <div className="flex flex-col h-full overflow-hidden">
          <div className="flex flex-1 overflow-hidden">
            <div className="w-1/2 border-r border-border overflow-hidden">
              <RepoList />
            </div>
            <div className="flex-1 overflow-hidden">
              {activeRepoId ? (
                <RepoDetail repoId={activeRepoId} />
              ) : (
                <WorkingCopyList />
              )}
            </div>
          </div>
        </div>
      )
    case 'workers':
      return <WorkerHealthPanel />
    case 'conversations':
      return <ConversationList />
    case 'settings':
      return <SettingsPanel />
    default:
      return <ScanDashboard />
  }
}

function SettingsPanel() {
  return (
    <div className="flex flex-col h-full">
      <div className="border-b border-border px-3 py-2">
        <span className="text-xs font-semibold uppercase tracking-wider text-muted-foreground">Settings</span>
      </div>
      <div className="flex-1 overflow-y-auto p-4 space-y-4">
        <div className="rounded-md border border-border bg-card p-4">
          <h3 className="mb-2 text-sm font-medium">Backend API</h3>
          <p className="text-xs text-muted-foreground">
            Connected to <span className="font-mono text-foreground">{window.location.host}/api</span>
          </p>
          <p className="mt-1 text-xs text-muted-foreground">
            WebSocket: <span className="font-mono text-foreground">{window.location.host}/ws</span>
          </p>
        </div>
        <div className="rounded-md border border-border bg-card p-4">
          <h3 className="mb-2 text-sm font-medium">API Documentation</h3>
          <a
            href="/api/docs"
            target="_blank"
            rel="noopener noreferrer"
            className="text-xs text-primary hover:underline"
          >
            Open Swagger UI →
          </a>
        </div>
      </div>
    </div>
  )
}
