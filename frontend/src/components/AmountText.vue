<script setup>
import { computed } from 'vue'

const props = defineProps({
  amount: { type: [String, Number], required: true },
  direction: { type: String, default: 'out' },
  sign: { type: Boolean, default: true },
  size: { type: String, default: 'normal' },
})

const color = computed(() => (props.direction === 'in' ? 'var(--color-income)' : 'var(--color-expense)'))
const prefix = computed(() => {
  if (!props.sign) return ''
  return props.direction === 'in' ? '+' : '-'
})
</script>

<template>
  <span class="amount-text" :class="size" :style="{ color }">{{ prefix }}￥{{ amount }}</span>
</template>

<style scoped>
.amount-text {
  font-weight: 700;
  font-variant-numeric: tabular-nums;
}
.amount-text.large {
  font-size: 26px;
}
.amount-text.xlarge {
  font-size: 32px;
}
</style>