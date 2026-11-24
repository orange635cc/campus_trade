import request from './request'

export function createOrder(productId) {
  return request.post('/api/orders', { product_id: productId })
}

export function fetchOrders(params) {
  return request.get('/api/orders', { params })
}

export function fetchOrderDetail(id) {
  return request.get(`/api/orders/${id}`)
}

export function payOrder(id) {
  return request.post(`/api/orders/${id}/pay`, { confirm: true })
}

export function shipOrder(id) {
  return request.post(`/api/orders/${id}/ship`)
}

export function confirmOrder(id) {
  return request.post(`/api/orders/${id}/confirm`, { confirm: true })
}

export function cancelOrder(id) {
  return request.post(`/api/orders/${id}/cancel`)
}

export function requestRefund(id, reason) {
  return request.post(`/api/orders/${id}/refund-request`, { reason })
}

export function respondRefund(id, agree) {
  return request.post(`/api/orders/${id}/refund-respond`, { agree })
}

export function openDispute(id, statement) {
  return request.post(`/api/orders/${id}/dispute`, { statement })
}

export function reviewOrder(id, rating, comment) {
  return request.post(`/api/orders/${id}/review`, { rating, comment })
}
export function deleteOrder(id) {
  return request.delete(`/api/orders/${id}`)
}