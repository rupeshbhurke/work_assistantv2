import { cn } from '@/lib/utils'
import { SCAN_STATUS_COLORS, EFFECTIVE_STATUS_COLORS } from '@/lib/constants'

interface StatusBadgeProps {
  status: string
  variant?: 'scan' | 'effective' | 'worker'
  className?: string
}

export function StatusBadge({ status, variant = 'scan', className }: StatusBadgeProps) {
  const colorMap = variant === 'effective' || variant === 'worker'
    ? EFFECTIVE_STATUS_COLORS
    : SCAN_STATUS_COLORS
  const color = colorMap[status] ?? 'text-gray-400'

  return (
    <span className={cn(
      'inline-flex items-center gap-1 text-xs font-mono font-medium',
      color,
      className
    )}>
      <span className={cn(
        'h-1.5 w-1.5 rounded-full bg-current',
        (status === 'running' || status === 'actually_running' || status === 'active') && 'animate-pulse'
      )} />
      {status.replace(/_/g, ' ')}
    </span>
  )
}
