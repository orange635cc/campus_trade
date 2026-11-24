<script setup>
import { onMounted, ref } from 'vue'
import { fetchFavorites, removeFavorite } from '@/api/products'
import { ElMessage, ElMessageBox } from 'element-plus'
import ProductCard from '@/components/ProductCard.vue'

const loading = ref(false)
const list = ref([])
const total = ref(0)
const page = ref(1)
const pageSize = 12

async function load() {
  loading.value = true
  try {
    const res = await fetchFavorites({ page: page.value, page_size: pageSize })
    list.value = res.list
    total.value = res.total
  } finally {
    loading.value = false
  }
}

onMounted(load)

async function onRemove(item) {
  await ElMessageBox.confirm(`确定取消收藏「${item.product?.title}」？`, '取消收藏', { type: 'warning' })
  await removeFavorite(item.product.id)
  ElMessage.success('已取消收藏')
  load()
}
</script>

<template>
  <div class="page-container">
    <h2 class="page-title">我的收藏</h2>
    <div v-loading="loading" class="grid-area">
      <div v-if="list.length" class="grid">
        <div v-for="item in list" :key="item.favorite_id" class="fav-cell">
          <ProductCard :product="item.product" />
          <el-button class="remove" link type="danger" size="small" @click="onRemove(item)">
            <el-icon><Delete /></el-icon>&nbsp;取消收藏
          </el-button>
        </div>
      </div>
      <el-empty v-else-if="!loading" description="还没有收藏，去逛逛吧～">
        <router-link to="/"><el-button type="primary" round class="btn-gradient">去逛逛</el-button></router-link>
      </el-empty>
      <div v-if="total > pageSize" class="pagination">
        <el-pagination v-model:current-page="page" :page-size="pageSize" :total="total" layout="prev, pager, next" background @current-change="load" />
      </div>
    </div>
  </div>
</template>

<style scoped>
.page-title {
  margin: 6px 0 20px;
}
.grid {
  display: grid;
  grid-template-columns: repeat(auto-fill, minmax(240px, 1fr));
  gap: 18px;
}
.fav-cell {
  display: flex;
  flex-direction: column;
  gap: 6px;
}
.remove {
  align-self: flex-end;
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