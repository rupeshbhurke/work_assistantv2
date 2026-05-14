import { useEffect, useRef, useState } from 'react'
import { useQueryClient } from '@tanstack/react-query'
import { ScanWebSocket } from '@/api/websocket'
import { useConnectionStore } from '@/store/connection'
import type { ScanProgressWS } from '@/api/types'

export function useScanWebSocket(rootScanJobId: string | null) {
  const [progress, setProgress] = useState<ScanProgressWS | null>(null)
  const wsRef = useRef<ScanWebSocket | null>(null)
  const setWsStatus = useConnectionStore((s) => s.setWsStatus)
  const qc = useQueryClient()

  useEffect(() => {
    if (!rootScanJobId) return

    const ws = new ScanWebSocket(rootScanJobId)
    wsRef.current = ws

    const unsubProgress = ws.onProgress((data) => {
      setProgress(data)
      qc.setQueryData(['scans', 'root', rootScanJobId], (old: unknown) => {
        if (!old) return old
        return old
      })
    })

    const unsubStatus = ws.onStatusChange((status) => {
      setWsStatus(status)
    })

    ws.connect()

    return () => {
      unsubProgress()
      unsubStatus()
      ws.destroy()
      wsRef.current = null
    }
  }, [rootScanJobId, qc, setWsStatus])

  return { progress }
}
