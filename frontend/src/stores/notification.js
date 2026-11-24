import { defineStore } from 'pinia'
import {
  clearNotifications,
  deleteNotification,
  fetchNotifications,
  markRead,
} from '@/api/account'
import { fetchSummary } from '@/api/chat'
import { useUserStore } from '@/stores/user'

let timer = null

export const useNotificationStore = defineStore('notification', {
  state: () => ({
    list: [],
    unread: 0,
    polling: false,
  }),
  actions: {
    async loadAll() {
      const [res, summary] = await Promise.all([
        fetchNotifications({ page: 1, page_size: 10 }),
        fetchSummary(),
      ])
      this.list = res.list
      this.unread = summary.notification_unread
      useUserStore().summary = summary
    },
    async syncSummary() {
      const summary = await fetchSummary()
      this.unread = summary.notification_unread
      useUserStore().summary = summary
    },
    async markOne(id) {
      await markRead(id)
      const target = this.list.find((n) => n.id === id)
      if (target) target.is_read = 1
      await this.syncSummary()
    },
    async markAll() {
      await markRead()
      this.list.forEach((n) => {
        n.is_read = 1
      })
      await this.syncSummary()
    },
    async removeOne(id) {
      await deleteNotification(id)
      this.list = this.list.filter((n) => n.id !== id)
      await this.syncSummary()
    },
    async clearAll() {
      await clearNotifications()
      this.list = []
      await this.syncSummary()
    },
    startPolling(interval = 5000) {
      if (timer) return
      this.polling = true
      const tick = () => {
        if (!document.hidden) this.loadAll().catch(() => {})
      }
      timer = setInterval(tick, interval)
      tick()
    },
    stopPolling() {
      this.polling = false
      if (timer) {
        clearInterval(timer)
        timer = null
      }
    },
  },
})