<script setup>
import { computed } from 'vue'
import { CREDIT_LEVEL_MAP } from '@/constants/category'

const props = defineProps({
  level: { type: String, default: 'fair' },
  score: { type: Number, default: null },
})

const meta = computed(() => CREDIT_LEVEL_MAP[props.level] || CREDIT_LEVEL_MAP.fair)
</script>

<template>
  <span
    class="credit-badge"
    :style="{ color: meta.color, borderColor: meta.color, background: meta.color + '14' }"
  >
    信用{{ meta.label }}
    <span v-if="score !== null" class="score">{{ score }}</span>
  </span>
</template>

<style scoped>
.credit-badge {
  display: inline-flex;
  align-items: center;
  gap: 4px;
  padding: 1px 8px;
  border: 1px solid;
  border-radius: 10px;
  font-size: 12px;
  line-height: 18px;
  white-space: nowrap;
}
.score {
  font-weight: 600;
}
</style>