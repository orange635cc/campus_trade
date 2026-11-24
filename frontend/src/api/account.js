import request from './request'

export function fetchNotifications(params) {
  return request.get('/api/notifications', { params })
}

export function markRead(id) {
  return request.post('/api/notifications/read', id ? { id } : {})
}

export function deleteNotification(id) {
  return request.delete(`/api/notifications/${id}`)
}

export function clearNotifications() {
  return request.delete('/api/notifications')
}

export function fetchCredit() {
  return request.get('/api/credit/me')
}

export function fetchCreditRecords(params) {
  return request.get('/api/credit/records', { params })
}

export function fetchWallet() {
  return request.get('/api/wallet')
}

export function fetchWalletTransactions(params) {
  return request.get('/api/wallet/transactions', { params })
}

export function rechargeWallet(amount) {
  return request.post('/api/wallet/recharge', { amount, confirm: true })
}

export function withdrawWallet(amount) {
  return request.post('/api/wallet/withdraw', { amount, confirm: true })
}