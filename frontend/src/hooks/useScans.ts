import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query'
import { scansApi } from '@/api/scans'
import { POLL_INTERVAL_ACTIVE, POLL_INTERVAL_IDLE } from '@/lib/constants'

export function useAllScanStatus(isActive = false) {
  return useQuery({
    queryKey: ['scans', 'status'],
    queryFn: scansApi.getAllStatus,
    refetchInterval: isActive ? POLL_INTERVAL_ACTIVE : POLL_INTERVAL_IDLE,
  })
}

export function useRootScanStatus(id: string | null, isActive = false) {
  return useQuery({
    queryKey: ['scans', 'root', id],
    queryFn: () => scansApi.getRootScanStatus(id!),
    enabled: !!id,
    refetchInterval: isActive ? POLL_INTERVAL_ACTIVE : POLL_INTERVAL_IDLE,
  })
}

export function useWorkingCopyScanStatus(id: string | null) {
  return useQuery({
    queryKey: ['scans', 'wc', id],
    queryFn: () => scansApi.getWorkingCopyScanStatus(id!),
    enabled: !!id,
    refetchInterval: POLL_INTERVAL_ACTIVE,
  })
}

export function useScanHealth() {
  return useQuery({
    queryKey: ['scans', 'health'],
    queryFn: () => scansApi.getScanHealth(),
    refetchInterval: POLL_INTERVAL_ACTIVE,
  })
}

export function useWorkerHealth() {
  return useQuery({
    queryKey: ['workers', 'health'],
    queryFn: scansApi.getWorkerHealth,
    refetchInterval: POLL_INTERVAL_ACTIVE,
  })
}

export function useStartRootScan() {
  const qc = useQueryClient()
  return useMutation({
    mutationFn: ({ rootPath, force }: { rootPath: string; force?: boolean }) =>
      scansApi.startRootScan(rootPath, force),
    onSuccess: () => qc.invalidateQueries({ queryKey: ['scans'] }),
  })
}

export function useRecover() {
  const qc = useQueryClient()
  return useMutation({
    mutationFn: scansApi.recover,
    onSuccess: () => qc.invalidateQueries({ queryKey: ['scans'] }),
  })
}

export function useResumeRootScan() {
  const qc = useQueryClient()
  return useMutation({
    mutationFn: (id: string) => scansApi.resumeRootScan(id),
    onSuccess: () => qc.invalidateQueries({ queryKey: ['scans'] }),
  })
}

export function useResumeWorkingCopyScan() {
  const qc = useQueryClient()
  return useMutation({
    mutationFn: (id: string) => scansApi.resumeWorkingCopyScan(id),
    onSuccess: () => qc.invalidateQueries({ queryKey: ['scans'] }),
  })
}

export function useRetryWorkingCopyScan() {
  const qc = useQueryClient()
  return useMutation({
    mutationFn: (id: string) => scansApi.retryWorkingCopyScan(id),
    onSuccess: () => qc.invalidateQueries({ queryKey: ['scans'] }),
  })
}

export function useCancelRootScan() {
  const qc = useQueryClient()
  return useMutation({
    mutationFn: (id: string) => scansApi.cancelRootScan(id),
    onSuccess: () => qc.invalidateQueries({ queryKey: ['scans'] }),
  })
}

export function useCancelWorkingCopyScan() {
  const qc = useQueryClient()
  return useMutation({
    mutationFn: (id: string) => scansApi.cancelWorkingCopyScan(id),
    onSuccess: () => qc.invalidateQueries({ queryKey: ['scans'] }),
  })
}
