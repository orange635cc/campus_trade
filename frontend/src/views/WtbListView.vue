<script setup>
import { onMounted, reactive, ref, watch } from 'vue'
import { useRouter } from 'vue-router'
import { ElMessage } from 'element-plus'
import { fetchWtbList, publishWtb } from '@/api/wtb'
import { useUserStore } from '@/stores/user'
import CreditBadge from '@/components/CreditBadge.vue'
import CategoryNav from '@/components/CategoryNav.vue'
import { CATEGORIES, WTB_STATUS_LABELS } from '@/constants/category'
import { markRaw } from 'vue'
import { Monitor, Reading, Box, Suitcase, Basketball, MagicStick, Microphone, More } from '@element-plus/icons-vue'

const router = useRouter()
const userStore = useUserStore()

const ICONS = {
  digital: markRaw(Monitor), books: markRaw(Reading), daily: markRaw(Box),
  apparel: markRaw(Suitcase), sports: markRaw(Basketball), beauty: markRaw(MagicStick),
  instruments: markRaw(Microphone), other: markRaw(More),
}

const loading = ref(false)
const list = ref([])
const total = ref(0)
const filter = reactive({ keyword: '', category: '', page: 1, page_size: 12 })

const publishVisible = ref(false)
const publishing = ref(false)
const publishForm = reactive({
  title: '', description: '', category: '',
  budget_min: '', budget_max: '',
})

async function load() {
  loading.value = true
  try {
    const params = { ...filter }
    if (!params.keyword) delete params.keyword
    if (!params.category) delete params.category
    const res = await fetchWtbList(params)
    list.value = res.list
    total.value = res.total
  } finally {
    loading.value = false
  }
}

onMounted(load)
watch(() => filter.category, () => {
  filter.page = 1
  load()
})

async function onPublish() {
  if (!userStore.isLoggedIn) {
    ElMessage.warning('请先登录')
    router.push('/login')
    return
  }
  if (!publishForm.title.trim() || publishForm.title.length > 30) {
    ElMessage.warning('求购标题必填且不超过 30 字')
    return
  }
  if (!publishForm.category) {
    ElMessage.warning('请选择期望分类')
    return
  }
  const bMin = Number(publishForm.budget_min) || null
  const bMax = Number(publishForm.budget_max) || null
  if (bMin !== null && bMax !== null && bMin > bMax) {
    ElMessage.warning('最低预算不能高于最高预算')
    return
  }
  publishing.value = true
  try {
    await publishWtb({
      title: publishForm.title,
      description: publishForm.description,
      category: publishForm.category,
      budget_min: publishForm.budget_min || null,
      budget_max: publishForm.budget_max || null,
    })
    ElMessage.success('求购发布成功！')
    publishVisible.value = false
    Object.assign(publishForm, { title: '', description: '', category: '', budget_min: '', budget_max: '' })
    filter.page = 1
    load()
  } finally {
    publishing.value = false
  }
}
</script>

<template>
  <div class="page-container">
    <div class="head">
      <div>
        <h2>求购专区</h2>
        <p>说出你想要的，让闲置找到你</p>
      </div>
      <el-button type="primary" size="large" round class="btn-gradient" @click="publishVisible = true">
        <el-icon><Plus /></el-icon>&nbsp;发布求购
      </el-button>
    </div>

    <CategoryNav v-model="filter.category" />

    <div class="filter-bar">
      <el-input
        v-model="filter.keyword"
        placeholder="搜索求购信息"
        clearable
        style="width: 260px"
        @keyup.enter="filter.page = 1; load()"
      />
      <el-button @click="filter.page = 1; load()">搜索</el-button>
    </div>

    <div v-loading="loading" class="grid">
      <template v-if="list.length">
        <router-link v-for="w in list" :key="w.id" :to="`/wtb/${w.id}`" class="wtb-card card hover-lift">
          <div class="top">
            <el-tag :type="w.status === 'open' ? 'success' : w.status === 'satisfied' ? 'primary' : 'info'" size="small">
              {{ WTB_STATUS_LABELS[w.status] }}
            </el-tag>
            <span class="cat">
              <el-icon><component :is="ICONS[w.category]" /></el-icon>
              {{ w.category_label }}
            </span>
          </div>
          <h3>{{ w.title }}</h3>
          <p class="desc">{{ w.description || '暂无描述' }}</p>
          <div class="budget" v-if="w.budget_min || w.budget_max">
            预算：￥{{ w.budget_min || '0' }} ~ ￥{{ w.budget_max || '不限' }}
          </div>
          <div class="foot">
            <span class="publisher">
              {{ w.publisher?.nickname }}
              <CreditBadge v-if="w.publisher" :level="w.publisher.credit_level" />
            </span>
            <span class="count">{{ w.response_count }} 条响应</span>
          </div>
        </router-link>
      </template>
      <el-empty v-else-if="!loading" description="暂无求购信息" class="grid-empty" />
    </div>

    <div v-if="total > filter.page_size" class="pagination">
      <el-pagination v-model:current-page="filter.page" :page-size="filter.page_size" :total="total" layout="prev, pager, next" background @current-change="load" />
    </div>

    <el-dialog v-model="publishVisible" title="发布求购" width="480">
      <el-form label-position="top">
        <el-form-item label="求购标题（≤30 字，必填）">
          <el-input v-model="publishForm.title" maxlength="30" show-word-limit placeholder="如：求一本九成新考研英语真题" />
        </el-form-item>
        <el-form-item label="描述（≤500 字）">
          <el-input v-model="publishForm.description" type="textarea" :rows="3" maxlength="500" show-word-limit />
        </el-form-item>
        <el-form-item label="期望分类（必选）">
          <div class="cat-grid">
            <div
              v-for="cat in CATEGORIES"
              :key="cat.value"
              class="cat-chip"
              :class="{ active: publishForm.category === cat.value }"
              @click="publishForm.category = cat.value"
            >
              {{ cat.label }}
            </div>
          </div>
        </el-form-item>
        <el-form-item label="预算区间（选填，元）">
          <div class="budget-row">
            <el-input v-model="publishForm.budget_min" type="number" placeholder="最低" />
            <span class="dash">—</span>
            <el-input v-model="publishForm.budget_max" type="number" placeholder="最高" />
          </div>
        </el-form-item>
      </el-form>
      <template #footer>
        <el-button @click="publishVisible = false">取消</el-button>
        <el-button type="primary" :loading="publishing" @click="onPublish">发布</el-button>
      </template>
    </el-dialog>
  </div>
</template>

<style scoped>
.head {
  display: flex;
  justify-content: space-between;
  align-items: center;
  margin-bottom: 20px;
}
.head h2 {
  margin: 0 0 6px;
}
.head p {
  margin: 0;
  color: var(--text-secondary);
}
.card {
  background: #fff;
  border-radius: var(--radius-card);
  box-shadow: var(--shadow-card);
  padding: 18px;
}
.filter-bar {
  display: flex;
  gap: 10px;
  margin: 16px 0;
}
.grid {
  display: grid;
  grid-template-columns: repeat(auto-fill, minmax(280px, 1fr));
  gap: 16px;
  min-height: 240px;
}
.grid-empty {
  grid-column: 1 / -1;
}
.wtb-card {
  text-decoration: none;
  color: var(--text-primary);
  display: flex;
  flex-direction: column;
}
.top {
  display: flex;
  justify-content: space-between;
  align-items: center;
}
.cat {
  display: flex;
  align-items: center;
  gap: 4px;
  font-size: 13px;
  color: var(--brand-color);
}
h3 {
  margin: 10px 0 6px;
  font-size: 17px;
}
.desc {
  color: var(--text-secondary);
  font-size: 13px;
  margin: 0 0 10px;
  display: -webkit-box;
  -webkit-line-clamp: 2;
  -webkit-box-orient: vertical;
  overflow: hidden;
  flex: 1;
}
.budget {
  color: var(--color-expense);
  font-weight: 600;
  font-size: 14px;
  margin-bottom: 10px;
}
.foot {
  display: flex;
  justify-content: space-between;
  align-items: center;
  font-size: 12px;
  color: var(--text-secondary);
  border-top: 1px solid #f5f5f7;
  padding-top: 10px;
}
.publisher {
  display: flex;
  align-items: center;
  gap: 6px;
}
.pagination {
  display: flex;
  justify-content: center;
  margin-top: 24px;
}
.cat-grid {
  display: grid;
  grid-template-columns: repeat(4, 1fr);
  gap: 8px;
  width: 100%;
}
.cat-chip {
  border: 1.5px solid #e4e7ed;
  border-radius: 8px;
  text-align: center;
  padding: 8px 4px;
  cursor: pointer;
  font-size: 13px;
  transition: var(--transition-base);
}
.cat-chip.active {
  background: var(--brand-gradient);
  color: #fff;
  border-color: transparent;
}
.budget-row {
  display: flex;
  align-items: center;
  gap: 8px;
  width: 100%;
}
.dash {
  color: #c0c4cc;
}
</style>