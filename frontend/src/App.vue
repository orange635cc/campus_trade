<script setup>
import { computed, onMounted, ref } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { ElMessage, ElMessageBox } from 'element-plus'
import { useUserStore } from '@/stores/user'
import { useNotificationStore } from '@/stores/notification'

const route = useRoute()
const router = useRouter()
const userStore = useUserStore()
const notificationStore = useNotificationStore()

const isMobile = ref(window.innerWidth < 768)
window.addEventListener('resize', () => {
  isMobile.value = window.innerWidth < 768
})

const keyword = ref('')

const isChat = computed(() => route.path.startsWith('/chat'))
const isAdmin = computed(() => route.path.startsWith('/admin'))

const searchKeyword = computed(() => route.query.keyword || '')

const notifications = computed(() => notificationStore.list)
const showNotifications = ref(false)

onMounted(() => {
  if (userStore.isLoggedIn) {
    userStore.fetchMe()
    userStore.fetchSummary()
  }
})

if (userStore.isLoggedIn) notificationStore.startPolling(5000)

async function loadNotifications() {
  if (!userStore.isLoggedIn) return
  await notificationStore.loadAll()
}

async function onNotificationClick(n) {
  if (!n.is_read) await notificationStore.markOne(n.id)
  showNotifications.value = false
  if (n.ref_type === 'order') router.push(`/orders/${n.ref_id}`)
  else if (n.ref_type === 'wtb') router.push(`/wtb/${n.ref_id}`)
}

async function readAll() {
  await notificationStore.markAll()
  await notificationStore.loadAll()
}

async function onDeleteNotification(n) {
  await notificationStore.removeOne(n.id)
}

async function onClearNotifications() {
  try {
    await ElMessageBox.confirm('确定清空全部通知？清空后不可恢复。', '清空通知', {
      type: 'warning',
      confirmButtonText: '清空',
      cancelButtonText: '取消',
    })
  } catch {
    return
  }
  await notificationStore.clearAll()
  ElMessage.success('通知已清空')
}

function onSearch() {
  router.push({ path: '/', query: keyword.value ? { keyword: keyword.value } : {} })
}

function handleCommand(cmd) {
  if (cmd === 'profile') router.push('/profile')
  else if (cmd === 'credit') router.push('/credit')
  else if (cmd === 'wallet') router.push('/wallet')
  else if (cmd === 'orders') router.push('/orders')
  else if (cmd === 'favorites') router.push('/favorites')
  else if (cmd === 'logout') {
    userStore.logout()
    notificationStore.stopPolling()
    ElMessage.success('已退出登录')
    router.push('/')
  }
}
</script>

<template>
  <div class="app-root">
    <header v-if="!isAdmin && !isChat" class="navbar">
      <div class="navbar-inner">
        <router-link to="/" class="logo">
          <span class="logo-icon">🛍️</span>
          <span class="logo-text">拾光集市</span>
        </router-link>

        <div v-if="!isMobile" class="search-box">
          <el-input
            v-model="keyword"
            :placeholder="searchKeyword ? `搜索：${searchKeyword}` : '搜索校园二手好物'"
            clearable
            @keyup.enter="onSearch"
          >
            <template #append>
              <el-button @click="onSearch"><el-icon><Search /></el-icon></el-button>
            </template>
          </el-input>
        </div>

        <nav v-if="!isMobile" class="nav-links">
          <router-link to="/" class="nav-link">首页</router-link>
          <router-link to="/wtb" class="nav-link">求购专区</router-link>
          <router-link to="/publish" class="nav-link publish-btn">
            <el-icon><Plus /></el-icon> 发布
          </router-link>
        </nav>

        <div class="nav-right">
          <template v-if="userStore.isLoggedIn">
            <el-badge :value="userStore.summary.chat_unread" :hidden="!userStore.summary.chat_unread" :max="99">
              <router-link to="/chat" class="icon-link"><el-icon :size="22"><ChatDotRound /></el-icon></router-link>
            </el-badge>

            <el-popover placement="bottom" :width="360" trigger="click" @show="loadNotifications">
              <template #reference>
                <el-badge :value="notificationStore.unread" :hidden="!notificationStore.unread" :max="99">
                  <el-icon :size="22" class="icon-link"><Bell /></el-icon>
                </el-badge>
              </template>
              <div class="notif-header">
                <span>系统通知</span>
                <span class="notif-header-actions">
                  <el-button link type="primary" size="small" @click="readAll">全部已读</el-button>
                  <el-button v-if="notifications.length" link type="danger" size="small" @click="onClearNotifications">清空</el-button>
                </span>
              </div>
              <div class="notif-list">
                <div v-if="!notifications.length" class="notif-empty">暂无通知</div>
                <div
                  v-for="n in notifications"
                  :key="n.id"
                  class="notif-item"
                  :class="{ unread: !n.is_read }"
                  @click="onNotificationClick(n)"
                >
                  <div class="notif-title-row">
                    <span class="notif-title">{{ n.title }}</span>
                    <el-icon class="notif-del" title="删除通知" @click.stop="onDeleteNotification(n)"><Delete /></el-icon>
                  </div>
                  <div class="notif-content">{{ n.content }}</div>
                  <div class="notif-time">{{ new Date(n.created_at).toLocaleString() }}</div>
                </div>
              </div>
            </el-popover>

            <el-dropdown @command="handleCommand">
              <span class="user-chip">
                <el-avatar :size="30" :src="userStore.user?.avatar || undefined">
                  {{ userStore.user?.nickname?.slice(0, 1) }}
                </el-avatar>
                <span v-if="!isMobile" class="user-nickname">{{ userStore.user?.nickname }}</span>
                <el-icon><ArrowDown /></el-icon>
              </span>
              <template #dropdown>
                <el-dropdown-menu>
                  <el-dropdown-item command="profile">个人中心</el-dropdown-item>
                  <el-dropdown-item command="orders">我的订单</el-dropdown-item>
                  <el-dropdown-item command="favorites">我的收藏</el-dropdown-item>
                  <el-dropdown-item command="credit">我的信用</el-dropdown-item>
                  <el-dropdown-item command="wallet">我的钱包</el-dropdown-item>
                  <el-dropdown-item v-if="userStore.isAdmin" divided command="admin" @click="router.push('/admin')">管理后台</el-dropdown-item>
                  <el-dropdown-item command="logout" divided>退出登录</el-dropdown-item>
                </el-dropdown-menu>
              </template>
            </el-dropdown>
          </template>
          <template v-else>
            <router-link to="/login"><el-button round>登录</el-button></router-link>
            <router-link to="/register" class="ml-8">
              <el-button round type="primary" class="btn-gradient">注册</el-button>
            </router-link>
          </template>
        </div>
      </div>
    </header>

    <main class="main-area">
      <router-view v-slot="{ Component }">
        <transition name="fade-slide" mode="out-in">
          <component :is="Component" />
        </transition>
      </router-view>
    </main>

    <nav v-if="isMobile && !isAdmin && !isChat" class="tabbar">
      <router-link to="/" class="tab-item"><el-icon><HomeFilled /></el-icon><span>首页</span></router-link>
      <router-link to="/wtb" class="tab-item"><el-icon><Flag /></el-icon><span>求购</span></router-link>
      <router-link to="/publish" class="tab-item tab-publish"><div class="tab-publish-btn"><el-icon :size="22"><Plus /></el-icon></div><span>发布</span></router-link>
      <router-link to="/chat" class="tab-item">
        <el-badge :value="userStore.summary.chat_unread" :hidden="!userStore.summary.chat_unread" :max="99">
          <el-icon><ChatDotRound /></el-icon>
        </el-badge>
        <span>聊天</span>
      </router-link>
      <router-link to="/profile" class="tab-item"><el-icon><User /></el-icon><span>我的</span></router-link>
    </nav>
  </div>
</template>

<style scoped>
.app-root {
  min-height: 100vh;
  background: var(--bg-gradient);
  background-attachment: fixed;
  display: flex;
  flex-direction: column;
}

.navbar {
  position: sticky;
  top: 0;
  z-index: 100;
  background: rgba(255, 255, 255, 0.85);
  backdrop-filter: blur(12px);
  border-bottom: 1px solid rgba(99, 102, 241, 0.1);
}
.navbar-inner {
  max-width: 1200px;
  margin: 0 auto;
  display: flex;
  align-items: center;
  gap: 20px;
  padding: 12px 16px;
}
.logo {
  display: flex;
  align-items: center;
  gap: 8px;
  text-decoration: none;
  font-size: 20px;
  font-weight: 700;
  color: var(--text-primary);
}
.logo-text {
  background: var(--brand-gradient);
  -webkit-background-clip: text;
  background-clip: text;
  color: transparent;
}
.search-box {
  flex: 1;
  max-width: 360px;
}
.nav-links {
  display: flex;
  align-items: center;
  gap: 18px;
  margin-left: auto;
}
.nav-link {
  text-decoration: none;
  color: var(--text-primary);
  font-size: 15px;
  transition: var(--transition-base);
}
.nav-link:hover {
  color: var(--brand-color);
}
.nav-link.router-link-exact-active {
  color: var(--brand-color);
  font-weight: 600;
}
.publish-btn {
  display: flex;
  align-items: center;
  gap: 4px;
  background: var(--brand-gradient);
  color: #fff !important;
  padding: 8px 16px;
  border-radius: 20px;
}
.publish-btn:hover {
  opacity: 0.9;
  transform: translateY(-1px);
}
.nav-right {
  display: flex;
  align-items: center;
  gap: 18px;
  margin-left: auto;
}
.nav-links + .nav-right {
  margin-left: 0;
}
.icon-link {
  color: var(--text-primary);
  cursor: pointer;
  display: flex;
  align-items: center;
}
.user-chip {
  display: flex;
  align-items: center;
  gap: 8px;
  cursor: pointer;
}
.user-nickname {
  max-width: 90px;
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
  font-size: 14px;
}
.main-area {
  flex: 1;
}
.ml-8 {
  margin-left: 8px;
}

.notif-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  padding-bottom: 8px;
  border-bottom: 1px solid #f0f0f0;
  font-weight: 600;
}
.notif-list {
  max-height: 360px;
  overflow-y: auto;
}
.notif-empty {
  padding: 24px;
  text-align: center;
  color: var(--text-secondary);
}
.notif-item {
  padding: 10px 8px;
  border-radius: 8px;
  cursor: pointer;
  transition: var(--transition-base);
}
.notif-item:hover {
  background: #f5f7ff;
}
.notif-item.unread {
  background: #eef2ff;
}
.notif-header-actions {
  display: flex;
  align-items: center;
  gap: 4px;
}
.notif-title-row {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 8px;
}
.notif-title {
  font-weight: 600;
  font-size: 14px;
}
.notif-del {
  color: #c0c4cc;
  opacity: 0;
  transition: var(--transition-base);
  cursor: pointer;
}
.notif-item:hover .notif-del {
  opacity: 1;
}
.notif-del:hover {
  color: var(--color-expense);
}
.notif-content {
  font-size: 13px;
  color: var(--text-secondary);
  margin-top: 4px;
}
.notif-time {
  font-size: 12px;
  color: #c0c4cc;
  margin-top: 4px;
}

.tabbar {
  position: fixed;
  bottom: 0;
  left: 0;
  right: 0;
  z-index: 100;
  display: flex;
  background: #fff;
  border-top: 1px solid rgba(99, 102, 241, 0.1);
  padding: 6px 0 calc(6px + env(safe-area-inset-bottom));
}
.tab-item {
  flex: 1;
  display: flex;
  flex-direction: column;
  align-items: center;
  gap: 2px;
  text-decoration: none;
  color: var(--text-secondary);
  font-size: 12px;
}
.tab-item.router-link-exact-active {
  color: var(--brand-color);
}
.tab-publish-btn {
  width: 44px;
  height: 44px;
  border-radius: 50%;
  background: var(--brand-gradient);
  color: #fff;
  display: flex;
  align-items: center;
  justify-content: center;
  margin-top: -18px;
  box-shadow: var(--shadow-card-hover);
}
</style>

<style>
body {
  margin: 0;
  font-family: 'PingFang SC', 'Microsoft YaHei', -apple-system, BlinkMacSystemFont, sans-serif;
  color: var(--text-primary);
}
#app {
  min-height: 100vh;
}
</style>