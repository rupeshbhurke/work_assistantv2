import { WS_BASE, WS_RECONNECT_BASE_MS, WS_RECONNECT_MAX_MS } from '@/lib/constants'
import type { ScanProgressWS } from './types'

type ProgressHandler = (data: ScanProgressWS) => void
type StatusHandler = (status: 'connected' | 'connecting' | 'disconnected' | 'polling') => void

export class ScanWebSocket {
  private ws: WebSocket | null = null
  private reconnectTimer: ReturnType<typeof setTimeout> | null = null
  private reconnectDelay = WS_RECONNECT_BASE_MS
  private destroyed = false
  private progressHandlers: Set<ProgressHandler> = new Set()
  private statusHandlers: Set<StatusHandler> = new Set()
  private _status: 'connected' | 'connecting' | 'disconnected' | 'polling' = 'disconnected'

  private rootScanJobId: string
  constructor(rootScanJobId: string) {
    this.rootScanJobId = rootScanJobId
  }

  get status() {
    return this._status
  }

  private setStatus(s: typeof this._status) {
    this._status = s
    this.statusHandlers.forEach((h) => h(s))
  }

  connect() {
    if (this.destroyed) return
    this.setStatus('connecting')
    const url = `${WS_BASE}/scans/${this.rootScanJobId}/progress`
    try {
      this.ws = new WebSocket(url)
    } catch {
      this.fallbackToPolling()
      return
    }

    this.ws.onopen = () => {
      this.reconnectDelay = WS_RECONNECT_BASE_MS
      this.setStatus('connected')
    }

    this.ws.onmessage = (event: MessageEvent) => {
      try {
        const data = JSON.parse(event.data as string) as ScanProgressWS
        this.progressHandlers.forEach((h) => h(data))
      } catch {
        // ignore parse errors
      }
    }

    this.ws.onclose = () => {
      if (this.destroyed) return
      this.scheduleReconnect()
    }

    this.ws.onerror = () => {
      this.ws?.close()
    }
  }

  private scheduleReconnect() {
    this.setStatus('polling')
    this.reconnectTimer = setTimeout(() => {
      if (this.destroyed) return
      this.reconnectDelay = Math.min(this.reconnectDelay * 2, WS_RECONNECT_MAX_MS)
      this.connect()
    }, this.reconnectDelay)
  }

  private fallbackToPolling() {
    this.setStatus('polling')
  }

  onProgress(handler: ProgressHandler) {
    this.progressHandlers.add(handler)
    return () => this.progressHandlers.delete(handler)
  }

  onStatusChange(handler: StatusHandler) {
    this.statusHandlers.add(handler)
    return () => this.statusHandlers.delete(handler)
  }

  destroy() {
    this.destroyed = true
    if (this.reconnectTimer) clearTimeout(this.reconnectTimer)
    this.ws?.close()
    this.progressHandlers.clear()
    this.statusHandlers.clear()
  }
}
