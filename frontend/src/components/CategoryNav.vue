<script setup>
import { CATEGORIES } from '@/constants/category'
import { markRaw } from 'vue'
import {
  Monitor, Reading, Box, Suitcase, Basketball, MagicStick, Microphone, More,
} from '@element-plus/icons-vue'

const props = defineProps({
  modelValue: { type: String, default: '' },
})

const emit = defineEmits(['update:modelValue'])

const ICONS = {
  digital: markRaw(Monitor),
  books: markRaw(Reading),
  daily: markRaw(Box),
  apparel: markRaw(Suitcase),
  sports: markRaw(Basketball),
  beauty: markRaw(MagicStick),
  instruments: markRaw(Microphone),
  other: markRaw(More),
}

function select(value) {
  emit('update:modelValue', props.modelValue === value ? '' : value)
}
</script>

<template>
  <div class="category-nav">
    <div
      v-for="cat in CATEGORIES"
      :key="cat.value"
      class="cat-item"
      :class="{ active: modelValue === cat.value }"
      @click="select(cat.value)"
    >
      <el-icon :size="26"><component :is="ICONS[cat.value]" /></el-icon>
      <span>{{ cat.label }}</span>
    </div>
  </div>
</template>

<style scoped>
.category-nav {
  display: grid;
  grid-template-columns: repeat(8, 1fr);
  gap: 8px;
  background: #fff;
  border-radius: var(--radius-card);
  box-shadow: var(--shadow-card);
  padding: 16px 12px;
}
@media (max-width: 768px) {
  .category-nav {
    grid-template-columns: repeat(4, 1fr);
  }
}
.cat-item {
  display: flex;
  flex-direction: column;
  align-items: center;
  gap: 6px;
  padding: 10px 4px;
  border-radius: 10px;
  cursor: pointer;
  font-size: 13px;
  color: var(--text-secondary);
  transition: var(--transition-base);
}
.cat-item:hover {
  background: #f5f7ff;
  color: var(--brand-color);
  transform: translateY(-2px);
}
.cat-item.active {
  background: var(--brand-gradient);
  color: #fff;
  box-shadow: var(--shadow-card-hover);
}
</style>