<script setup>
import { computed, onMounted, ref } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { ElMessage, ElMessageBox } from 'element-plus'
import { fetchProductDetail, reportProductView, addFavorite, removeFavorite, offShelfProduct, deleteProduct } from '@/api/products'
import { createOrder } from '@/api/orders'
import { createConversation } from '@/api/chat'
import { useUserStore } from '@/stores/user'
import CreditBadge from '@/components/CreditBadge.vue'
import { CATEGORY_MAP, CONDITION_MAP } from '@/constants/category'

const route = useRoute()
const router = useRouter()
const userStore = useUserStore()

const loading = ref(true)
const product = ref(null)
const favLoading = ref(false)
const buying = ref(false)
const manageLoading = ref(false)
const activeImage = ref(0)

const isOnSale = computed(() => product.value?.status === 'on_sale')
const isMine = computed(() => userStore.user && product.value?.seller?.id === userStore.user.id)

async function load() {
  loading.value = true
  try {
    product.value = await fetchProductDetail(route.params.id)
    reportProductView(route.params.id).catch(() => {})
  } finally {
    loading.value = false
  }
}

onMounted(load)

async function toggleFavorite() {
  if (!userStore.isLoggedIn) {
    ElMessage.warning('请先登录')
    router.push(`/login?redirect=${route.fullPath}`)
    return
  }
  favLoading.value = true
  try {
    if (product.value.favorited) {
      await removeFavorite(product.value.id)
      product.value.favorited = false
      ElMessage.success('已取消收藏')
    } else {
      await addFavorite(product.value.id)
      product.value.favorited = true
      ElMessage.success('收藏成功')
    }
  } finally {
    favLoading.value = false
  }
}

async function contactSeller() {
  if (!userStore.isLoggedIn) {
    ElMessage.warning('请先登录')
    router.push(`/login?redirect=${route.fullPath}`)
    return
  }
  if (isMine.value) {
    ElMessage.info('这是您自己的商品')
    return
  }
  const res = await createConversation(product.value.seller.id, product.value.id)
  router.push(`/chat?cid=${res.conversation_id}`)
}

async function onOffShelf() {
  await ElMessageBox.confirm(
    `下架后「${product.value.title}」将不再对外展示，可随时联系管理员恢复或直接删除。`,
    '下架商品',
    { confirmButtonText: '确认下架', cancelButtonText: '取消', type: 'warning' }
  )
  manageLoading.value = true
  try {
    await offShelfProduct(product.value.id)
    ElMessage.success('商品已下架')
    await load()
  } finally {
    manageLoading.value = false
  }
}

async function onDelete() {
  await ElMessageBox.confirm(
    `删除后「${product.value.title}」的<b style="color:var(--color-expense)">全部数据（含图片）将被永久清除，不可恢复</b>。已产生的订单记录不受影响。`,
    '删除商品',
    { confirmButtonText: '永久删除', cancelButtonText: '再想想', type: 'warning', dangerouslyUseHTMLString: true }
  )
  manageLoading.value = true
  try {
    await deleteProduct(product.value.id)
    ElMessage.success('商品已删除')
    router.push('/')
  } finally {
    manageLoading.value = false
  }
}

async function buy() {
  if (!userStore.isLoggedIn) {
    ElMessage.warning('请先登录')
    router.push(`/login?redirect=${route.fullPath}`)
    return
  }
  if (isMine.value) {
    ElMessage.error('不能购买自己发布的商品')
    return
  }
  await ElMessageBox.confirm(
    `确认以 ￥${product.value.price} 购买「${product.value.title}」？下单后 24 小时内需完成付款。`,
    '确认购买',
    {
      confirmButtonText: '确认下单',
      cancelButtonText: '再想想',
      type: 'info',
      dangerouslyUseHTMLString: true,
      message: `确认以 <span style="color:var(--color-expense);font-size:22px;font-weight:700">￥${product.value.price}</span> 购买「${product.value.title}」？<br/><span style="color:#909399;font-size:12px">资金将由平台托管，确认收货后放款给卖家</span>`,
    }
  )
  buying.value = true
  try {
    const res = await createOrder(product.value.id)
    ElMessage.success('下单成功，请在 24 小时内完成付款')
    router.push(`/orders/${res.order_id}`)
  } finally {
    buying.value = false
  }
}
</script>

<template>
  <div class="page-container" v-loading="loading">
    <template v-if="product">
      <div v-if="!isOnSale" class="status-banner" :class="product.status">
        {{ product.status === 'sold' ? '该商品已售出' : '该商品已下架' }}，仅供浏览
      </div>

      <div class="detail-layout">
        <div class="gallery card">
          <el-carousel
            v-if="product.images && product.images.length"
            :autoplay="false"
            arrow="always"
            indicator-position="none"
            height="420px"
            @change="(i) => (activeImage = i)"
          >
            <el-carousel-item v-for="(img, i) in product.images" :key="i">
              <img :src="img" class="carousel-img" />
            </el-carousel-item>
          </el-carousel>
          <div v-else class="no-image">
            <el-icon :size="80" color="#dcdfe6"><Picture /></el-icon>
          </div>
          <div class="thumbs">
            <img
              v-for="(img, i) in product.images"
              :key="i"
              :src="img"
              :class="{ active: activeImage === i }"
              @click="activeImage = i"
            />
          </div>
        </div>

        <div class="info card">
          <h1 class="title">{{ product.title }}</h1>
          <div class="price-row">
            <span class="price">￥{{ product.price }}</span>
            <el-tag size="small">{{ CONDITION_MAP[product.condition]?.label }}</el-tag>
            <el-tag size="small" type="info">{{ CATEGORY_MAP[product.category]?.label }}</el-tag>
          </div>
          <div class="meta-row">
            <span><el-icon><View /></el-icon> {{ product.views }} 次浏览</span>
            <span>发布于 {{ new Date(product.created_at).toLocaleDateString() }}</span>
          </div>

          <div class="seller-box">
            <el-avatar :size="42" :src="product.seller?.avatar || undefined">
              {{ product.seller?.nickname?.slice(0, 1) }}
            </el-avatar>
            <div class="seller-info">
              <div class="seller-name">{{ product.seller?.nickname }}</div>
              <CreditBadge :level="product.seller?.credit_level" :score="product.seller?.credit_score" />
            </div>
          </div>

          <div class="actions">
            <el-button
              v-if="isOnSale && !isMine"
              type="primary"
              size="large"
              class="btn-gradient buy-btn press-scale"
              :loading="buying"
              @click="buy"
            >
              立即购买（担保交易）
            </el-button>
            <el-button size="large" @click="contactSeller" :disabled="!isOnSale && !isMine">
              <el-icon><ChatDotRound /></el-icon>&nbsp;联系卖家
            </el-button>
            <el-button
              size="large"
              circle
              class="press-scale"
              :loading="favLoading"
              :type="product.favorited ? 'danger' : 'default'"
              @click="toggleFavorite"
            >
              <el-icon><StarFilled v-if="product.favorited" /><Star v-else /></el-icon>
            </el-button>
          </div>

          <div v-if="isMine" class="manage-box">
            <div class="manage-label">卖家管理</div>
            <div class="manage-actions">
              <el-button
                v-if="isOnSale"
                :loading="manageLoading"
                round
                @click="onOffShelf"
              >
                <el-icon><SoldOut /></el-icon>&nbsp;下架商品
              </el-button>
              <el-button
                v-if="isOnSale || product.status === 'off_shelf'"
                type="danger"
                plain
                round
                :loading="manageLoading"
                @click="onDelete"
              >
                <el-icon><Delete /></el-icon>&nbsp;删除商品
              </el-button>
              <span v-if="product.status === 'off_shelf'" class="off-shelf-tip">商品已下架，仅自己可见</span>
            </div>
          </div>

          <el-alert
            v-if="userStore.isLoggedIn && !isMine"
            class="escrow-tip"
            type="info"
            :closable="false"
            show-icon
            title="担保交易保障：付款后资金由平台托管，确认收货后才会放款给卖家"
          />
        </div>
      </div>

      <div class="desc card">
        <h3>商品描述</h3>
        <p class="desc-text">{{ product.description || '卖家未填写描述' }}</p>
      </div>
    </template>
    <el-empty v-else-if="!loading" description="商品不存在或已删除" />
  </div>
</template>

<style scoped>
.status-banner {
  padding: 12px 18px;
  border-radius: var(--radius-card);
  margin-bottom: 16px;
  color: #fff;
  font-weight: 600;
}
.status-banner.sold {
  background: linear-gradient(135deg, #909399, #6b7280);
}
.status-banner.off_shelf {
  background: linear-gradient(135deg, #f56c6c, #e6a23c);
}
.card {
  background: #fff;
  border-radius: var(--radius-card);
  box-shadow: var(--shadow-card);
  padding: 20px;
}
.detail-layout {
  display: grid;
  grid-template-columns: minmax(0, 1fr) 400px;
  gap: 20px;
}
@media (max-width: 900px) {
  .detail-layout {
    grid-template-columns: 1fr;
  }
}
.carousel-img {
  width: 100%;
  height: 420px;
  object-fit: contain;
  background: #fafafa;
  border-radius: 10px;
}
.no-image {
  height: 420px;
  display: flex;
  align-items: center;
  justify-content: center;
}
.thumbs {
  display: flex;
  gap: 10px;
  margin-top: 14px;
  overflow-x: auto;
}
.thumbs img {
  width: 70px;
  height: 70px;
  object-fit: cover;
  border-radius: 8px;
  cursor: pointer;
  border: 2px solid transparent;
  transition: var(--transition-base);
}
.thumbs img.active {
  border-color: var(--brand-color);
}
.title {
  margin: 0 0 14px;
  font-size: 22px;
}
.price-row {
  display: flex;
  align-items: center;
  gap: 10px;
}
.price {
  color: var(--color-expense);
  font-size: 32px;
  font-weight: 700;
}
.meta-row {
  display: flex;
  gap: 18px;
  color: var(--text-secondary);
  font-size: 13px;
  margin: 14px 0;
  padding-bottom: 14px;
  border-bottom: 1px solid #f5f5f7;
}
.meta-row span {
  display: flex;
  align-items: center;
  gap: 4px;
}
.seller-box {
  display: flex;
  align-items: center;
  gap: 12px;
  background: #f8f9fe;
  padding: 12px 14px;
  border-radius: 10px;
}
.seller-name {
  font-weight: 600;
  margin-bottom: 4px;
}
.actions {
  display: flex;
  gap: 12px;
  margin-top: 22px;
  flex-wrap: wrap;
}
.buy-btn {
  flex: 1;
  min-width: 200px;
}
.escrow-tip {
  margin-top: 18px;
}
.manage-box {
  margin-top: 18px;
  padding: 14px;
  background: #f8f9fe;
  border-radius: 10px;
}
.manage-label {
  font-size: 12px;
  color: var(--text-secondary);
  font-weight: 600;
  margin-bottom: 10px;
}
.manage-actions {
  display: flex;
  align-items: center;
  gap: 10px;
  flex-wrap: wrap;
}
.off-shelf-tip {
  font-size: 12px;
  color: #e6a23c;
}
.desc {
  margin-top: 20px;
}
.desc h3 {
  margin: 0 0 12px;
}
.desc-text {
  white-space: pre-wrap;
  color: var(--text-secondary);
  line-height: 1.8;
  margin: 0;
}
</style>