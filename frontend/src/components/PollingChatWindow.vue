<script setup>
import { computed, nextTick, ref, watch } from 'vue'
import { useChatStore } from '@/stores/chat'

const props = defineProps({
  conversationId: { type: Number, required: true },
  me: { type: Object, required: true },
  peer: { type: Object, default: null },
})

const emit = defineEmits(['messages-loaded'])

const chatStore = useChatStore()

const messages = computed(() => chatStore.messages)
const draft = ref('')
const sending = ref(false)
const listRef = ref(null)

async function initialLoad() {
  await chatStore.loadMessages(props.conversationId)
  emit('messages-loaded')
  scrollToBottom()
}

async function fetchNew() {
  const added = await chatStore.fetchNewMessages()
  if (added) scrollToBottom()
}

async function send() {
  const content = draft.value.trim()
  if (!content || sending.value) return
  sending.value = true
  try {
    await chatStore.sendMessage(content)
    draft.value = ''
    await fetchNew()
  } finally {
    sending.value = false
  }
}

function scrollToBottom() {
  nextTick(() => {
    if (listRef.value) listRef.value.scrollTop = listRef.value.scrollHeight
  })
}

watch(
  () => props.conversationId,
  () => {
    chatStore.stopMessagePolling()
    initialLoad().then(() => chatStore.startMessagePolling())
  },
  { immediate: true }
)

defineExpose({ stop: () => chatStore.stopMessagePolling() })
</script>

<template>
  <div class="chat-window">
    <div ref="listRef" class="msg-list">
      <div v-if="!messages.length" class="empty">
        <el-icon :size="40" color="#dcdfe6"><ChatDotRound /></el-icon>
        <p>暂无消息，打个招呼吧～</p>
      </div>
      <div
        v-for="msg in messages"
        :key="msg.id"
        class="msg-row"
        :class="{ mine: msg.sender_id === me.id }"
      >
        <el-avatar :size="34" :src="(msg.sender_id === me.id ? me.avatar : peer?.avatar) || undefined">
          {{ (msg.sender_id === me.id ? me.nickname : peer?.nickname || '?').slice(0, 1) }}
        </el-avatar>
        <div class="bubble-wrap">
          <div class="bubble">{{ msg.content }}</div>
          <div class="time">{{ new Date(msg.created_at).toLocaleString() }}</div>
        </div>
      </div>
    </div>
    <div class="input-bar">
      <el-input
        v-model="draft"
        type="textarea"
        :rows="2"
        resize="none"
        maxlength="500"
        show-word-limit
        placeholder="输入消息…（≤500 字）"
        @keydown.enter.exact.prevent="send"
      />
      <el-button type="primary" class="btn-gradient send-btn" :loading="sending" @click="send">发送</el-button>
    </div>
  </div>
</template>

<style scoped>
.chat-window {
  display: flex;
  flex-direction: column;
  height: 100%;
}
.msg-list {
  flex: 1;
  overflow-y: auto;
  padding: 16px;
}
.empty {
  text-align: center;
  padding: 60px 0;
  color: var(--text-secondary);
}
.msg-row {
  display: flex;
  gap: 10px;
  margin-bottom: 14px;
}
.msg-row.mine {
  flex-direction: row-reverse;
}
.bubble-wrap {
  max-width: 68%;
  display: flex;
  flex-direction: column;
}
.msg-row.mine .bubble-wrap {
  align-items: flex-end;
}
.bubble {
  background: #fff;
  padding: 9px 14px;
  border-radius: 4px 14px 14px 14px;
  box-shadow: var(--shadow-card);
  font-size: 14px;
  line-height: 1.5;
  word-break: break-word;
  white-space: pre-wrap;
}
.msg-row.mine .bubble {
  background: var(--brand-gradient);
  color: #fff;
  border-radius: 14px 4px 14px 14px;
}
.time {
  font-size: 11px;
  color: #c0c4cc;
  margin-top: 3px;
}
.input-bar {
  display: flex;
  gap: 10px;
  padding: 12px;
  border-top: 1px solid #f0f0f5;
  background: #fff;
}
.send-btn {
  align-self: flex-end;
  height: 54px;
}
</style>