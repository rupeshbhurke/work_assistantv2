import { api } from './client'
import type { LogicalRepository, LogicalRepositoryDetail, WorkingCopy } from './types'

export const repositoriesApi = {
  list: () =>
    api.get<LogicalRepository[]>('/repositories'),

  get: (id: string) =>
    api.get<LogicalRepositoryDetail>(`/repositories/${id}`),

  listWorkingCopies: (rootPath?: string) =>
    api.get<WorkingCopy[]>(
      `/repositories/working-copies${rootPath ? `?root_path=${encodeURIComponent(rootPath)}` : ''}`
    ),
}
