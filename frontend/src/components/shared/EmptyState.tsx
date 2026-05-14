import { cn } from '@/lib/utils'
import type { LucideIcon } from 'lucide-react'

interface EmptyStateProps {
  icon?: LucideIcon
  title: string
  description?: string
  className?: string
  children?: React.ReactNode
}

export function EmptyState({ icon: Icon, title, description, className, children }: EmptyStateProps) {
  return (
    <div className={cn('flex flex-col items-center justify-center gap-3 py-12 text-center', className)}>
      {Icon && <Icon className="h-10 w-10 text-muted-foreground opacity-40" />}
      <div>
        <p className="text-sm font-medium text-muted-foreground">{title}</p>
        {description && <p className="mt-1 text-xs text-muted-foreground opacity-60">{description}</p>}
      </div>
      {children}
    </div>
  )
}
