import { cn } from '@/lib/utils'
import { useConnectionStore } from '@/store/connection'
import { Wifi, WifiOff, RefreshCw } from 'lucide-react'

export function ConnectionIndicator() {
  const { wsStatus, backendOnline } = useConnectionStore()

  if (!backendOnline) {
    return (
      <span className="flex items-center gap-1 text-xs text-red-400">
        <WifiOff className="h-3 w-3" />
        offline
      </span>
    )
  }

  if (wsStatus === 'connected') {
    return (
      <span className="flex items-center gap-1 text-xs text-green-400">
        <Wifi className="h-3 w-3" />
        live
      </span>
    )
  }

  if (wsStatus === 'connecting') {
    return (
      <span className="flex items-center gap-1 text-xs text-blue-400">
        <RefreshCw className="h-3 w-3 animate-spin" />
        connecting
      </span>
    )
  }

  return (
    <span className={cn('flex items-center gap-1 text-xs text-yellow-400')}>
      <RefreshCw className="h-3 w-3" />
      polling
    </span>
  )
}
