import request from './request'

export function fetchAdminStats() {
  return request.get('/api/admin/stats')
}

export function fetchAdminUsers(params) {
  return request.get('/api/admin/users', { params })
}

export function banUser(id, reason) {
  return request.post(`/api/admin/users/${id}/ban`, { reason, confirm: true })
}

export function unbanUser(id) {
  return request.post(`/api/admin/users/${id}/unban`)
}

export function resetUserPassword(id) {
  return request.post(`/api/admin/users/${id}/reset-password`)
}

export function adjustUserCredit(id, delta, reason) {
  return request.post(`/api/admin/users/${id}/credit-adjust`, { delta, reason, confirm: true })
}

export function fetchAdminProducts(params) {
  return request.get('/api/admin/products', { params })
}

export function takedownProduct(id, reason) {
  return request.post(`/api/admin/products/${id}/takedown`, { reason, confirm: true })
}

export function fetchAdminReports(params) {
  return request.get('/api/admin/reports', { params })
}

export function resolveReport(id, result, resolution, takedownProductFlag) {
  return request.post(`/api/admin/reports/${id}/resolve`, {
    result,
    resolution,
    takedown_product: takedownProductFlag,
    confirm: true,
  })
}

export function fetchAdminDisputes() {
  return request.get('/api/admin/disputes')
}

export function arbitrateDispute(orderId, result, responsibility, reason) {
  return request.post(`/api/admin/disputes/${orderId}/arbitrate`, {
    result,
    responsibility,
    reason,
    confirm: true,
  })
}

export function fetchAuditLogs(params) {
  return request.get('/api/admin/audit-logs', { params })
}
