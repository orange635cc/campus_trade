<script setup>
import { onMounted, reactive, ref } from 'vue'
import { fetchAuditLogs } from '@/api/admin'

const loading = ref(false)
const list = ref([])
const total = ref(0)
const filter = reactive({
  action: '',
  target_type: '',
  operator_id: '',
  page: 1,
  page_size: 15,
})

async function load() {
  loading.value = true
  try {
    const params = { ...filter }
    for (const k of ['action', 'target_type', 'operator_id']) {
      if (!params[k] || !String(params[k]).trim()) delete params[k]
    }
    const res = await fetchAuditLogs(params)
    list.value = res.list
    total.value = res.total
  } finally {
    loading.value = false
  }
}

function search() {
  filter.page = 1
  load()
}

onMounted(() => {
  load()
})

const ACTION_LABELS = {
  USER_BAN: '封禁用户',
  USER_UNBAN: '解封用户',
  USER_RESET_PASSWORD: '重置密码',
  USER_CREDIT_ADJUST: '信用调分',
  PRODUCT_TAKEDOWN: '强制下架',
  REPORT_RESOLVE: '处理举报',
  ORDER_ARBITRATE: '纠纷仲裁',
  ARBITRATION_ABNORMAL: '仲裁资金异常告警',
  UNAUTHORIZED_ADMIN_ACCESS: '越权尝试',
}

function actionTagType(action) {
  if (action === 'ARBITRATION_ABNORMAL') return 'danger'
  if (action === 'UNAUTHORIZED_ADMIN_ACCESS') return 'warning'
  return 'info'
}

function targetText(row) {
  return `${row.target_type} #${row.target_id}`
}
</script>

<template>
  <div>
    <h2 class="page-title">审计日志</h2>

    <div class="filter-bar card">
      <el-input v-model="filter.action" placeholder="按动作搜索（如：仲裁）" clearable style="width: 200px" @keyup.enter="search" />
      <el-select v-model="filter.target_type" placeholder="全部目标类型" clearable style="width: 150px">
        <el-option label="用户" value="user" />
        <el-option label="商品" value="product" />
        <el-option label="订单" value="order" />
        <el-option label="举报" value="report" />
      </el-select>
      <el-button type="primary" @click="search">查询</el-button>
    </div>

    <div class="card">
      <el-table :data="list" v-loading="loading" stripe>
        <el-table-column prop="id" label="ID" width="70" />
        <el-table-column label="操作人" width="130">
          <template #default="{ row }">{{ row.operator_nickname }}</template>
        </el-table-column>
        <el-table-column label="动作" width="180">
          <template #default="{ row }">
            <el-tag :type="actionTagType(row.action)" size="small">
              {{ ACTION_LABELS[row.action] || row.action }}
            </el-tag>
          </template>
        </el-table-column>
        <el-table-column label="目标" min-width="180">
          <template #default="{ row }">{{ targetText(row) }}</template>
        </el-table-column>
        <el-table-column label="变更详情" min-width="300">
          <template #default="{ row }">
            <div class="detail">
              <div v-if="row.detail_before">前：{{ JSON.stringify(row.detail_before) }}</div>
              <div v-if="row.detail_after">后：{{ JSON.stringify(row.detail_after) }}</div>
            </div>
          </template>
        </el-table-column>
        <el-table-column label="时间" width="170">
          <template #default="{ row }">{{ new Date(row.created_at).toLocaleString() }}</template>
        </el-table-column>
      </el-table>
      <div class="pagination">
        <el-pagination v-model:current-page="filter.page" :page-size="filter.page_size" :total="total" layout="total, prev, pager, next" background @current-change="load" />
      </div>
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
  padding: 18px;
  margin-bottom: 16px;
}
.filter-bar {
  display: flex;
  flex-wrap: wrap;
  gap: 10px;
}
.detail {
  font-size: 12px;
  color: var(--text-secondary);
  line-height: 1.7;
  word-break: break-all;
}
.pagination {
  display: flex;
  justify-content: center;
  margin-top: 14px;
}
</style>