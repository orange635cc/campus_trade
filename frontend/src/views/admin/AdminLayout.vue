<script setup>
import { useRouter } from 'vue-router'

const router = useRouter()
</script>

<template>
  <div class="admin-layout">
    <aside class="sidebar">
      <div class="admin-brand">
        <span>🛍️</span> 拾光集市 · 管理后台
      </div>
      <nav class="menu">
        <router-link to="/admin/dashboard" class="menu-item"><el-icon><DataBoard /></el-icon>仪表盘</router-link>
        <router-link to="/admin/users" class="menu-item"><el-icon><User /></el-icon>用户管理</router-link>
        <router-link to="/admin/products" class="menu-item"><el-icon><Goods /></el-icon>商品治理</router-link>

        <router-link to="/admin/reports" class="menu-item"><el-icon><Warning /></el-icon>举报处理</router-link>
        <router-link to="/admin/disputes" class="menu-item"><el-icon><ScaleToOriginal /></el-icon>纠纷仲裁</router-link>
        <router-link to="/admin/audit-logs" class="menu-item"><el-icon><Document /></el-icon>审计日志</router-link>
      </nav>
      <div class="back-home">
        <el-button round size="small" @click="router.push('/')">
          <el-icon><Back /></el-icon>&nbsp;返回前台
        </el-button>
      </div>
    </aside>
    <main class="admin-main">
      <router-view v-slot="{ Component }">
        <transition name="fade-slide" mode="out-in">
          <component :is="Component" />
        </transition>
      </router-view>
    </main>
  </div>
</template>

<style scoped>
.admin-layout {
  display: grid;
  grid-template-columns: 230px 1fr;
  min-height: 100vh;
}
.admin-main {
  background: #f6f7fb;
  padding: 22px;
  overflow-x: auto;
}
.sidebar {
  background: #fff;
  border-right: 1px solid #f0f0f5;
  display: flex;
  flex-direction: column;
  position: sticky;
  top: 0;
  height: 100vh;
}
.admin-brand {
  padding: 20px 18px;
  font-weight: 700;
  font-size: 15px;
  background: var(--brand-gradient);
  -webkit-background-clip: text;
  background-clip: text;
  color: transparent;
}
.menu {
  flex: 1;
  display: flex;
  flex-direction: column;
  gap: 2px;
  padding: 0 10px;
}
.menu-item {
  display: flex;
  align-items: center;
  gap: 10px;
  padding: 12px 14px;
  border-radius: 10px;
  text-decoration: none;
  color: var(--text-primary);
  font-size: 14px;
  transition: var(--transition-base);
}
.menu-item:hover {
  background: #f5f7ff;
  color: var(--brand-color);
}
.menu-item.router-link-active {
  background: var(--brand-gradient);
  color: #fff;
}
.back-home {
  padding: 16px;
}
@media (max-width: 768px) {
  .admin-layout {
    grid-template-columns: 1fr;
  }
  .sidebar {
    position: static;
    height: auto;
  }
  .menu {
    flex-direction: row;
    overflow-x: auto;
  }
}
</style>