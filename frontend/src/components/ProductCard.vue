<script setup>
import { computed } from 'vue'
import { CONDITION_MAP } from '@/constants/category'
import CreditBadge from './CreditBadge.vue'

const props = defineProps({
  product: { type: Object, required: true },
})

const disabled = computed(() => props.product.status !== 'on_sale')
</script>

<template>
  <router-link :to="`/products/${product.id}`" class="product-card hover-lift" :class="{ disabled }">
    <div class="cover">
      <img v-if="product.cover_url" :src="product.cover_url" :alt="product.title" loading="lazy" />
      <div v-else class="cover-placeholder"><el-icon :size="40"><Picture /></el-icon></div>
      <span v-if="disabled" class="status-mask">{{ product.status_label }}</span>
    </div>
    <div class="body">
      <div class="title">{{ product.title }}</div>
      <div class="row">
        <span class="price">￥{{ product.price }}</span>
        <span class="condition">{{ CONDITION_MAP[product.condition]?.label }}</span>
      </div>
      <div class="row meta">
        <span v-if="product.seller" class="seller">
          {{ product.seller.nickname }}
          <CreditBadge :level="product.seller.credit_level" />
        </span>
        <span class="views"><el-icon><View /></el-icon>{{ product.views || 0 }}</span>
      </div>
    </div>
  </router-link>
</template>

<style scoped>
.product-card {
  display: block;
  background: #fff;
  border-radius: var(--radius-card);
  box-shadow: var(--shadow-card);
  overflow: hidden;
  text-decoration: none;
  color: var(--text-primary);
}
.product-card.disabled {
  filter: grayscale(0.7);
  opacity: 0.75;
}
.cover {
  position: relative;
  aspect-ratio: 1;
  background: #f5f7fa;
}
.cover img {
  width: 100%;
  height: 100%;
  object-fit: cover;
  display: block;
}
.cover-placeholder {
  width: 100%;
  height: 100%;
  display: flex;
  align-items: center;
  justify-content: center;
  color: #dcdfe6;
}
.status-mask {
  position: absolute;
  top: 10px;
  right: 10px;
  background: rgba(0, 0, 0, 0.55);
  color: #fff;
  padding: 2px 10px;
  border-radius: 12px;
  font-size: 12px;
}
.body {
  padding: 12px 14px 14px;
}
.title {
  font-size: 15px;
  font-weight: 600;
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
}
.row {
  display: flex;
  justify-content: space-between;
  align-items: center;
  margin-top: 8px;
}
.price {
  color: var(--color-expense);
  font-size: 18px;
  font-weight: 700;
}
.condition {
  font-size: 12px;
  color: var(--brand-color);
  background: rgba(99, 102, 241, 0.08);
  padding: 1px 8px;
  border-radius: 10px;
}
.meta {
  font-size: 12px;
  color: var(--text-secondary);
}
.seller {
  display: flex;
  align-items: center;
  gap: 6px;
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
}
.views {
  display: flex;
  align-items: center;
  gap: 3px;
}
</style>