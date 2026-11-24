<script setup>
import { onMounted, reactive, ref } from 'vue'
import { ElMessage, ElMessageBox } from 'element-plus'
import { fetchAdminProducts, takedownProduct } from '@/api/admin'

const loading = ref(false)
const list = ref([])
const total = ref(0)
const filter = reactive({ keyword: '', status: '', page: 1, page_size: 10 })

const dialog = ref(null)
const reason = ref('')
const actionLoading = ref(false)

async function load() {
  loading.value = true
  try {
    const params = { ...filter }
    if (!params.keyword) delete params.keyword
    if (!params.status) delete params.status
    const res = await fetchAdminProducts(params)
    list.value = res.list
    total.value = res.total
  } finally {
    loading.value = false
  }
}

onMounted(load)

async function openTakedown(product) {
  dialog.value = product
  reason.value = ''
}

async function onTakedown() {
  if (!reason.value.trim()) {
    ElMessage.warning('下架原因必填')
    return
  }
  const product = dialog.value
  await ElMessageBox.confirm(
    `确认强制下架「${product.title}」？下架后商品立即不可见，卖家将收到通知，进行中订单不受影响。`,
    '强制下架确认',
    { confirmButtonText: '确认下架', cancelButtonText: '取消', type: 'warning' }
  )
  actionLoading.value = true
  try {
    await takedownProduct(product.id, reason.value)
    ElMessage.success('已强制下架')
    dialog.value = null
    load()
  } finally {
    actionLoading.value = false
  }
}

const STATUS = { on_sale: '在售', off_shelf: '已下架', sold: '已售出', reserved: '交易中' }
</script>

<template>
  <div>
    <h2 class="page-title">商品治理</h2>

    <div class="filter-bar card">
      <el-input v-model="filter.keyword" placeholder="按标题搜索" clearable style="width: 240px" @keyup.enter="filter.page = 1; load()" />
      <el-select v-model="filter.status" placeholder="全部状态" clearable style="width: 140px">
        <el-option label="在售" value="on_sale" />
        <el-option label="已下架" value="off_shelf" />
        <el-option label="已售出" value="sold" />
      </el-select>
      <el-button type="primary" @click="filter.page = 1; load()">查询</el-button>
    </div>

    <div class="card">
      <el-table :data="list" v-loading="loading" stripe>
        <el-table-column label="商品" min-width="240">
          <template #default="{ row }">
            <div class="product-cell">
              <img v-if="row.cover_url" :src="row.cover_url" class="thumb" />
              <span class="p-title">{{ row.title }}</span>
            </div>
          </template>
        </el-table-column>
        <el-table-column prop="category_label" label="分类" width="100" />
        <el-table-column label="价格" width="100">
          <template #default="{ row }">￥{{ row.price }}</template>
        </el-table-column>
        <el-table-column label="状态" width="100">
          <template #default="{ row }">
            <el-tag :type="row.raw_status === 'on_sale' ? 'success' : row.raw_status === 'off_shelf' ? 'danger' : 'info'" size="small">
              {{ STATUS[row.raw_status] || row.raw_status }}
            </el-tag>
          </template>
        </el-table-column>
        <el-table-column label="卖家" width="110">
          <template #default="{ row }">{{ row.seller?.nickname || '—' }}</template>
        </el-table-column>
        <el-table-column label="浏览" width="80">
          <template #default="{ row }">{{ row.views }}</template>
        </el-table-column>
        <el-table-column label="操作" width="130" fixed="right">
          <template #default="{ row }">
            <el-button
              v-if="['on_sale', 'reserved'].includes(row.raw_status)"
              type="danger"
              size="small"
              plain
              @click="openTakedown(row)"
            >
              强制下架
            </el-button>
            <span v-else style="color: #c0c4cc">—</span>
          </template>
        </el-table-column>
      </el-table>
      <div class="pagination">
        <el-pagination v-model:current-page="filter.page" :page-size="filter.page_size" :total="total" layout="total, prev, pager, next" background @current-change="load" />
      </div>
    </div>

    <el-dialog v-model="dialog" :title="`强制下架「${dialog?.title}」`" width="420">
      <el-form label-position="top">
        <el-form-item label="下架原因（必填，将通知卖家）">
          <el-input v-model="reason" type="textarea" :rows="2" maxlength="200" placeholder="如：涉嫌违禁物品交易" />
        </el-form-item>
      </el-form>
      <template #footer>
        <el-button @click="dialog = null">取消</el-button>
        <el-button type="danger" :loading="actionLoading" @click="onTakedown">确认下架</el-button>
      </template>
    </el-dialog>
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
  gap: 10px;
}
.product-cell {
  display: flex;
  align-items: center;
  gap: 10px;
}
.thumb {
  width: 44px;
  height: 44px;
  border-radius: 8px;
  object-fit: cover;
}
.p-title {
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
}
.pagination {
  display: flex;
  justify-content: center;
  margin-top: 14px;
}
</style>