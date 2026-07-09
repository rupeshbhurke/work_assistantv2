import { type ClassValue, clsx } from 'clsx'
import { twMerge } from 'tailwind-merge'

export function cn(...inputs: ClassValue[]) {
  return twMerge(clsx(inputs))
}

export function truncatePath(path: string, maxLength = 48): string {
  if (path.length <= maxLength) return path
  const start = Math.floor(maxLength / 2)
  const end = path.length - Math.ceil(maxLength / 2) + 1
  return `${path.slice(0, start)}…${path.slice(end)}`
}

export function shortSha(sha: string | undefined | null): string {
  if (!sha) return ''
  return sha.slice(0, 7)
}

export function formatRelativeTime(date: string | Date | undefined | null): string {
  if (!date) return ''
  const then = new Date(date).getTime()
  const now = Date.now()
  const diffSeconds = Math.floor((now - then) / 1000)

  if (diffSeconds < 60) return `${diffSeconds}s ago`
  if (diffSeconds < 3600) return `${Math.floor(diffSeconds / 60)}m ago`
  if (diffSeconds < 86400) return `${Math.floor(diffSeconds / 3600)}h ago`
  return `${Math.floor(diffSeconds / 86400)}d ago`
}
