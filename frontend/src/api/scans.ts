import { api } from './client'
import type { RootScanJob, WorkingCopyScanJob, ScanStatus, ScanHealthRecord, WorkerHealth } from './types'

export const scansApi = {
  startRootScan: (rootPath: string, force = false) =>
    api.post<RootScanJob>('/scans/root', { root_path: rootPath, force }),

  getAllStatus: () =>
    api.get<ScanStatus>('/scans/status'),

  getRootScanStatus: (id: string) =>
    api.get<RootScanJob>(`/scans/root/${id}/status`),

  getWorkingCopyScanStatus: (id: string) =>
    api.get<WorkingCopyScanJob>(`/scans/working-copy/${id}/status`),

  getScanHealth: (jobId?: string) =>
    api.get<ScanHealthRecord[]>(`/scans/health${jobId ? `?job_id=${jobId}` : ''}`),

  getWorkerHealth: () =>
    api.get<WorkerHealth[]>('/scans/workers/health'),

  recover: () =>
    api.post<{ recovered: number }>('/scans/recover'),

  resumeRootScan: (id: string) =>
    api.post<{ resumed_jobs: number }>(`/scans/root/${id}/resume`),

  resumeWorkingCopyScan: (id: string) =>
    api.post<WorkingCopyScanJob>(`/scans/working-copy/${id}/resume`),

  retryWorkingCopyScan: (id: string) =>
    api.post<WorkingCopyScanJob>(`/scans/working-copy/${id}/retry`),

  cancelRootScan: (id: string) =>
    api.post<{ cancelled: boolean }>(`/scans/root/${id}/cancel`),

  cancelWorkingCopyScan: (id: string) =>
    api.post<{ cancelled: boolean }>(`/scans/working-copy/${id}/cancel`),
}
