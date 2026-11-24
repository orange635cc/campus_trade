<script setup>
import { onMounted, reactive, ref } from 'vue'
import { ElMessage, ElMessageBox } from 'element-plus'
import { fetchAdminUsers, banUser, unbanUser, resetUserPassword, adjustUserCredit } from '@/api/admin'

const loading = ref(false)
const list = ref([])
const total = ref(0)
const filter = reactive({ keyword: '', status: '', page: 1, page_size: 10 })

const banDialog = ref(null)
const banReason = ref('')
const creditDialog = ref(null)
const creditForm = ref({ delta: 5, reason: '' })
const actionLoading = ref(false)

async function load() {
  loading.value = true
  try {
    const params = { ...filter }
    if (!params.keyword) delete params.keyword
    if (!params.status) delete params.status
    const res = await fetchAdminUsers(params)
    list.value = res.list
    total.value = res.total
  } finally {
    loading.value = false
  }
}

onMounted(load)

function openBan(user) {
  banDialog.value = user
  banReason.value = ''
}

async function onBan() {
  if (!banReason.value.trim()) {
    ElMessage.warning('封禁原因必填')
    return
  }
  const user = banDialog.value
  await ElMessageBox.confirm(
    `确认封禁用户「${user.nickname}（${user.student_id}）」？封禁后其将立即无法登录与交易。`,
    '封禁确认',
    { confirmButtonText: '确认封禁', cancelButtonText: '取消', type: 'warning' }
  )
  actionLoading.value = true
  try {
    await banUser(user.id, banReason.value)
    ElMessage.success('已封禁')
    banDialog.value = null
    load()
  } finally {
    actionLoading.value = false
  }
}

async function onUnban(user) {
  await ElMessageBox.confirm(`确认解封用户「${user.nickname}」？`, '解封确认', { type: 'info' })
  await unbanUser(user.id)
  ElMessage.success('已解封')
  load()
}

async function onResetPwd(user) {
  await ElMessageBox.confirm(
    `确认重置用户「${user.nickname}」的密码？重置后将生成新密码并通知用户。`,
    '重置密码',
    { type: 'warning' }
  )
  const res = await resetUserPassword(user.id)
  ElMessageBox.alert(`新密码：${res.new_password}`, '重置成功', { confirmButtonText: '知道了' })
}

function openCredit(user) {
  creditDialog.value = user
  creditForm.value = { delta: 5, reason: '' }
}

async function onCredit() {
  const user = creditDialog.value
  if (!creditForm.value.reason.trim()) {
    ElMessage.warning('调分事由必填')
    return
  }
  await ElMessageBox.confirm(
    `确认将用户「${user.nickname}」信用分调整 <b style="color:${creditForm.value.delta > 0 ? 'var(--color-income)' : 'var(--color-expense)'}">${creditForm.value.delta > 0 ? '+' : ''}${creditForm.value.delta}</b>？`,
    '调分确认',
    { dangerouslyUseHTMLString: true, type: 'warning' }
  )
  actionLoading.value = true
  try {
    await adjustUserCredit(user.id, creditForm.value.delta, creditForm.value.reason)
    ElMessage.success('已调整')
    creditDialog.value = null
    load()
  } finally {
    actionLoading.value = false
  }
}
</script>

<template>
  <div>
    <h2 class="page-title">用户管理</h2>

    <div class="filter-bar card">
      <el-input v-model="filter.keyword" placeholder="按学号 / 昵称搜索" clearable style="width: 240px" @keyup.enter="filter.page = 1; load()" />
      <el-select v-model="filter.status" placeholder="全部状态" clearable style="width: 140px">
        <el-option label="正常" value="active" />
        <el-option label="已封禁" value="banned" />
      </el-select>
      <el-button type="primary" @click="filter.page = 1; load()">查询</el-button>
    </div>

    <div class="card">
      <el-table :data="list" v-loading="loading" stripe>
        <el-table-column prop="id" label="ID" width="60" />
        <el-table-column prop="student_id" label="学号" width="110" />
        <el-table-column prop="nickname" label="昵称" width="120" />
        <el-table-column prop="email" label="邮箱" min-width="170" />
        <el-table-column label="角色" width="90">
          <template #default="{ row }">
            <el-tag :type="row.role === 'admin' ? 'danger' : 'info'" size="small">{{ row.role === 'admin' ? '管理员' : '用户' }}</el-tag>
          </template>
        </el-table-column>
        <el-table-column label="状态" width="90">
          <template #default="{ row }">
            <el-tag :type="row.status === 'active' ? 'success' : 'danger'" size="small">{{ row.status === 'active' ? '正常' : '已封禁' }}</el-tag>
          </template>
        </el-table-column>
        <el-table-column label="信用分" width="90">
          <template #default="{ row }">
            <span :style="{ color: row.credit_score >= 60 ? 'var(--color-income)' : 'var(--color-expense)', fontWeight: 700 }">{{ row.credit_score }}</span>
          </template>
        </el-table-column>
        <el-table-column label="余额" width="100">
          <template #default="{ row }">￥{{ row.balance }}</template>
        </el-table-column>
        <el-table-column label="操作" min-width="260" fixed="right">
          <template #default="{ row }">
            <template v-if="row.role !== 'admin'">
              <el-button v-if="row.status === 'active'" type="danger" size="small" plain @click="openBan(row)">封禁</el-button>
              <el-button v-else type="success" size="small" plain @click="onUnban(row)">解封</el-button>
              <el-button size="small" plain @click="onResetPwd(row)">重置密码</el-button>
              <el-button type="warning" size="small" plain @click="openCredit(row)">调分</el-button>
            </template>
            <span v-else style="color: #c0c4cc">—</span>
          </template>
        </el-table-column>
      </el-table>
      <div class="pagination">
        <el-pagination v-model:current-page="filter.page" :page-size="filter.page_size" :total="total" layout="total, prev, pager, next" background @current-change="load" />
      </div>
    </div>

    <el-dialog v-model="banDialog" :title="`封禁用户「${banDialog?.nickname}」`" width="420">
      <el-form label-position="top">
        <el-form-item label="封禁原因（必填，将通知用户）">
          <el-input v-model="banReason" type="textarea" :rows="2" maxlength="200" placeholder="如：发布违禁物品" />
        </el-form-item>
      </el-form>
      <template #footer>
        <el-button @click="banDialog = null">取消</el-button>
        <el-button type="danger" :loading="actionLoading" @click="onBan">确认封禁</el-button>
      </template>
    </el-dialog>

    <el-dialog v-model="creditDialog" :title="`信用调整「${creditDialog?.nickname}」`" width="420">
      <el-form label-position="top">
        <el-form-item label="调整分值（±N）">
          <el-input-number v-model="creditForm.delta" :min="-100" :max="100" :step="1" />
        </el-form-item>
        <el-form-item label="事由（必填）">
          <el-input v-model="creditForm.reason" maxlength="100" placeholder="如：核实恶意刷单" />
        </el-form-item>
      </el-form>
      <template #footer>
        <el-button @click="creditDialog = null">取消</el-button>
        <el-button type="primary" :loading="actionLoading" @click="onCredit">确认调整</el-button>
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