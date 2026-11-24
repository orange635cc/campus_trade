<script setup>
import { onMounted, reactive, ref } from 'vue'
import { ElMessage, ElMessageBox } from 'element-plus'
import { fetchAdminReports, resolveReport } from '@/api/admin'

const loading = ref(false)
const list = ref([])
const total = ref(0)
const filter = reactive({ status: '', page: 1, page_size: 10 })

const dialog = ref(null)
const form = ref({ result: 'confirmed', resolution: '', takedown: false })
const actionLoading = ref(false)

async function load() {
  loading.value = true
  try {
    const params = { ...filter }
    if (!params.status) delete params.status
    const res = await fetchAdminReports(params)
    list.value = res.list
    total.value = res.total
  } finally {
    loading.value = false
  }
}

onMounted(load)

function openResolve(report) {
  dialog.value = report
  form.value = { result: 'confirmed', resolution: '', takedown: false }
}

async function onResolve() {
  if (!form.value.resolution.trim()) {
    ElMessage.warning('处理说明必填')
    return
  }
  const report = dialog.value
  await ElMessageBox.confirm(
    `确认提交处理结论？处理后不可修改，举报双方将收到通知。`,
    '处理确认',
    { type: 'warning' }
  )
  actionLoading.value = true
  try {
    await resolveReport(report.id, form.value.result, form.value.resolution, form.value.takedown)
    ElMessage.success('处理完成')
    dialog.value = null
    load()
  } finally {
    actionLoading.value = false
  }
}

const TYPE = { product: '商品', user: '用户', wtb: '求购', message: '消息' }
const STATUS = { pending: '待处理', confirmed: '属实', rejected: '不属实' }
</script>

<template>
  <div>
    <h2 class="page-title">举报处理</h2>

    <div class="filter-bar card">
      <el-select v-model="filter.status" placeholder="全部状态" clearable style="width: 160px">
        <el-option label="待处理" value="pending" />
        <el-option label="属实" value="confirmed" />
        <el-option label="不属实" value="rejected" />
      </el-select>
      <el-button type="primary" @click="filter.page = 1; load()">查询</el-button>
    </div>

    <div class="card">
      <el-table :data="list" v-loading="loading" stripe>
        <el-table-column prop="id" label="ID" width="60" />
        <el-table-column label="举报对象" width="120">
          <template #default="{ row }">{{ TYPE[row.target_type] || row.target_type }} #{{ row.target_id }}</template>
        </el-table-column>
        <el-table-column label="举报人" width="120">
          <template #default="{ row }">{{ row.reporter_nickname }}</template>
        </el-table-column>
        <el-table-column prop="reason" label="举报理由" min-width="220" show-overflow-tooltip />
        <el-table-column label="状态" width="100">
          <template #default="{ row }">
            <el-tag :type="row.status === 'pending' ? 'warning' : row.status === 'confirmed' ? 'danger' : 'info'" size="small">
              {{ STATUS[row.status] }}
            </el-tag>
          </template>
        </el-table-column>
        <el-table-column label="提交时间" width="170">
          <template #default="{ row }">{{ new Date(row.created_at).toLocaleString() }}</template>
        </el-table-column>
        <el-table-column label="操作" width="120" fixed="right">
          <template #default="{ row }">
            <el-button v-if="row.status === 'pending'" type="primary" size="small" @click="openResolve(row)">处理</el-button>
            <span v-else style="color: #c0c4cc">已处理</span>
          </template>
        </el-table-column>
      </el-table>
      <div class="pagination">
        <el-pagination v-model:current-page="filter.page" :page-size="filter.page_size" :total="total" layout="total, prev, pager, next" background @current-change="load" />
      </div>
    </div>

    <el-dialog v-model="dialog" title="处理举报" width="460">
      <el-form label-position="top">
        <el-form-item label="处理结论">
          <el-radio-group v-model="form.result">
            <el-radio-button value="confirmed">属实</el-radio-button>
            <el-radio-button value="rejected">不属实</el-radio-button>
          </el-radio-group>
        </el-form-item>
        <el-form-item label="处理说明（必填，将通知双方）">
          <el-input v-model="form.resolution" type="textarea" :rows="3" maxlength="300" placeholder="说明核实情况与处理依据" />
        </el-form-item>
        <el-form-item v-if="form.result === 'confirmed' && dialog?.target_type === 'product'">
          <el-checkbox v-model="form.takedown">同步对被举报商品执行下架</el-checkbox>
        </el-form-item>
      </el-form>
      <template #footer>
        <el-button @click="dialog = null">取消</el-button>
        <el-button type="primary" :loading="actionLoading" @click="onResolve">提交处理</el-button>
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
.pagination {
  display: flex;
  justify-content: center;
  margin-top: 14px;
}
</style>