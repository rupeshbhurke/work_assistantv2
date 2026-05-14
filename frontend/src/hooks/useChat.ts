import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query'
import { chatApi } from '@/api/chat'
import { POLL_INTERVAL_IDLE } from '@/lib/constants'

export function useConversations() {
  return useQuery({
    queryKey: ['conversations'],
    queryFn: chatApi.listConversations,
    refetchInterval: POLL_INTERVAL_IDLE,
  })
}

export function useMessages(conversationId: string | null) {
  return useQuery({
    queryKey: ['messages', conversationId],
    queryFn: () => chatApi.getMessages(conversationId!),
    enabled: !!conversationId,
    refetchInterval: 3_000,
  })
}

export function useConversationState(conversationId: string | null) {
  return useQuery({
    queryKey: ['conversation-state', conversationId],
    queryFn: () => chatApi.getState(conversationId!),
    enabled: !!conversationId,
    refetchInterval: 5_000,
  })
}

export function useCreateConversation() {
  const qc = useQueryClient()
  return useMutation({
    mutationFn: (title?: string) => chatApi.createConversation(title),
    onSuccess: () => qc.invalidateQueries({ queryKey: ['conversations'] }),
  })
}

export function useSendMessage() {
  const qc = useQueryClient()
  return useMutation({
    mutationFn: ({ conversationId, content }: { conversationId: string; content: string }) =>
      chatApi.sendMessage(conversationId, content),
    onSuccess: (_data, { conversationId }) => {
      qc.invalidateQueries({ queryKey: ['messages', conversationId] })
      qc.invalidateQueries({ queryKey: ['conversation-state', conversationId] })
    },
  })
}
