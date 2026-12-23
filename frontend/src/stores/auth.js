import { reactive, computed } from 'vue'

const state = reactive({
  token: localStorage.getItem('fixops_token') || '',
  user: JSON.parse(localStorage.getItem('fixops_user') || 'null'),
})

export const authStore = {
  state,
  isAuthenticated: computed(() => Boolean(state.token)),
  isAdmin: computed(() => state.user?.role?.toUpperCase() === 'ADMIN'),
  setSession(token, user) {
    state.token = token
    state.user = user
    localStorage.setItem('fixops_token', token)
    localStorage.setItem('fixops_user', JSON.stringify(user))
  },
  setUser(user) {
    state.user = user
    localStorage.setItem('fixops_user', JSON.stringify(user))
  },
  logout() {
    state.token = ''
    state.user = null
    localStorage.removeItem('fixops_token')
    localStorage.removeItem('fixops_user')
  },
}
