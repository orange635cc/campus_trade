<script setup>
import { onMounted, ref } from 'vue'
import { ElMessage, ElMessageBox } from 'element-plus'
import { fetchAdminDisputes, arbitrateDispute } from '@/api/admin'
import AmountText from '@/components/AmountText.vue'

const loading = ref(false)
const list = ref([])

const dialog = ref(null)
const form = ref({ result: 'release', responsibility: 'buyer', reason: '' })
const actionLoading = ref(false)

async function load() {
  loading.value = true
  try {
    const res = await fetchAdminDisputes()
    list.value = res.list || []
  } finally {
    loading.value = false
  }
}

onMounted(load)

function openArbitrate(item) {
  dialog.value = item
  form.value = { result: 'release', responsibility: 'buyer', reason: '' }
}

async function onArbitrate() {
  if (!form.value.reason.trim()) {
    ElMessage.warning('仲裁理由必填')
    return
  }
  const item = dialog.value
  const isRelease = form.value.result === 'release'
  await ElMessageBox.confirm(
    `确认仲裁结果：<b style="color:${isRelease ? 'var(--color-income)' : 'var(--color-expense)'}">${isRelease ? '放款给卖家' : '退款给买家'}</b>，金额 <b style="color:var(--color-expense);font-size:20px">￥${item.order_detail.amount}</b>，责任方（<b>${form.value.responsibility === 'buyer' ? '买家' : '卖家'}</b>）信用分 -5？<br/><span style="color:#909399;font-size:12px">该操作将在同一事务内完成资金划转、状态更新与信用扣分</span>`,
    '仲裁最终确认',
    { confirmButtonText: '确认执行', cancelButtonText: '取消', dangerouslyUseHTMLString: true, type: 'warning' }
  )
  actionLoading.value = true
  try {
    await arbitrateDispute(item.order.id, form.value.result, form.value.responsibility, form.value.reason)
    ElMessage.success('仲裁已执行')
    dialog.value = null
    load()
  } finally {
    actionLoading.value = false
  }
}
</script>

<template>
  <div>
    <h2 class="page-title">纠纷仲裁工作台</h2>

    <el-empty v-if="!list.length && !loading" description="当前没有待仲裁的纠纷" />

    <div v-for="item in list" :key="item.order.id" class="card dispute-card">
      <div class="d-head">
        <span class="d-title">订单 {{ item.order.order_no }} · {{ item.order_detail.product_title }}</span>
        <AmountText :amount="item.order_detail.amount" :sign="false" size="large" direction="out" />
      </div>

      <div class="d-grid">
        <div class="party">
          <div class="party-label">买家陈述</div>
          <p>{{ item.statement_buyer || '未提交陈述' }}</p>
        </div>
        <div class="party">
          <div class="party-label">卖家陈述</div>
          <p>{{ item.statement_seller || '未提交陈述' }}</p>
        </div>
      </div>

      <div v-if="item.refund_reason" class="refund-reason">
        退款申请原因：{{ item.refund_reason }}
      </div>

      <div v-if="item.chat_summary && item.chat_summary.length" class="chat-summary">
        <div class="party-label">聊天记录摘要（最近 10 条）</div>
        <div v-for="m in item.chat_summary" :key="m.id" class="chat-line">
          <b>{{ m.sender_id === item.order.product_id ? '用户' + m.sender_id : '用户' + m.sender_id }}：</b>{{ m.content }}
        </div>
      </div>

      <div class="d-actions">
        <el-alert type="warning" :closable="false" show-icon class="frozen-tip">
          托管资金已冻结 <AmountText :amount="item.order_detail.amount" :sign="false" direction="out" />
        </el-alert>
        <el-button type="primary" size="large" class="btn-gradient" @click="openArbitrate(item)">提交仲裁结论</el-button>
      </div>
    </div>

    <el-dialog v-model="dialog" title="提交仲裁结论" width="480">
      <el-form label-position="top">
        <el-form-item label="资金处理">
          <el-radio-group v-model="form.result">
            <el-radio-button value="release">放款给卖家</el-radio-button>
            <el-radio-button value="refund">退款给买家</el-radio-button>
          </el-radio-group>
        </el-form-item>
        <el-form-item label="责任方（信用分 -5）">
          <el-radio-group v-model="form.responsibility">
            <el-radio-button value="buyer">买家</el-radio-button>
            <el-radio-button value="seller">卖家</el-radio-button>
          </el-radio-group>
        </el-form-item>
        <el-form-item label="仲裁理由（必填，将通知双方）">
          <el-input v-model="form.reason" type="textarea" :rows="3" maxlength="300" placeholder="如：买家已收货却恶意发起纠纷" />
        </el-form-item>
      </el-form>
      <template #footer>
        <el-button @click="dialog = null">取消</el-button>
        <el-button type="primary" :loading="actionLoading" @click="onArbitrate">确认仲裁</el-button>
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
  padding: 20px;
  margin-bottom: 18px;
}
.d-head {
  display: flex;
  justify-content: space-between;
  align-items: center;
  margin-bottom: 14px;
}
.d-title {
  font-weight: 700;
  font-size: 16px;
}
.d-grid {
  display: grid;
  grid-template-columns: 1fr 1fr;
  gap: 14px;
}
@media (max-width: 768px) {
  .d-grid {
    grid-template-columns: 1fr;
  }
}
.party {
  background: #f8f9fe;
  border-radius: 10px;
  padding: 12px 14px;
}
.party-label {
  font-size: 12px;
  color: var(--text-secondary);
  font-weight: 600;
  margin-bottom: 6px;
}
.party p {
  margin: 0;
  font-size: 13px;
  white-space: pre-wrap;
}
.refund-reason {
  margin-top: 12px;
  font-size: 13px;
  color: #e6a23c;
}
.chat-summary {
  margin-top: 12px;
  background: #fafafa;
  border-radius: 10px;
  padding: 12px 14px;
}
.chat-line {
  font-size: 13px;
  line-height: 1.8;
}
.d-actions {
  display: flex;
  justify-content: space-between;
  align-items: center;
  margin-top: 16px;
  gap: 14px;
  flex-wrap: wrap;
}
.frozen-tip {
  flex: 1;
}
</style>