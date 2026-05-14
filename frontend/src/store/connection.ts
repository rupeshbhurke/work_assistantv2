import { create } from 'zustand'

interface ConnectionState {
  wsStatus: 'connected' | 'connecting' | 'disconnected' | 'polling'
  backendOnline: boolean
  setWsStatus: (status: ConnectionState['wsStatus']) => void
  setBackendOnline: (online: boolean) => void
}

export const useConnectionStore = create<ConnectionState>((set) => ({
  wsStatus: 'disconnected',
  backendOnline: true,
  setWsStatus: (wsStatus) => set({ wsStatus }),
  setBackendOnline: (backendOnline) => set({ backendOnline }),
}))
