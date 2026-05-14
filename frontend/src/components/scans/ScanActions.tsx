import { useResumeRootScan, useCancelRootScan, useResumeWorkingCopyScan, useRetryWorkingCopyScan, useCancelWorkingCopyScan } from '@/hooks/useScans'
import { Play, RotateCcw, X, Loader2 } from 'lucide-react'
import { cn } from '@/lib/utils'

interface RootScanActionsProps {
  rootScanJobId: string
  status: string
}

export function RootScanActions({ rootScanJobId, status }: RootScanActionsProps) {
  const { mutate: resume, isPending: resuming } = useResumeRootScan()
  const { mutate: cancel, isPending: cancelling } = useCancelRootScan()

  const canResume = ['abandoned', 'failed', 'completed_with_errors'].includes(status)
  const canCancel = ['running', 'monitoring_child_jobs', 'spawning_child_jobs', 'discovery_started'].includes(status)

  return (
    <div className="flex items-center gap-1">
      {canResume && (
        <ActionBtn
          onClick={() => resume(rootScanJobId)}
          isPending={resuming}
          icon={Play}
          label="Resume"
          className="text-green-400 hover:bg-green-400/10"
        />
      )}
      {canCancel && (
        <ActionBtn
          onClick={() => cancel(rootScanJobId)}
          isPending={cancelling}
          icon={X}
          label="Cancel"
          className="text-red-400 hover:bg-red-400/10"
        />
      )}
    </div>
  )
}

interface WCScanActionsProps {
  jobId: string
  status: string
}

export function WCScanActions({ jobId, status }: WCScanActionsProps) {
  const { mutate: resume, isPending: resuming } = useResumeWorkingCopyScan()
  const { mutate: retry, isPending: retrying } = useRetryWorkingCopyScan()
  const { mutate: cancel, isPending: cancelling } = useCancelWorkingCopyScan()

  const canResume = ['abandoned', 'retry_pending'].includes(status)
  const canRetry = status === 'failed'
  const canCancel = ['running', 'claimed', 'resuming', 'queued'].includes(status)

  return (
    <div className="flex items-center gap-1">
      {canResume && (
        <ActionBtn
          onClick={() => resume(jobId)}
          isPending={resuming}
          icon={Play}
          label="Resume"
          className="text-green-400 hover:bg-green-400/10"
        />
      )}
      {canRetry && (
        <ActionBtn
          onClick={() => retry(jobId)}
          isPending={retrying}
          icon={RotateCcw}
          label="Retry"
          className="text-yellow-400 hover:bg-yellow-400/10"
        />
      )}
      {canCancel && (
        <ActionBtn
          onClick={() => cancel(jobId)}
          isPending={cancelling}
          icon={X}
          label="Cancel"
          className="text-red-400 hover:bg-red-400/10"
        />
      )}
    </div>
  )
}

interface ActionBtnProps {
  onClick: () => void
  isPending: boolean
  icon: React.ElementType
  label: string
  className?: string
}

function ActionBtn({ onClick, isPending, icon: Icon, label, className }: ActionBtnProps) {
  return (
    <button
      onClick={onClick}
      disabled={isPending}
      title={label}
      className={cn(
        'flex items-center gap-1 rounded px-1.5 py-0.5 text-[10px] transition-colors disabled:opacity-50',
        className
      )}
    >
      {isPending ? (
        <Loader2 className="h-3 w-3 animate-spin" />
      ) : (
        <Icon className="h-3 w-3" />
      )}
      {label}
    </button>
  )
}
