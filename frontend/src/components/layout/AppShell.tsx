import { Header } from './Header'
import { Sidebar } from './Sidebar'
import { useUIStore } from '@/store/ui'
import { ChatPanel } from '@/components/chat/ChatPanel'
import { CompanionPane } from '@/components/companion/CompanionPane'

export function AppShell() {
  return (
    <div className="flex h-screen flex-col overflow-hidden">
      <Header />
      <div className="flex flex-1 overflow-hidden">
        <Sidebar />
        <MainContent />
      </div>
    </div>
  )
}

function MainContent() {
  const { activeConversationId } = useUIStore()

  return (
    <main className="flex flex-1 overflow-hidden">
      {/* Left: Chat panel - always visible */}
      <div className="flex w-[44%] min-w-[320px] flex-col border-r border-border">
        <ChatPanel conversationId={activeConversationId} />
      </div>
      {/* Right: Companion pane - contextual content */}
      <div className="flex flex-1 flex-col overflow-hidden">
        <CompanionPane />
      </div>
    </main>
  )
}
