import { useQuery } from '@tanstack/react-query'
import { repositoriesApi } from '@/api/repositories'
import { POLL_INTERVAL_IDLE } from '@/lib/constants'

export function useRepositories() {
  return useQuery({
    queryKey: ['repositories'],
    queryFn: repositoriesApi.list,
    refetchInterval: POLL_INTERVAL_IDLE,
  })
}

export function useRepository(id: string | null) {
  return useQuery({
    queryKey: ['repositories', id],
    queryFn: () => repositoriesApi.get(id!),
    enabled: !!id,
  })
}

export function useWorkingCopies(rootPath?: string) {
  return useQuery({
    queryKey: ['working-copies', rootPath],
    queryFn: () => repositoriesApi.listWorkingCopies(rootPath),
    refetchInterval: POLL_INTERVAL_IDLE,
  })
}
