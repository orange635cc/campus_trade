import request from './request'

export function login(data) {
  return request.post('/api/auth/login', data)
}

export function register(data) {
  return request.post('/api/auth/register', data)
}

export function fetchMe() {
  return request.get('/api/auth/me')
}

export function updateProfile(data) {
  return request.put('/api/auth/profile', data)
}

export function changePassword(data) {
  return request.put('/api/auth/password', data)
}

export function fetchPublicUser(id) {
  return request.get(`/api/users/${id}`)
}

export function uploadAvatar(formData) {
  return request.post('/api/users/avatar', formData)
}
export function deactivateAccount(password) {
  return request.delete('/api/auth/account', { data: { password, confirm: true } })
}