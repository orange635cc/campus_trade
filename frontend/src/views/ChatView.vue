<script setup>
import { computed, onMounted, onUnmounted, ref, watch } from 'vue'
import { useRoute } from 'vue-router'
import { ElMessage, ElMessageBox } from 'element-plus'
import { useUserStore } from '@/stores/user'
import { useChatStore } from '@/stores/chat'
import PollingChatWindow from '@/components/PollingChatWindow.vue'
import CreditBadge from '@/components/CreditBadge.vue'

const route = useRoute()
const userStore = useUserStore()
const chatStore = useChatStore()

const windowRef = ref(null)

const conversations = computed(() => chatStore.conversations)
const activeId = computed(() => chatStore.activeId)
const activeConversation = computed(() => chatStore.activeConversation)

const peerStatus = computed(() => activeConversation.value?.peer?.status)
const peerDisabled = computed(() => ['banned', 'deactivated'].includes(peerStatus.value))
const peerDisabledTip = computed(() =>
  peerStatus.value === 'deactivated' ? '对方账号已注销，无法继续收发消息' : '对方账号已被封禁，无法继续收发消息'
)

function openConversation(id) {
  chatStore.selectConversation(id)
}

async function onDeleteConversation(convo) {
  try {
    await ElMessageBox.confirm(
      '删除后该会话的历史消息将从您的消息列表移除，对方仍可保留其聊天记录。',
      '删除聊天记录',
      { type: 'warning', confirmButtonText: '删除', cancelButtonText: '取消' }
    )
  } catch {
    return
  }
  await chatStore.removeConversation(convo.id)
  ElMessage.success('聊天记录已删除')
  userStore.fetchSummary()
}

onMounted(() => {
  chatStore.loadConversations(route.query.cid)
  chatStore.startListPolling()
})

onUnmounted(() => {
  chatStore.stopAllPolling()
  windowRef.value?.stop()
})

watch(activeId, () => {
  userStore.fetchSummary()
})
</script>

<template>
  <div class="chat-page">
    <aside class="convo-list">
      <div class="convo-header">
        <span>消息</span>
        <el-badge :value="userStore.summary.chat_unread" :hidden="!userStore.summary.chat_unread" :max="99" />
      </div>
      <div class="convo-scroll">
        <div v-if="!conversations.length" class="empty">
          <el-icon :size="36" color="#dcdfe6"><ChatDotRound /></el-icon>
          <p>暂无会话</p>
        </div>
        <div
          v-for="c in conversations"
          :key="c.id"
          class="convo-item"
          :class="{ active: c.id === activeId }"
          @click="openConversation(c.id)"
        >
          <el-badge :value="c.unread" :hidden="!c.unread" :max="99">
            <el-avatar :size="42" :src="c.peer?.avatar || undefined">{{ c.peer?.nickname?.slice(0, 1) }}</el-avatar>
          </el-badge>
          <div class="convo-info">
            <div class="top-row">
              <span class="name">{{ c.peer?.nickname }}</span>
              <CreditBadge v-if="c.peer" :level="c.peer.credit_level" />
            </div>
            <div class="last-msg">{{ c.last_message?.content || '开始对话吧' }}</div>
            <div v-if="c.source_product" class="source">
              关于「{{ c.source_product.title }}」
            </div>
          </div>
          <el-button
            class="convo-del"
            link
            type="danger"
            size="small"
            title="删除聊天记录"
            @click.stop="onDeleteConversation(c)"
          >
            <el-icon><Delete /></el-icon>
          </el-button>
        </div>
      </div>
    </aside>

    <section class="chat-main">
      <template v-if="activeId && activeConversation">
        <div class="chat-header">
          <span class="peer-name">{{ activeConversation.peer?.nickname }}</span>
          <CreditBadge :level="activeConversation.peer?.credit_level" />
          <span v-if="peerDisabled" class="banned-tip">
            <el-icon><WarningFilled /></el-icon>
            {{ peerStatus === 'deactivated' ? '对方账号已注销' : '对方账号已被封禁' }}
          </span>
        </div>
        <div class="chat-body" :class="{ banned: peerDisabled }">
          <PollingChatWindow
            ref="windowRef"
            :conversation-id="activeId"
            :me="userStore.user || {}"
            :peer="activeConversation.peer"
          />
          <div v-if="peerDisabled" class="banned-mask">{{ peerDisabledTip }}</div>
        </div>
      </template>
      <div v-else class="no-active">
        <el-icon :size="48" color="#dcdfe6"><ChatDotRound /></el-icon>
        <p>选择一个会话开始聊天</p>
      </div>
    </section>
  </div>
</template>

<style scoped>
.chat-page {
  display: grid;
  grid-template-columns: 320px 1fr;
  height: calc(100vh - 62px);
}
@media (max-width: 768px) {
  .chat-page {
    grid-template-columns: 1fr;
    height: calc(100vh - 54px);
  }
  .convo-list {
    display: none;
  }
}
.convo-list {
  background: #fff;
  border-right: 1px solid #f0f0f5;
  display: flex;
  flex-direction: column;
}
.convo-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  padding: 16px;
  font-weight: 700;
  border-bottom: 1px solid #f5f5f7;
}
.convo-scroll {
  flex: 1;
  overflow-y: auto;
}
.empty {
  text-align: center;
  padding: 40px 0;
  color: var(--text-secondary);
}
.convo-item {
  display: flex;
  gap: 12px;
  padding: 12px 14px;
  cursor: pointer;
  transition: var(--transition-base);
  border-bottom: 1px solid #fafafa;
}
.convo-item .convo-del {
  align-self: center;
  opacity: 0;
  transition: var(--transition-base);
}
.convo-item:hover .convo-del {
  opacity: 1;
}
.convo-item:hover {
  background: #f8f9fe;
}
.convo-item.active {
  background: #eef2ff;
}
.convo-info {
  flex: 1;
  min-width: 0;
}
.top-row {
  display: flex;
  justify-content: space-between;
  align-items: center;
  gap: 6px;
}
.name {
  font-weight: 600;
  font-size: 14px;
}
.last-msg {
  font-size: 13px;
  color: var(--text-secondary);
  margin-top: 4px;
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
}
.source {
  font-size: 12px;
  color: var(--brand-color);
  margin-top: 3px;
}
.chat-main {
  display: flex;
  flex-direction: column;
  background: #f8f9fc;
}
.chat-header {
  background: #fff;
  padding: 12px 20px;
  display: flex;
  align-items: center;
  gap: 10px;
  border-bottom: 1px solid #f0f0f5;
}
.peer-name {
  font-weight: 700;
}
.banned-tip {
  color: var(--color-expense);
  font-size: 13px;
  display: flex;
  align-items: center;
  gap: 4px;
}
.chat-body {
  flex: 1;
  position: relative;
  overflow: hidden;
}
.chat-body.banned :deep(.input-bar) {
  pointer-events: none;
  opacity: 0.5;
}
.banned-mask {
  position: absolute;
  bottom: 90px;
  left: 50%;
  transform: translateX(-50%);
  background: rgba(245, 108, 108, 0.92);
  color: #fff;
  padding: 8px 20px;
  border-radius: 20px;
  font-size: 13px;
  z-index: 10;
}
.no-active {
  flex: 1;
  display: flex;
  flex-direction: column;
  align-items: center;
  justify-content: center;
  color: var(--text-secondary);
}
</style>