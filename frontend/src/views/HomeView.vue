<script setup>
import { onMounted, reactive, ref, watch } from 'vue'
import { useRoute } from 'vue-router'
import { fetchProducts } from '@/api/products'
import CategoryNav from '@/components/CategoryNav.vue'
import ProductCard from '@/components/ProductCard.vue'
import { CONDITIONS } from '@/constants/category'

const route = useRoute()
const loading = ref(false)
const products = ref([])
const total = ref(0)
const filter = reactive({
  keyword: '',
  category: '',
  condition: '',
  price_min: '',
  price_max: '',
  sort: 'publish_time_desc',
  page: 1,
  page_size: 12,
})

async function load() {
  loading.value = true
  try {
    const params = { ...filter }
    for (const k of ['keyword', 'category', 'condition', 'price_min', 'price_max']) {
      if (!params[k]) delete params[k]
    }
    const res = await fetchProducts(params)
    products.value = res.list
    total.value = res.total
  } finally {
    loading.value = false
  }
}

onMounted(() => {
  filter.keyword = route.query.keyword || ''
  load()
})

watch(
  () => route.query.keyword,
  (kw) => {
    filter.keyword = kw || ''
    filter.page = 1
    load()
  }
)

watch(
  () => [filter.category, filter.condition, filter.sort, filter.price_min, filter.price_max],
  () => {
    filter.page = 1
    load()
  }
)

function onCategoryChange() {
  filter.page = 1
  load()
}
</script>

<template>
  <div class="page-container">
    <div class="hero">
      <h1>校园二手好物，安心担保交易</h1>
      <p>付款托管 · 确认放款 · 信用护航</p>
    </div>

    <CategoryNav v-model="filter.category" @update:model-value="onCategoryChange" />

    <div class="filter-bar">
      <el-select v-model="filter.condition" placeholder="全部成色" clearable size="default" style="width: 130px">
        <el-option v-for="c in CONDITIONS" :key="c.value" :label="c.label" :value="c.value" />
      </el-select>
      <el-input v-model="filter.price_min" placeholder="最低价" style="width: 110px" type="number" />
      <span class="divider">—</span>
      <el-input v-model="filter.price_max" placeholder="最高价" style="width: 110px" type="number" />
      <el-button @click="filter.page = 1; load()">筛选</el-button>
      <div class="spacer"></div>
      <el-select v-model="filter.sort" style="width: 150px">
        <el-option label="最新发布" value="publish_time_desc" />
        <el-option label="价格从低到高" value="price_asc" />
        <el-option label="价格从高到低" value="price_desc" />
      </el-select>
    </div>

    <div v-loading="loading" class="grid-area">
      <template v-if="loading && !products.length">
        <div v-for="i in 8" :key="i" class="skeleton-card">
          <el-skeleton animated>
            <template #template>
              <el-skeleton-item variant="image" style="width: 100%; aspect-ratio: 1" />
              <el-skeleton-item variant="text" style="margin-top: 12px" />
              <el-skeleton-item variant="text" style="width: 50%; margin-top: 8px" />
            </template>
          </el-skeleton>
        </div>
      </template>

      <div v-else-if="products.length" class="grid">
        <ProductCard v-for="p in products" :key="p.id" :product="p" />
      </div>

      <el-empty v-else description="暂无符合条件的商品，换个关键词试试～" />

      <div v-if="total > filter.page_size" class="pagination">
        <el-pagination
          v-model:current-page="filter.page"
          :page-size="filter.page_size"
          :total="total"
          layout="prev, pager, next"
          background
          @current-change="load"
        />
      </div>
    </div>
  </div>
</template>

<style scoped>
.hero {
  text-align: center;
  padding: 28px 0 30px;
}
.hero h1 {
  margin: 0;
  font-size: 30px;
  background: var(--brand-gradient);
  -webkit-background-clip: text;
  background-clip: text;
  color: transparent;
}
.hero p {
  color: var(--text-secondary);
  margin-top: 10px;
  letter-spacing: 2px;
}
.filter-bar {
  display: flex;
  align-items: center;
  gap: 10px;
  margin: 18px 0 16px;
  flex-wrap: wrap;
}
.divider {
  color: #c0c4cc;
}
.spacer {
  flex: 1;
}
.grid {
  display: grid;
  grid-template-columns: repeat(auto-fill, minmax(240px, 1fr));
  gap: 18px;
}
.skeleton-card {
  background: #fff;
  border-radius: var(--radius-card);
  padding: 12px;
}
.grid-area {
  min-height: 300px;
}
.pagination {
  display: flex;
  justify-content: center;
  margin-top: 28px;
}
</style>