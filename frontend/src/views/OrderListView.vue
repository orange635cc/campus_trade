<script setup>
import { computed, onMounted, ref, watch } from 'vue'
import { useRoute } from 'vue-router'
import { ElMessage, ElMessageBox } from 'element-plus'
import { deleteOrder, fetchOrders } from '@/api/orders'
import { ORDER_STATUS } from '@/constants/category'
import { useCountdown } from '@/composables/useCountdown'

const route = useRoute()
const loading = ref(false)
const list = ref([])
const total = ref(0)
const role = ref(route.query.role || 'buyer')
const status = ref(route.query.status || '')
const page = ref(1)
const pageSize = 10

async function load() {
  loading.value = true
  try {
    const res = await fetchOrders({
      role: role.value,
      status: status.value || undefined,
      page: page.value,
      page_size: pageSize,
    })
    list.value = res.list
    total.value = res.total
  } finally {
    loading.value = false
  }
}

onMounted(load)
watch([role, status], () => {
  page.value = 1
  load()
})

function statusMeta(s) {
  return ORDER_STATUS.find((x) => x.value === s) || {}
}

async function onDelete(item) {
  try {
    await ElMessageBox.confirm(
      '删除后该订单将不再显示在您的订单列表中，资金流水、信用记录与评价仍会保留。',
      '删除订单记录',
      { type: 'warning', confirmButtonText: '删除', cancelButtonText: '取消' }
    )
  } catch {
    return
  }
  await deleteOrder(item.id)
  ElMessage.success('订单记录已删除')
  if (list.value.length === 1 && page.value > 1) page.value -= 1
  await load()
}

const countdownMap = ref({})
function bindCountdown(item) {
  const deadline = ref(item.payment_deadline || item.confirm_deadline)
  const { text } = useCountdown(deadline)
  countdownMap.value[item.id] = text
  return text
}

const countdownTexts = computed(() => {
  const map = {}
  for (const item of list.value) {
    const dl = item.payment_deadline || item.confirm_deadline
    if (!dl) continue
    if (['pending_payment', 'awaiting_confirm'].includes(item.status)) {
      const { text } = useCountdown(ref(dl))
      map[item.id] = text
    }
  }
  return map
})
</script>

<template>
  <div class="page-container">
    <h2 class="page-title">我的订单</h2>

    <div class="tabs">
      <el-radio-group v-model="role">
        <el-radio-button value="buyer">我买到的</el-radio-button>
        <el-radio-button value="seller">我卖出的</el-radio-button>
      </el-radio-group>
      <el-select v-model="status" placeholder="全部状态" clearable style="width: 160px">
        <el-option v-for="s in ORDER_STATUS" :key="s.value" :label="s.label" :value="s.value" />
      </el-select>
    </div>

    <div v-loading="loading" class="list">
      <template v-if="list.length">
        <router-link v-for="item in list" :key="item.id" :to="`/orders/${item.id}`" class="order-card card hover-lift">
          <div class="thumb">
            <img v-if="item.product?.cover_url" :src="item.product.cover_url" />
            <el-icon v-else :size="30" color="#dcdfe6"><Picture /></el-icon>
          </div>
          <div class="info">
            <div class="title">{{ item.product?.title || `订单 ${item.order_no}` }}</div>
            <div class="meta">订单号 {{ item.order_no }} · {{ new Date(item.created_at).toLocaleString() }}</div>
          </div>
          <div class="right">
            <div class="amount">￥{{ item.amount }}</div>
            <el-tag :type="statusMeta(item.status).type" size="small">{{ statusMeta(item.status).label }}</el-tag>
            <div v-if="countdownTexts[item.id]" class="countdown">
              <el-icon><Timer /></el-icon>{{ countdownTexts[item.id].value }}
            </div>
            <el-button
              v-if="item.can_delete"
              link
              type="danger"
              size="small"
              class="del-btn"
              @click.prevent.stop="onDelete(item)"
            >
              <el-icon><Delete /></el-icon>&nbsp;删除
            </el-button>
          </div>
        </router-link>
      </template>
      <el-empty v-else-if="!loading" description="暂无订单">
        <router-link to="/"><el-button type="primary" round class="btn-gradient">去逛逛</el-button></router-link>
      </el-empty>
    </div>

    <div v-if="total > pageSize" class="pagination">
      <el-pagination v-model:current-page="page" :page-size="pageSize" :total="total" layout="prev, pager, next" background @current-change="load" />
    </div>
  </div>
</template>

<style scoped>
.page-title {
  margin: 6px 0 20px;
}
.tabs {
  display: flex;
  gap: 14px;
  margin-bottom: 18px;
}
.card {
  background: #fff;
  border-radius: var(--radius-card);
  box-shadow: var(--shadow-card);
  padding: 16px;
}
.order-card {
  display: flex;
  align-items: center;
  gap: 16px;
  text-decoration: none;
  color: var(--text-primary);
  margin-bottom: 14px;
}
.thumb {
  width: 76px;
  height: 76px;
  border-radius: 10px;
  background: #f5f7fa;
  overflow: hidden;
  display: flex;
  align-items: center;
  justify-content: center;
  flex-shrink: 0;
}
.thumb img {
  width: 100%;
  height: 100%;
  object-fit: cover;
}
.info {
  flex: 1;
  min-width: 0;
}
.title {
  font-weight: 600;
  font-size: 16px;
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
}
.meta {
  font-size: 12px;
  color: var(--text-secondary);
  margin-top: 6px;
}
.right {
  text-align: right;
  flex-shrink: 0;
}
.amount {
  color: var(--color-expense);
  font-weight: 700;
  font-size: 18px;
  margin-bottom: 6px;
}
.countdown {
  margin-top: 6px;
  font-size: 12px;
  color: #e6a23c;
  display: flex;
  align-items: center;
  gap: 4px;
  justify-content: flex-end;
}
.del-btn {
  margin-top: 6px;
  opacity: 0.75;
  transition: var(--transition-base);
}
.del-btn:hover {
  opacity: 1;
}
.pagination {
  display: flex;
  justify-content: center;
  margin-top: 20px;
}
</style>