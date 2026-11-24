import { defineStore } from 'pinia'
import { login as apiLogin, register as apiRegister, fetchMe } from '@/api/auth'
import { fetchSummary } from '@/api/chat'

export const useUserStore = defineStore('user', {
  state: () => ({
    token: localStorage.getItem('sg_token') || '',
    user: JSON.parse(localStorage.getItem('sg_user') || 'null'),
    summary: { chat_unread: 0, notification_unread: 0, total: 0 },
  }),
  getters: {
    isLoggedIn: (state) => !!state.token,
    isAdmin: (state) => state.user?.role === 'admin',
  },
  actions: {
    setSession(token, user) {
      this.token = token
      this.user = user
      localStorage.setItem('sg_token', token)
      localStorage.setItem('sg_user', JSON.stringify(user))
    },
    async login(data) {
      const res = await apiLogin(data)
      this.setSession(res.token, res.user)
      return res
    },
    async register(data) {
      const res = await apiRegister(data)
      this.setSession(res.token, res.user)
      return res
    },
    logout() {
      this.token = ''
      this.user = null
      this.summary = { chat_unread: 0, notification_unread: 0, total: 0 }
      localStorage.removeItem('sg_token')
      localStorage.removeItem('sg_user')
    },
    async fetchMe() {
      if (!this.token) return null
      try {
        this.user = await fetchMe()
        localStorage.setItem('sg_user', JSON.stringify(this.user))
      } catch (e) {
        if (e && e.code === 2001) this.logout()
      }
      return this.user
    },
    async fetchSummary() {
      if (!this.token) return
      try {
        this.summary = await fetchSummary()
      } catch (e) {
        /* ignore */
      }
    },
  },
})