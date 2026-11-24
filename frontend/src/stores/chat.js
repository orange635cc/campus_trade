import { defineStore } from 'pinia'
import {
  deleteConversation as apiDeleteConversation,
  fetchConversations,
  pullMessages,
  sendMessage as apiSendMessage,
} from '@/api/chat'

let listTimer = null
let messageTimer = null

export const useChatStore = defineStore('chat', {
  state: () => ({
    conversations: [],
    activeId: null,
    messages: [],
    lastId: 0,
    sending: false,
  }),
  getters: {
    activeConversation: (state) =>
      state.conversations.find((c) => c.id === state.activeId) || null,
  },
  actions: {
    async loadConversations(preferredCid = null) {
      const res = await fetchConversations({ page: 1, page_size: 50 })
      this.conversations = res.list
      const preferred = preferredCid != null ? Number(preferredCid) : null
      if (this.activeId && !res.list.some((c) => c.id === this.activeId)) {
        this.activeId = res.list[0]?.id ?? null
      } else if (!this.activeId && res.list.length) {
        this.activeId = res.list.some((c) => c.id === preferred) ? preferred : res.list[0].id
      }
    },
    selectConversation(id) {
      if (this.activeId === id) return
      this.stopMessagePolling()
      this.activeId = id
      this.messages = []
      this.lastId = 0
    },
    async loadMessages(conversationId) {
      this.activeId = conversationId
      this.messages = []
      this.lastId = 0
      const res = await pullMessages(conversationId, 0, 50)
      if (this.activeId !== conversationId) return
      this.messages = res.messages
      this.lastId = res.last_id || (res.messages.length ? res.messages[res.messages.length - 1].id : 0)
    },
    async fetchNewMessages() {
      if (!this.activeId) return false
      const cid = this.activeId
      const res = await pullMessages(cid, this.lastId, 50)
      if (this.activeId !== cid) return false
      if (res.messages && res.messages.length) {
        this.messages.push(...res.messages)
        this.lastId = res.last_id
        return true
      }
      return false
    },
    async sendMessage(content) {
      if (!this.activeId || this.sending) return
      this.sending = true
      try {
        await apiSendMessage(this.activeId, content)
        await this.fetchNewMessages()
      } finally {
        this.sending = false
      }
    },
    async removeConversation(id) {
      await apiDeleteConversation(id)
      if (this.activeId === id) {
        this.stopMessagePolling()
        this.activeId = null
        this.messages = []
        this.lastId = 0
      }
      await this.loadConversations()
    },
    startListPolling(interval = 5000) {
      if (listTimer) return
      const tick = () => {
        if (!document.hidden) this.loadConversations().catch(() => {})
      }
      listTimer = setInterval(tick, interval)
      tick()
    },
    stopListPolling() {
      if (listTimer) {
        clearInterval(listTimer)
        listTimer = null
      }
    },
    startMessagePolling(interval = 1500) {
      if (messageTimer) return
      messageTimer = setInterval(() => {
        if (!document.hidden) this.fetchNewMessages().catch(() => {})
      }, interval)
    },
    stopMessagePolling() {
      if (messageTimer) {
        clearInterval(messageTimer)
        messageTimer = null
      }
    },
    stopAllPolling() {
      this.stopListPolling()
      this.stopMessagePolling()
    },
  },
})