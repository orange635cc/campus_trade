<script setup>
import { computed } from 'vue'
import { ORDER_TIMELINE_NODES } from '@/constants/category'

const props = defineProps({
  order: { type: Object, required: true },
})

const statusOrder = ['pending_payment', 'escrowed', 'shipped', 'awaiting_confirm', 'completed']

function nodeState(node) {
  const status = props.order.status
  if (status === 'completed') return 'done'
  if (status === 'cancelled' || status === 'refunded') return node.key === 'created' ? 'done' : 'skip'
  if (status === 'refunding') return node.key === 'paid' ? 'warn' : 'skip'
  if (status === 'disputed') return node.key === 'paid' ? 'done' : node.key === 'shipped' ? 'warn' : 'skip'
  const cur = statusOrder.indexOf(status)
  const nodeIdx = ORDER_TIMELINE_NODES.indexOf(node)
  if (cur > nodeIdx) return 'done'
  if (cur === nodeIdx) return 'active'
  return 'wait'
}

function nodeTime(node) {
  const map = {
    created: props.order.created_at,
    paid: props.order.paid_at,
    shipped: props.order.shipped_at,
    confirmed: props.order.confirmed_at || props.order.completed_at,
  }
  return map[node.key]
}

const branch = computed(() => {
  const s = props.order.status
  if (s === 'cancelled') return { label: '订单已取消', color: '#909399', time: props.order.created_at }
  if (s === 'refunding') return { label: '退款申请中', color: '#e6a23c' }
  if (s === 'disputed') return { label: '纠纷处理中（资金已冻结）', color: '#f56c6c' }
  if (s === 'refunded') return { label: '已退款', color: '#909399', time: props.order.completed_at }
  return null
})
</script>

<template>
  <div class="order-timeline">
    <div v-for="node in ORDER_TIMELINE_NODES" :key="node.key" class="tl-node" :data-state="nodeState(node)">
      <div class="dot"></div>
      <div class="line" v-if="node !== ORDER_TIMELINE_NODES[ORDER_TIMELINE_NODES.length - 1]"></div>
      <div class="label">{{ node.label }}</div>
      <div class="time">{{ nodeTime(node) ? new Date(nodeTime(node)).toLocaleString() : '' }}</div>
    </div>
    <div v-if="branch" class="tl-node branch" data-state="warn">
      <div class="dot"></div>
      <div class="label">{{ branch.label }}</div>
      <div class="time">{{ branch.time ? new Date(branch.time).toLocaleString() : '' }}</div>
    </div>
  </div>
</template>

<style scoped>
.order-timeline {
  display: flex;
  align-items: flex-start;
  padding: 8px 4px;
}
.tl-node {
  flex: 1;
  position: relative;
  text-align: center;
  padding-top: 4px;
}
.dot {
  width: 14px;
  height: 14px;
  border-radius: 50%;
  margin: 0 auto;
  background: #e4e7ed;
  border: 3px solid #e4e7ed;
  transition: var(--transition-base);
  position: relative;
  z-index: 1;
}
.line {
  position: absolute;
  top: 10px;
  left: calc(50% + 10px);
  right: calc(-50% + 10px);
  height: 3px;
  background: #e4e7ed;
}
.tl-node[data-state='done'] .dot {
  background: var(--color-income);
  border-color: rgba(103, 194, 58, 0.3);
}
.tl-node[data-state='done'] .line {
  background: var(--color-income);
}
.tl-node[data-state='active'] .dot {
  background: var(--brand-color);
  border-color: rgba(99, 102, 241, 0.3);
  box-shadow: 0 0 0 6px rgba(99, 102, 241, 0.15);
}
.tl-node[data-state='warn'] .dot {
  background: #e6a23c;
  border-color: rgba(230, 162, 60, 0.3);
  box-shadow: 0 0 0 6px rgba(230, 162, 60, 0.15);
}
.label {
  margin-top: 10px;
  font-size: 13px;
  color: var(--text-secondary);
}
.tl-node[data-state='active'] .label,
.tl-node[data-state='warn'] .label {
  color: var(--text-primary);
  font-weight: 600;
}
.tl-node[data-state='done'] .label {
  color: var(--text-primary);
}
.time {
  font-size: 12px;
  color: #c0c4cc;
  margin-top: 2px;
  min-height: 16px;
}
</style>