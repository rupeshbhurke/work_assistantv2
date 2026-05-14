import { api } from './client'
import type { Conversation, ChatMessage, ConversationState } from './types'

export const chatApi = {
  listConversations: () =>
    api.get<Conversation[]>('/chat/conversations'),

  createConversation: (title?: string) =>
    api.post<{ conversation_id: string; title?: string }>('/chat/conversations', { title }),

  getMessages: (conversationId: string) =>
    api.get<ChatMessage[]>(`/chat/conversations/${conversationId}/messages`),

  sendMessage: (conversationId: string, content: string) =>
    api.post<{ user_message: ChatMessage; assistant_message: ChatMessage }>(
      `/chat/conversations/${conversationId}/messages`,
      { content }
    ),

  getState: (conversationId: string) =>
    api.get<ConversationState>(`/chat/conversations/${conversationId}/state`),

  updateState: (conversationId: string, updates: Partial<ConversationState>) =>
    api.patch<{ updated: boolean }>(`/chat/conversations/${conversationId}/state`, {
      conversation_id: conversationId,
      ...updates,
    }),
}
