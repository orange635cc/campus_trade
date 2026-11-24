<script setup>
import { computed, onMounted, ref } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { ElMessage, ElMessageBox } from 'element-plus'
import {
  fetchOrderDetail, payOrder, shipOrder, confirmOrder, cancelOrder,
  requestRefund, respondRefund, openDispute, reviewOrder, deleteOrder,
} from '@/api/orders'
import { useUserStore } from '@/stores/user'
import OrderTimeline from '@/components/OrderTimeline.vue'
import AmountText from '@/components/AmountText.vue'
import CreditBadge from '@/components/CreditBadge.vue'
import { ORDER_STATUS_MAP } from '@/constants/category'
import { useCountdown } from '@/composables/useCountdown'

const route = useRoute()
const router = useRouter()
const userStore = useUserStore()

const loading = ref(true)
const order = ref(null)
const actionLoading = ref(false)
const reviewDialog = ref(false)
const reviewForm = ref({ rating: 'good', comment: '' })
const disputeDialog = ref(false)
const disputeStatement = ref('')
const refundDialog = ref(false)
const refundReason = ref('')

const statusMeta = computed(() => ORDER_STATUS_MAP[order.value?.status] || {})
const isBuyer = computed(() => order.value?.role === 'buyer')
const paymentDeadline = computed(() => order.value?.payment_deadline)
const confirmDeadline = computed(() => order.value?.confirm_deadline)
const payCountdown = useCountdown(paymentDeadline)
const confirmCountdown = useCountdown(confirmDeadline)

async function load() {
  loading.value = true
  try {
    order.value = await fetchOrderDetail(route.params.id)
  } finally {
    loading.value = false
  }
}

onMounted(load)

async function act(fn, successMsg) {
  actionLoading.value = true
  try {
    await fn()
    if (successMsg) ElMessage.success(successMsg)
    await load()
    userStore.fetchMe()
  } finally {
    actionLoading.value = false
  }
}

async function onPay() {
  await ElMessageBox.confirm(
    `确认付款 <span style="color:var(--color-expense);font-size:22px;font-weight:700">￥${order.value.amount}</span> ？<br/><span style="color:#909399;font-size:12px">付款后资金由平台托管，确认收货后放款给卖家</span>`,
    '确认付款',
    { confirmButtonText: '确认付款', cancelButtonText: '取消', dangerouslyUseHTMLString: true }
  )
  act(() => payOrder(order.value.id), '付款成功，资金已托管')
}

async function onShip() {
  await ElMessageBox.confirm('确认已将商品交付给买家？发货后买家有 7 天确认收货期。', '确认发货', { type: 'info' })
  act(() => shipOrder(order.value.id), '发货成功')
}

async function onConfirm() {
  await ElMessageBox.confirm(
    `确认收货后，货款 <span style="color:var(--color-income);font-size:22px;font-weight:700">￥${order.value.amount}</span> 将立即放款给卖家`,
    '确认收货',
    { confirmButtonText: '确认收货', cancelButtonText: '再等等', dangerouslyUseHTMLString: true }
  )
  act(() => confirmOrder(order.value.id), '交易完成！')
}

async function onCancel() {
  await ElMessageBox.confirm('确定取消该订单？取消后商品将恢复在售。', '取消订单', { type: 'warning' })
  act(() => cancelOrder(order.value.id), '订单已取消')
}

function showRefund() {
  refundReason.value = ''
  refundDialog.value = true
}

async function onSubmitRefund() {
  if (!refundReason.value.trim()) {
    ElMessage.warning('请填写退款原因')
    return
  }
  refundDialog.value = false
  act(() => requestRefund(order.value.id, refundReason.value), '退款申请已提交')
}

async function onRespondRefund(agree) {
  await ElMessageBox.confirm(
    agree ? '同意退款后，托管资金将退回买家余额，商品恢复在售。' : '拒绝退款后，买家仍可发起纠纷由平台仲裁。',
    agree ? '同意退款' : '拒绝退款',
    { type: 'warning' }
  )
  act(() => respondRefund(order.value.id, agree), '处理成功')
}

function showDispute() {
  disputeStatement.value = ''
  disputeDialog.value = true
}

async function onSubmitDispute() {
  if (!disputeStatement.value.trim()) {
    ElMessage.warning('请填写纠纷陈述')
    return
  }
  disputeDialog.value = false
  act(() => openDispute(order.value.id, disputeStatement.value), '纠纷已提交，资金已冻结')
}

async function onSubmitReview() {
  if (!reviewForm.value.comment.trim() && reviewForm.value.rating === 'bad') {
    ElMessage.warning('差评请填写具体原因')
    return
  }
  reviewDialog.value = false
  act(() => reviewOrder(order.value.id, reviewForm.value.rating, reviewForm.value.comment), '评价成功')
}

async function onDelete() {
  try {
    await ElMessageBox.confirm(
      '删除后该订单将不再显示在您的订单列表中，但资金流水、信用记录与双方评价仍会保留。',
      '删除订单记录',
      { type: 'warning', confirmButtonText: '删除', cancelButtonText: '取消' }
    )
  } catch {
    return
  }
  await deleteOrder(order.value.id)
  ElMessage.success('订单记录已删除')
  router.replace('/orders')
}

function contactPeer() {
  const peer = isBuyer.value ? order.value.seller : order.value.buyer
  import('@/api/chat').then(({ createConversation }) => {
    createConversation(peer.id, order.value.product_id).then((res) => {
      router.push(`/chat?cid=${res.conversation_id}`)
    })
  })
}
</script>

<template>
  <div class="page-container" v-loading="loading">
    <template v-if="order">
      <div class="head card">
        <div class="head-left">
          <div class="order-no">订单号 {{ order.order_no }}</div>
          <el-tag :type="statusMeta.type" effect="dark">{{ statusMeta.label }}</el-tag>
          <el-tag v-if="order.dispute_frozen" type="danger" effect="plain" size="small">资金冻结中</el-tag>
        </div>
        <div class="amount-block">
          <div class="amount-label">{{ isBuyer ? '需付款' : '订单金额' }}</div>
          <AmountText :amount="order.amount" :sign="false" size="large" direction="out" />
        </div>
      </div>

      <div class="card timeline-card">
        <OrderTimeline :order="order" />
        <div v-if="order.status === 'pending_payment'" class="countdown-tip">
          <el-alert type="warning" :closable="false" show-icon>
            剩余付款时间：<b style="color: var(--color-expense)">{{ payCountdown.text.value }}</b>，超时订单将自动取消
          </el-alert>
        </div>
        <div v-if="order.status === 'awaiting_confirm' && !order.dispute_frozen" class="countdown-tip">
          <el-alert type="info" :closable="false" show-icon>
            剩余确认收货时间：<b>{{ confirmCountdown.text.value }}</b>，超时将自动确认并放款
          </el-alert>
        </div>
      </div>

      <div class="grid-two">
        <div class="card">
          <h4>商品信息</h4>
          <div class="product-row" @click="router.push(`/products/${order.product.id}`)">
            <div class="p-thumb">
              <img v-if="order.product?.cover_url" :src="order.product.cover_url" />
              <el-icon v-else :size="26" color="#dcdfe6"><Picture /></el-icon>
            </div>
            <div class="p-info">
              <div class="p-title">{{ order.product?.title }}</div>
              <div class="p-meta">{{ order.product?.condition_label }} · {{ order.product?.category_label }}</div>
            </div>
          </div>
          <el-divider />
          <h4>{{ isBuyer ? '卖家' : '买家' }}</h4>
          <div class="peer-row">
            <el-avatar :size="38" :src="(isBuyer ? order.seller : order.buyer)?.avatar || undefined">
              {{ (isBuyer ? order.seller : order.buyer)?.nickname?.slice(0, 1) }}
            </el-avatar>
            <div>
              <div class="peer-name">{{ (isBuyer ? order.seller : order.buyer)?.nickname }}</div>
              <CreditBadge :level="(isBuyer ? order.seller : order.buyer)?.credit_level" />
            </div>
            <el-button size="small" round @click="contactPeer">
              <el-icon><ChatDotRound /></el-icon>&nbsp;联系对方
            </el-button>
          </div>
        </div>

        <div class="card">
          <h4>操作</h4>
          <div class="actions">
            <template v-if="order.status === 'pending_payment' && isBuyer">
              <el-button type="primary" class="btn-gradient" :loading="actionLoading" @click="onPay">付款托管 ￥{{ order.amount }}</el-button>
              <el-button :loading="actionLoading" @click="onCancel">取消订单</el-button>
            </template>
            <template v-if="order.status === 'escrowed' && !isBuyer">
              <el-button type="primary" class="btn-gradient" :loading="actionLoading" @click="onShip">确认发货</el-button>
            </template>
            <template v-if="order.status === 'escrowed' && isBuyer">
              <el-button :loading="actionLoading" @click="showRefund">申请退款</el-button>
            </template>
            <template v-if="order.status === 'refunding' && !isBuyer">
              <el-button type="success" :loading="actionLoading" @click="onRespondRefund(true)">同意退款</el-button>
              <el-button type="warning" :loading="actionLoading" @click="onRespondRefund(false)">拒绝退款</el-button>
            </template>
            <template v-if="order.status === 'awaiting_confirm' && isBuyer && !order.dispute_frozen">
              <el-button type="success" :loading="actionLoading" @click="onConfirm">确认收货并放款</el-button>
            </template>
            <template v-if="['escrowed', 'awaiting_confirm', 'refunding'].includes(order.status)">
              <el-button type="danger" plain :loading="actionLoading" @click="showDispute">发起纠纷</el-button>
            </template>
            <template v-if="order.status === 'completed' && !order.my_review">
              <el-button type="primary" round @click="reviewDialog = true">评价本次交易</el-button>
            </template>
            <template v-if="order.can_delete">
              <el-button type="danger" plain :loading="actionLoading" @click="onDelete">
                <el-icon><Delete /></el-icon>&nbsp;删除订单记录
              </el-button>
            </template>
          </div>

          <el-divider />
          <h4>双方评价</h4>
          <div class="reviews">
            <div class="review-item">
              <div class="review-label">{{ isBuyer ? '我的评价' : '买家评价' }}</div>
              <template v-if="order.my_review">
                <el-tag :type="order.my_review.rating === 'good' ? 'success' : order.my_review.rating === 'bad' ? 'danger' : 'info'" size="small">
                  {{ { good: '好评', neutral: '中评', bad: '差评' }[order.my_review.rating] }}
                </el-tag>
                <span class="review-comment">{{ order.my_review.comment || '未填写评语' }}</span>
              </template>
              <span v-else class="no-review">未评价</span>
            </div>
            <div class="review-item">
              <div class="review-label">{{ isBuyer ? '卖家评价' : '我的评价' }}</div>
              <template v-if="order.peer_review">
                <el-tag :type="order.peer_review.rating === 'good' ? 'success' : order.peer_review.rating === 'bad' ? 'danger' : 'info'" size="small">
                  {{ { good: '好评', neutral: '中评', bad: '差评' }[order.peer_review.rating] }}
                </el-tag>
                <span class="review-comment">{{ order.peer_review.comment || '未填写评语' }}</span>
              </template>
              <span v-else class="no-review">未评价</span>
            </div>
          </div>
        </div>
      </div>
    </template>

    <el-dialog v-model="refundDialog" title="申请退款" width="420">
      <el-input v-model="refundReason" type="textarea" :rows="3" maxlength="300" show-word-limit placeholder="请填写退款原因（必填）" />
      <template #footer>
        <el-button @click="refundDialog = false">取消</el-button>
        <el-button type="primary" @click="onSubmitRefund">提交申请</el-button>
      </template>
    </el-dialog>

    <el-dialog v-model="disputeDialog" title="发起纠纷" width="480">
      <el-alert type="warning" :closable="false" show-icon title="发起纠纷后资金将被冻结、倒计时暂停，由平台管理员仲裁" class="mb-12" />
      <el-input v-model="disputeStatement" type="textarea" :rows="4" maxlength="500" show-word-limit placeholder="请详细描述纠纷情况（≤500 字）" />
      <template #footer>
        <el-button @click="disputeDialog = false">取消</el-button>
        <el-button type="danger" @click="onSubmitDispute">提交纠纷</el-button>
      </template>
    </el-dialog>

    <el-dialog v-model="reviewDialog" title="评价本次交易" width="440">
      <el-form label-position="top">
        <el-form-item label="评级">
          <el-radio-group v-model="reviewForm.rating">
            <el-radio-button value="good">好评 +1</el-radio-button>
            <el-radio-button value="neutral">中评</el-radio-button>
            <el-radio-button value="bad">差评 -2</el-radio-button>
          </el-radio-group>
        </el-form-item>
        <el-form-item label="评语（提交后不可修改）">
          <el-input v-model="reviewForm.comment" type="textarea" :rows="3" maxlength="200" show-word-limit placeholder="说说本次交易体验（≤200 字）" />
        </el-form-item>
      </el-form>
      <template #footer>
        <el-button @click="reviewDialog = false">取消</el-button>
        <el-button type="primary" @click="onSubmitReview">提交评价</el-button>
      </template>
    </el-dialog>
  </div>
</template>

<style scoped>
.card {
  background: #fff;
  border-radius: var(--radius-card);
  box-shadow: var(--shadow-card);
  padding: 20px;
  margin-bottom: 16px;
}
.head {
  display: flex;
  justify-content: space-between;
  align-items: center;
}
.head-left {
  display: flex;
  align-items: center;
  gap: 12px;
  flex-wrap: wrap;
}
.order-no {
  color: var(--text-secondary);
  font-size: 13px;
}
.amount-block {
  text-align: right;
}
.amount-label {
  font-size: 12px;
  color: var(--text-secondary);
  margin-bottom: 2px;
}
.timeline-card {
  padding-top: 26px;
}
.countdown-tip {
  margin-top: 16px;
}
.grid-two {
  display: grid;
  grid-template-columns: 1fr 1fr;
  gap: 16px;
}
@media (max-width: 860px) {
  .grid-two {
    grid-template-columns: 1fr;
  }
}
h4 {
  margin: 0 0 14px;
}
.product-row {
  display: flex;
  gap: 12px;
  align-items: center;
  cursor: pointer;
  border-radius: 10px;
  padding: 8px;
  transition: var(--transition-base);
}
.product-row:hover {
  background: #f8f9fe;
}
.p-thumb {
  width: 64px;
  height: 64px;
  border-radius: 8px;
  background: #f5f7fa;
  overflow: hidden;
  display: flex;
  align-items: center;
  justify-content: center;
  flex-shrink: 0;
}
.p-thumb img {
  width: 100%;
  height: 100%;
  object-fit: cover;
}
.p-title {
  font-weight: 600;
}
.p-meta {
  font-size: 12px;
  color: var(--text-secondary);
  margin-top: 4px;
}
.peer-row {
  display: flex;
  align-items: center;
  gap: 12px;
}
.peer-name {
  font-weight: 600;
  margin-bottom: 4px;
}
.peer-row .el-button {
  margin-left: auto;
}
.actions {
  display: flex;
  flex-wrap: wrap;
  gap: 10px;
}
.reviews {
  display: flex;
  flex-direction: column;
  gap: 10px;
}
.review-item {
  display: flex;
  align-items: center;
  gap: 8px;
  flex-wrap: wrap;
}
.review-label {
  font-size: 13px;
  color: var(--text-secondary);
  min-width: 70px;
}
.review-comment {
  font-size: 13px;
}
.no-review {
  color: #c0c4cc;
  font-size: 13px;
}
.mb-12 {
  margin-bottom: 12px;
}
</style>