<script setup>
import { onMounted, ref } from 'vue'
import { useRouter } from 'vue-router'
import { fetchAdminStats } from '@/api/admin'

const router = useRouter()
const loading = ref(true)
const stats = ref(null)

async function load() {
  loading.value = true
  try {
    stats.value = await fetchAdminStats()
  } finally {
    loading.value = false
  }
}

onMounted(load)

const cards = [
  { key: 'total_users', label: '用户总数', icon: 'User', color: '#6366f1' },
  { key: 'today_new_users', label: '今日新增用户', icon: 'Plus', color: '#8b5cf6' },
  { key: 'on_sale_products', label: '在售商品', icon: 'Goods', color: '#10b981' },
  { key: 'active_orders', label: '进行中订单', icon: 'List', color: '#f59e0b' },
  { key: 'escrow_total', label: '托管中资金总额', icon: 'Wallet', color: '#ef4444', money: true },
  { key: 'pending_reports', label: '待处理举报', icon: 'Warning', color: '#f97316', link: '/admin/reports' },
  { key: 'pending_disputes', label: '待仲裁纠纷', icon: 'ScaleToOriginal', color: '#dc2626', link: '/admin/disputes' },
]
</script>

<template>
  <div v-loading="loading">
    <h2 class="page-title">运营仪表盘</h2>
    <div class="stats-grid">
      <div
        v-for="c in cards"
        :key="c.key"
        class="stat-card card hover-lift"
        :class="{ clickable: c.link }"
        @click="c.link && router.push(c.link)"
      >
        <div class="icon-wrap" :style="{ background: c.color + '18', color: c.color }">
          <el-icon :size="24"><component :is="c.icon" /></el-icon>
        </div>
        <div class="stat-info">
          <div class="stat-value" :style="{ color: c.color }">
            {{ c.money ? '￥' : '' }}{{ stats?.[c.key] ?? '—' }}
          </div>
          <div class="stat-label">{{ c.label }}</div>
        </div>
        <el-icon v-if="c.link" class="arrow"><ArrowRight /></el-icon>
      </div>
    </div>

    <div class="card tips">
      <h4>平台概况</h4>
      <p>托管资金 = 处于「托管中 / 退款中 / 纠纷中」状态的订单金额合计；待办指标（举报 / 纠纷）可点击直达处理队列。</p>
    </div>
  </div>
</template>

<style scoped>
.page-title {
  margin: 4px 0 18px;
}
.card {
  background: #fff;
  border-radius: var(--radius-card);
  box-shadow: var(--shadow-card);
  padding: 20px;
}
.stats-grid {
  display: grid;
  grid-template-columns: repeat(auto-fill, minmax(240px, 1fr));
  gap: 16px;
}
.stat-card {
  display: flex;
  align-items: center;
  gap: 14px;
}
.stat-card.clickable {
  cursor: pointer;
}
.icon-wrap {
  width: 52px;
  height: 52px;
  border-radius: 14px;
  display: flex;
  align-items: center;
  justify-content: center;
  flex-shrink: 0;
}
.stat-value {
  font-size: 26px;
  font-weight: 800;
  line-height: 1.2;
}
.stat-label {
  color: var(--text-secondary);
  font-size: 13px;
  margin-top: 3px;
}
.arrow {
  margin-left: auto;
  color: #c0c4cc;
}
.tips {
  margin-top: 18px;
}
.tips h4 {
  margin: 0 0 8px;
}
.tips p {
  margin: 0;
  color: var(--text-secondary);
  font-size: 13px;
  line-height: 1.8;
}
</style>