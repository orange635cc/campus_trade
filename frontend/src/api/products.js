import request from './request'

export function fetchProducts(params) {
  return request.get('/api/products', { params })
}

export function fetchProductDetail(id) {
  return request.get(`/api/products/${id}`)
}

export function publishProduct(formData) {
  return request.post('/api/products', formData)
}

export function updateProduct(id, data) {
  return request.put(`/api/products/${id}`, data)
}

export function offShelfProduct(id) {
  return request.post(`/api/products/${id}/off-shelf`)
}

export function deleteProduct(id) {
  return request.delete(`/api/products/${id}`)
}

export function reportProductView(id) {
  return request.post(`/api/products/${id}/view`)
}

export function fetchFavorites(params) {
  return request.get('/api/favorites', { params })
}

export function addFavorite(id) {
  return request.post(`/api/products/${id}/favorite`)
}

export function removeFavorite(id) {
  return request.delete(`/api/products/${id}/favorite`)
}