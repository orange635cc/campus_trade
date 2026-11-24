<script setup>
import { onMounted, ref } from 'vue'
import { fetchCredit, fetchCreditRecords } from '@/api/account'
import CreditBadge from '@/components/CreditBadge.vue'
import { CREDIT_REASON_LABELS, CREDIT_LEVELS } from '@/constants/category'

const loading = ref(true)
const credit = ref(null)
const records = ref([])
const total = ref(0)
const page = ref(1)
const pageSize = 15

async function load() {
  loading.value = true
  try {
    credit.value = await fetchCredit()
    const res = await fetchCreditRecords({ page: page.value, page_size: pageSize })
    records.value = res.list
    total.value = res.total
  } finally {
    loading.value = false
  }
}

onMounted(load)
</script>

<template>
  <div class="page-container" v-loading="loading">
    <template v-if="credit">
      <div class="credit-hero card">
        <div class="score-block">
          <div class="score" :style="{ color: '#6366f1' }">{{ credit.score }}</div>
          <div class="level-label">当前信用分</div>
          <CreditBadge :level="credit.level" />
        </div>
        <div class="stats">
          <div class="stat">
            <div class="stat-num">{{ credit.stats.total_records }}</div>
            <div class="stat-label">变动记录</div>
          </div>
          <div class="stat">
            <div class="stat-num" style="color: var(--color-income)">{{ credit.stats.positive }}</div>
            <div class="stat-label">加分次数</div>
          </div>
          <div class="stat">
            <div class="stat-num" style="color: var(--color-expense)">{{ credit.stats.negative }}</div>
            <div class="stat-label">扣分次数</div>
          </div>
        </div>
      </div>

      <div class="levels card">
        <div class="level-row">
          <div
            v-for="l in [...CREDIT_LEVELS].reverse()"
            :key="l.value"
            class="level-chip"
            :class="{ active: credit.level === l.value }"
            :style="credit.level === l.value ? { background: l.color, color: '#fff' } : { color: l.color, borderColor: l.color }"
          >
            {{ l.label }}
          </div>
        </div>
        <div class="level-hint">
          信用分 ≥40 才能发布商品与响应求购；≥20 才能发起会话。按时发货 +2，及时收货 +1，好评 +1，差评 −2，纠纷责任 −5。
        </div>
      </div>

      <div class="card">
        <h4>信用变动明细</h4>
        <el-timeline v-if="records.length">
          <el-timeline-item
            v-for="r in records"
            :key="r.id"
            :type="r.delta > 0 ? 'success' : 'danger'"
            :timestamp="new Date(r.created_at).toLocaleString()"
          >
            <div class="record-row">
              <span>{{ CREDIT_REASON_LABELS[r.reason] || r.reason }}</span>
              <span class="delta" :style="{ color: r.delta > 0 ? 'var(--color-income)' : 'var(--color-expense)' }">
                {{ r.delta > 0 ? '+' : '' }}{{ r.delta }}
              </span>
            </div>
          </el-timeline-item>
        </el-timeline>
        <el-empty v-else description="暂无信用变动记录，快去完成第一笔交易吧" />
        <div v-if="total > pageSize" class="pagination">
          <el-pagination v-model:current-page="page" :page-size="pageSize" :total="total" layout="prev, pager, next" background @current-change="load" />
        </div>
      </div>
    </template>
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
.credit-hero {
  display: flex;
  align-items: center;
  gap: 40px;
  flex-wrap: wrap;
}
.score-block {
  text-align: center;
}
.score {
  font-size: 64px;
  font-weight: 800;
  line-height: 1;
}
.level-label {
  color: var(--text-secondary);
  margin: 8px 0 10px;
}
.stats {
  display: flex;
  gap: 36px;
  flex: 1;
  justify-content: center;
}
.stat {
  text-align: center;
}
.stat-num {
  font-size: 28px;
  font-weight: 700;
}
.stat-label {
  color: var(--text-secondary);
  font-size: 13px;
  margin-top: 4px;
}
.level-row {
  display: flex;
  gap: 10px;
  flex-wrap: wrap;
}
.level-chip {
  border: 1.5px solid;
  border-radius: 18px;
  padding: 4px 16px;
  font-size: 13px;
  transition: var(--transition-base);
}
.level-hint {
  color: var(--text-secondary);
  font-size: 13px;
  margin-top: 14px;
  line-height: 1.8;
}
h4 {
  margin: 0 0 18px;
}
.record-row {
  display: flex;
  justify-content: space-between;
  gap: 20px;
}
.delta {
  font-weight: 700;
  font-variant-numeric: tabular-nums;
}
.pagination {
  display: flex;
  justify-content: center;
  margin-top: 16px;
}
</style>