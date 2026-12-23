import http from './http'

export const authApi = {
  login: (data) => http.post('/users/login', data),
  register: (data) => http.post('/users/register', data),
  me: () => http.get('/users/me'),
}

export const deviceApi = {
  list: (params) => http.get('/devices/', { params }),
  create: (data) => http.post('/devices/', data),
  update: (id, data) => http.put(`/devices/${id}`, data),
  remove: (id) => http.delete(`/devices/${id}`),
}

export const workOrderApi = {
  list: (params) => http.get('/work-orders/', { params }),
  detail: (id) => http.get(`/work-orders/${id}`),
  create: (data) => http.post('/work-orders/', data),
  update: (id, data) => http.patch(`/work-orders/${id}`, data),
  assign: (id, data) => http.post(`/work-orders/${id}/assign`, data),
  process: (id, data) => http.post(`/work-orders/${id}/process`, data),
  complete: (id, data) => http.post(`/work-orders/${id}/complete`, data),
  logs: (id) => http.get(`/work-orders/${id}/logs`),
  assignees: () => http.get('/work-orders/assignees'),
}

export const userApi = {
  list: (params) => http.get('/users/', { params }),
  update: (id, data) => http.patch(`/users/${id}`, data),
}
