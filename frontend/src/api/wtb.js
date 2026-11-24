import request from './request'

export function fetchWtbList(params) {
  return request.get('/api/wtb', { params })
}

export function publishWtb(data) {
  return request.post('/api/wtb', data)
}

export function fetchWtbDetail(id) {
  return request.get(`/api/wtb/${id}`)
}

export function closeWtb(id) {
  return request.post(`/api/wtb/${id}/close`)
}

export function addWtbResponse(wtbId, data) {
  return request.post(`/api/wtb/${wtbId}/responses`, data)
}

export function editWtbResponse(responseId, data) {
  return request.put(`/api/wtb/responses/${responseId}`, data)
}

export function acceptWtbResponse(responseId) {
  return request.post(`/api/wtb/responses/${responseId}/accept`, { confirm: true })
}

export function submitReport(data) {
  return request.post('/api/reports', data)
}