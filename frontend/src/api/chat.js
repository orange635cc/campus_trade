import request from './request'

export function fetchSummary() {
  return request.get('/api/chat/summary')
}

export function fetchConversations(params) {
  return request.get('/api/chat/conversations', { params })
}

export function createConversation(peerId, sourceProductId) {
  return request.post('/api/chat/conversations', {
    peer_id: peerId,
    source_product_id: sourceProductId || null,
  })
}

export function pullMessages(conversationId, afterId, limit = 50) {
  return request.get(`/api/chat/conversations/${conversationId}/messages`, {
    params: { after_id: afterId, limit },
  })
}

export function sendMessage(conversationId, content) {
  return request.post(`/api/chat/conversations/${conversationId}/messages`, { content })
}
export function deleteConversation(conversationId) {
  return request.delete(`/api/chat/conversations/${conversationId}`)
}