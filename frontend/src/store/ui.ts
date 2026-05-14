import { create } from 'zustand'

export type ActivePanel = 'scans' | 'repositories' | 'workers' | 'conversations' | 'settings'
export type CompanionView = 'scan-detail' | 'repo-detail' | 'workers' | 'overview' | null

interface UIState {
  sidebarOpen: boolean
  activePanel: ActivePanel
  companionView: CompanionView
  activeRootScanId: string | null
  activeRepoId: string | null
  activeConversationId: string | null
  setSidebarOpen: (open: boolean) => void
  toggleSidebar: () => void
  setActivePanel: (panel: ActivePanel) => void
  setCompanionView: (view: CompanionView) => void
  setActiveRootScan: (id: string | null) => void
  setActiveRepo: (id: string | null) => void
  setActiveConversation: (id: string | null) => void
}

export const useUIStore = create<UIState>((set) => ({
  sidebarOpen: true,
  activePanel: 'scans',
  companionView: 'overview',
  activeRootScanId: null,
  activeRepoId: null,
  activeConversationId: null,

  setSidebarOpen: (open) => set({ sidebarOpen: open }),
  toggleSidebar: () => set((s) => ({ sidebarOpen: !s.sidebarOpen })),
  setActivePanel: (panel) => set({ activePanel: panel }),
  setCompanionView: (view) => set({ companionView: view }),
  setActiveRootScan: (id) => set({ activeRootScanId: id, companionView: id ? 'scan-detail' : 'overview' }),
  setActiveRepo: (id) => set({ activeRepoId: id, companionView: id ? 'repo-detail' : 'overview' }),
  setActiveConversation: (id) => set({ activeConversationId: id }),
}))
