<script setup>
import { computed, onMounted, ref } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { ElMessage, ElMessageBox } from 'element-plus'
import { fetchWtbDetail, addWtbResponse, editWtbResponse, acceptWtbResponse, closeWtb } from '@/api/wtb'
import { fetchProducts } from '@/api/products'
import { useUserStore } from '@/stores/user'
import CreditBadge from '@/components/CreditBadge.vue'
import ProductCard from '@/components/ProductCard.vue'
import { WTB_STATUS_LABELS } from '@/constants/category'

const route = useRoute()
const router = useRouter()
const userStore = useUserStore()

const loading = ref(true)
const detail = ref(null)
const myProducts = ref([])
const responseForm = ref({ content: '', product_id: null })
const editingResponse = ref(null)
const submitting = ref(false)

const wtb = computed(() => detail.value?.wtb)
const isOpen = computed(() => wtb.value?.status === 'open')
const isPublisher = computed(() => userStore.user && wtb.value?.publisher?.id === userStore.user.id)
const myResponse = computed(() =>
  detail.value?.responses?.find((r) => r.responder?.id === userStore.user?.id)
)

async function load() {
  loading.value = true
  try {
    detail.value = await fetchWtbDetail(route.params.id)
    if (userStore.isLoggedIn && myResponse.value) {
      responseForm.value.content = myResponse.value.content
      responseForm.value.product_id = myResponse.value.product?.id || null
    }
  } finally {
    loading.value = false
  }
}

async function loadMyProducts() {
  if (!userStore.isLoggedIn) return
  const res = await fetchProducts({ page: 1, page_size: 50 })
  const mine = res.list.filter((p) => p.seller?.id === userStore.user?.id)
  myProducts.value = mine
}

onMounted(() => {
  load()
  loadMyProducts()
})

async function onSubmitResponse() {
  if (!userStore.isLoggedIn) {
    ElMessage.warning('请先登录')
    router.push(`/login?redirect=${route.fullPath}`)
    return
  }
  if (!responseForm.value.content.trim()) {
    ElMessage.warning('请填写响应内容')
    return
  }
  submitting.value = true
  try {
    if (editingResponse.value) {
      await editWtbResponse(editingResponse.value.id, {
        content: responseForm.value.content,
        product_id: responseForm.value.product_id,
      })
      ElMessage.success('响应已更新')
    } else {
      await addWtbResponse(wtb.value.id, {
        content: responseForm.value.content,
        product_id: responseForm.value.product_id,
      })
      ElMessage.success('响应已提交')
    }
    editingResponse.value = null
    responseForm.value = { content: '', product_id: null }
    load()
  } finally {
    submitting.value = false
  }
}

async function onAccept(resp) {
  await ElMessageBox.confirm(
    `确认采纳该响应？采纳后求购将标记为「已满足」，双方将收到通知。`,
    '采纳响应',
    { confirmButtonText: '确认采纳', cancelButtonText: '取消', type: 'info' }
  )
  await acceptWtbResponse(resp.id)
  ElMessage.success('已采纳该响应')
  load()
}

async function onClose() {
  await ElMessageBox.confirm('关闭后不可再接收新响应，确认关闭该求购？', '关闭求购', { type: 'warning' })
  await closeWtb(wtb.value.id)
  ElMessage.success('求购已关闭')
  load()
}
</script>

<template>
  <div class="page-container" v-loading="loading">
    <template v-if="wtb">
      <div class="card head-card">
        <div class="head-top">
          <el-tag :type="wtb.status === 'open' ? 'success' : wtb.status === 'satisfied' ? 'primary' : 'info'" effect="dark">
            {{ WTB_STATUS_LABELS[wtb.status] }}
          </el-tag>
          <el-tag type="info">{{ wtb.category_label }}</el-tag>
          <span v-if="wtb.budget_min || wtb.budget_max" class="budget">
            预算 ￥{{ wtb.budget_min || '0' }} ~ ￥{{ wtb.budget_max || '不限' }}
          </span>
          <span class="spacer"></span>
          <el-button v-if="isPublisher && isOpen" type="warning" plain size="small" @click="onClose">关闭求购</el-button>
        </div>
        <h2>{{ wtb.title }}</h2>
        <p class="desc">{{ wtb.description || '暂无描述' }}</p>
        <div class="publisher-row">
          <el-avatar :size="34" :src="wtb.publisher?.avatar || undefined">{{ wtb.publisher?.nickname?.slice(0, 1) }}</el-avatar>
          <span>{{ wtb.publisher?.nickname }}</span>
          <CreditBadge :level="wtb.publisher?.credit_level" />
          <span class="time">发布于 {{ new Date(wtb.created_at).toLocaleString() }} · {{ wtb.response_count }} 条响应</span>
        </div>
      </div>

      <div v-if="userStore.isLoggedIn && !isPublisher" class="card respond-card">
        <h4>{{ myResponse ? '编辑我的响应' : '提交响应' }}</h4>
        <el-alert v-if="!isOpen" type="info" :closable="false" title="该求购已结束，无法提交新响应" show-icon />
        <template v-else>
          <el-input
            v-model="responseForm.content"
            type="textarea"
            :rows="3"
            maxlength="300"
            show-word-limit
            placeholder="描述你能提供的物品（≤300 字）"
          />
          <div class="attach-row">
            <el-select v-model="responseForm.product_id" clearable placeholder="附带我的一件在售商品（选填）" style="width: 320px">
              <el-option v-for="p in myProducts" :key="p.id" :label="`${p.title}（￥${p.price}）`" :value="p.id" />
            </el-select>
            <el-button type="primary" class="btn-gradient" :loading="submitting" @click="onSubmitResponse">
              {{ myResponse ? '更新响应' : '提交响应' }}
            </el-button>
          </div>
        </template>
      </div>

      <div class="card">
        <h4>全部响应（{{ detail.responses.length }}）</h4>
        <div v-if="!detail.responses.length" class="no-resp">还没有响应，来做第一个响应的人吧～</div>
        <div v-for="resp in detail.responses" :key="resp.id" class="resp-item" :class="{ accepted: resp.is_accepted }">
          <div class="resp-head">
            <el-avatar :size="34" :src="resp.responder?.avatar || undefined">{{ resp.responder?.nickname?.slice(0, 1) }}</el-avatar>
            <span class="resp-name">{{ resp.responder?.nickname }}</span>
            <CreditBadge :level="resp.responder?.credit_level" />
            <el-tag v-if="resp.is_accepted" type="success" size="small" effect="dark">已采纳</el-tag>
            <span class="spacer"></span>
            <el-button
              v-if="isPublisher && isOpen && !resp.is_accepted"
              type="primary"
              size="small"
              round
              @click="onAccept(resp)"
            >
              采纳
            </el-button>
          </div>
          <p class="resp-content">{{ resp.content }}</p>
          <div v-if="resp.product" class="resp-product">
            <ProductCard :product="resp.product" class="resp-product-card" />
          </div>
          <div class="resp-time">{{ new Date(resp.created_at).toLocaleString() }}</div>
        </div>
      </div>
    </template>
    <el-empty v-else-if="!loading" description="求购信息不存在" />
  </div>
</template>

<style scoped>
.card {
  background: #fff;
  border-radius: var(--radius-card);
  box-shadow: var(--shadow-card);
  padding: 22px;
  margin-bottom: 16px;
}
.head-top {
  display: flex;
  align-items: center;
  gap: 10px;
  flex-wrap: wrap;
}
.spacer {
  flex: 1;
}
.budget {
  color: var(--color-expense);
  font-weight: 600;
}
h2 {
  margin: 14px 0 8px;
}
.desc {
  color: var(--text-secondary);
  margin: 0 0 14px;
  white-space: pre-wrap;
}
.publisher-row {
  display: flex;
  align-items: center;
  gap: 10px;
  flex-wrap: wrap;
}
.time {
  color: #c0c4cc;
  font-size: 12px;
}
h4 {
  margin: 0 0 14px;
}
.attach-row {
  display: flex;
  gap: 12px;
  margin-top: 12px;
  flex-wrap: wrap;
}
.no-resp {
  color: var(--text-secondary);
  text-align: center;
  padding: 30px 0;
}
.resp-item {
  border: 1px solid #f0f0f5;
  border-radius: 12px;
  padding: 16px;
  margin-bottom: 14px;
  transition: var(--transition-base);
}
.resp-item:hover {
  border-color: rgba(99, 102, 241, 0.3);
}
.resp-item.accepted {
  background: #f0fdf4;
  border-color: rgba(103, 194, 58, 0.4);
}
.resp-head {
  display: flex;
  align-items: center;
  gap: 8px;
  flex-wrap: wrap;
}
.resp-name {
  font-weight: 600;
}
.resp-content {
  margin: 12px 0 0;
  white-space: pre-wrap;
}
.resp-product {
  margin-top: 12px;
  max-width: 240px;
}
.resp-time {
  color: #c0c4cc;
  font-size: 12px;
  margin-top: 10px;
}
</style>