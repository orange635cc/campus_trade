import { createRouter, createWebHistory } from 'vue-router'
import { ElMessage } from 'element-plus'

const routes = [
  { path: '/', name: 'home', component: () => import('@/views/HomeView.vue') },
  { path: '/login', name: 'login', component: () => import('@/views/LoginView.vue'), meta: { guestOnly: true } },
  { path: '/register', name: 'register', component: () => import('@/views/RegisterView.vue'), meta: { guestOnly: true } },
  { path: '/products/:id', name: 'product-detail', component: () => import('@/views/ProductDetailView.vue') },
  { path: '/publish', name: 'publish', component: () => import('@/views/PublishView.vue'), meta: { requiresAuth: true } },
  { path: '/wtb', name: 'wtb', component: () => import('@/views/WtbListView.vue') },
  { path: '/wtb/:id', name: 'wtb-detail', component: () => import('@/views/WtbDetailView.vue') },
  { path: '/chat', name: 'chat', component: () => import('@/views/ChatView.vue'), meta: { requiresAuth: true } },
  { path: '/favorites', name: 'favorites', component: () => import('@/views/FavoritesView.vue'), meta: { requiresAuth: true } },
  { path: '/orders', name: 'orders', component: () => import('@/views/OrderListView.vue'), meta: { requiresAuth: true } },
  { path: '/orders/:id', name: 'order-detail', component: () => import('@/views/OrderDetailView.vue'), meta: { requiresAuth: true } },
  { path: '/profile', name: 'profile', component: () => import('@/views/ProfileView.vue'), meta: { requiresAuth: true } },
  { path: '/credit', name: 'credit', component: () => import('@/views/CreditView.vue'), meta: { requiresAuth: true } },
  { path: '/wallet', name: 'wallet', component: () => import('@/views/WalletView.vue'), meta: { requiresAuth: true } },
  {
    path: '/admin',
    component: () => import('@/views/admin/AdminLayout.vue'),
    meta: { requiresAuth: true, requiresAdmin: true },
    redirect: '/admin/dashboard',
    children: [
      { path: 'dashboard', name: 'admin-dashboard', component: () => import('@/views/admin/AdminDashboard.vue') },
      { path: 'users', name: 'admin-users', component: () => import('@/views/admin/AdminUsers.vue') },
      { path: 'products', name: 'admin-products', component: () => import('@/views/admin/AdminProducts.vue') },

      { path: 'reports', name: 'admin-reports', component: () => import('@/views/admin/AdminReports.vue') },
      { path: 'disputes', name: 'admin-disputes', component: () => import('@/views/admin/AdminDisputes.vue') },
      { path: 'audit-logs', name: 'admin-audit-logs', component: () => import('@/views/admin/AdminAuditLogs.vue') },
    ],
  },
  { path: '/:pathMatch(.*)*', redirect: '/' },
]

const router = createRouter({
  history: createWebHistory(),
  routes,
})

router.beforeEach((to) => {
  const token = localStorage.getItem('sg_token')
  if (to.meta.requiresAuth && !token) {
    ElMessage.warning('请先登录')
    return `/login?redirect=${encodeURIComponent(to.fullPath)}`
  }
  if (to.meta.guestOnly && token) {
    return '/'
  }
  if (to.meta.requiresAdmin) {
    const userStr = localStorage.getItem('sg_user')
    try {
      const user = userStr ? JSON.parse(userStr) : null
      if (!user || user.role !== 'admin') {
        ElMessage.error('无权访问管理后台')
        return '/'
      }
    } catch {
      return '/'
    }
  }
  return true
})

export default router