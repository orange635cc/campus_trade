<script setup>
import { onMounted, ref } from 'vue'
import { ElMessage, ElMessageBox } from 'element-plus'
import {
  fetchWallet, fetchWalletTransactions, rechargeWallet, withdrawWallet,
} from '@/api/account'
import AmountText from '@/components/AmountText.vue'
import { TX_TYPE_LABELS } from '@/constants/category'

const loading = ref(true)
const wallet = ref(null)
const transactions = ref([])
const total = ref(0)
const page = ref(1)
const pageSize = 15

const dialog = ref(null)
const dialogVisible = ref(false)
const dialogAmount = ref('')
const submitting = ref(false)

async function load() {
  loading.value = true
  try {
    wallet.value = await fetchWallet()
    const res = await fetchWalletTransactions({ page: page.value, page_size: pageSize })
    transactions.value = res.list
    total.value = res.total
  } finally {
    loading.value = false
  }
}

onMounted(load)

function openDialog(type) {
  dialog.value = type
  dialogAmount.value = ''
  dialogVisible.value = true
}

async function onSubmit() {
  const amount = Number(dialogAmount.value)
  if (!amount || amount <= 0 || isNaN(amount)) {
    ElMessage.warning('请输入正确的金额')
    return
  }
  const isRecharge = dialog.value === 'recharge'
  await ElMessageBox.confirm(
    `确认${isRecharge ? '充值' : '提现'} <span style="color:${isRecharge ? 'var(--color-income)' : 'var(--color-expense)'};font-size:24px;font-weight:700">${isRecharge ? '+' : '-'}￥${amount.toFixed(2)}</span> ？`,
    `${isRecharge ? '充值' : '提现'}确认`,
    { confirmButtonText: '确认', cancelButtonText: '取消', dangerouslyUseHTMLString: true }
  )
  submitting.value = true
  try {
    if (isRecharge) await rechargeWallet(amount.toFixed(2))
    else await withdrawWallet(amount.toFixed(2))
    ElMessage.success(isRecharge ? '充值成功' : '提现申请已提交')
    dialogVisible.value = false
    load()
  } finally {
    submitting.value = false
  }
}
</script>

<template>
  <div class="page-container" v-loading="loading">
    <div class="wallet-hero card">
      <div>
        <div class="balance-label">账户余额（元）</div>
        <div class="balance">￥{{ wallet?.balance || '0.00' }}</div>
      </div>
      <div class="hero-actions">
        <el-button type="primary" class="btn-gradient" size="large" round @click="openDialog('recharge')">
          <el-icon><Plus /></el-icon>&nbsp;充值
        </el-button>
        <el-button size="large" round @click="openDialog('withdraw')">
          <el-icon><Minus /></el-icon>&nbsp;提现
        </el-button>
      </div>
    </div>

    <div class="card">
      <h4>余额流水</h4>
      <el-table :data="transactions" stripe>
        <el-table-column label="类型" width="140">
          <template #default="{ row }">{{ TX_TYPE_LABELS[row.type] || row.type }}</template>
        </el-table-column>
        <el-table-column label="金额" width="160">
          <template #default="{ row }">
            <AmountText :amount="row.amount" :direction="row.direction" />
          </template>
        </el-table-column>
        <el-table-column label="交易后余额" width="140">
          <template #default="{ row }">￥{{ row.balance_after }}</template>
        </el-table-column>
        <el-table-column label="关联订单" min-width="180">
          <template #default="{ row }">{{ row.order_no || '—' }}</template>
        </el-table-column>
        <el-table-column label="备注" min-width="140">
          <template #default="{ row }">{{ row.remark || '—' }}</template>
        </el-table-column>
        <el-table-column label="时间" width="180">
          <template #default="{ row }">{{ new Date(row.created_at).toLocaleString() }}</template>
        </el-table-column>
      </el-table>
      <div v-if="total > pageSize" class="pagination">
        <el-pagination v-model:current-page="page" :page-size="pageSize" :total="total" layout="prev, pager, next" background @current-change="load" />
      </div>
    </div>

    <el-dialog v-model="dialogVisible" :title="dialog === 'recharge' ? '余额充值' : '余额提现'" width="420">
      <el-form label-position="top" size="large">
        <el-form-item :label="dialog === 'recharge' ? '充值金额（元）' : '提现金额（元）'">
          <el-input v-model="dialogAmount" type="number" placeholder="0.00">
            <template #prepend>￥</template>
          </el-input>
        </el-form-item>
      </el-form>
      <template #footer>
        <el-button @click="dialogVisible = false">取消</el-button>
        <el-button type="primary" :loading="submitting" @click="onSubmit">确认</el-button>
      </template>
    </el-dialog>
  </div>
</template>

<style scoped>
.card {
  background: #fff;
  border-radius: var(--radius-card);
  box-shadow: var(--shadow-card);
  padding: 24px;
  margin-bottom: 18px;
}
.wallet-hero {
  display: flex;
  justify-content: space-between;
  align-items: center;
  flex-wrap: wrap;
  gap: 16px;
}
.balance-label {
  color: var(--text-secondary);
  font-size: 14px;
}
.balance {
  font-size: 44px;
  font-weight: 800;
  background: var(--brand-gradient);
  -webkit-background-clip: text;
  background-clip: text;
  color: transparent;
}
.hero-actions {
  display: flex;
  gap: 12px;
}
h4 {
  margin: 0 0 16px;
}
.pagination {
  display: flex;
  justify-content: center;
  margin-top: 16px;
}
</style>