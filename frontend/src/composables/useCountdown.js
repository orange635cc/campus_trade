import { ref, computed, onUnmounted } from 'vue'

export function useCountdown(deadlineRef) {
  const now = ref(Date.now())
  const timer = setInterval(() => {
    now.value = Date.now()
  }, 1000)
  onUnmounted(() => clearInterval(timer))

  const remainMs = computed(() => {
    if (!deadlineRef.value) return 0
    const target = new Date(deadlineRef.value).getTime()
    return Math.max(0, target - now.value)
  })

  const text = computed(() => {
    const ms = remainMs.value
    if (ms <= 0) return '已超时'
    const totalSec = Math.floor(ms / 1000)
    const d = Math.floor(totalSec / 86400)
    const h = Math.floor((totalSec % 86400) / 3600)
    const m = Math.floor((totalSec % 3600) / 60)
    const s = totalSec % 60
    if (d > 0) return `${d}天 ${h}小时 ${m}分`
    if (h > 0) return `${h}小时 ${m}分 ${s}秒`
    return `${m}分 ${s}秒`
  })

  const urgent = computed(() => remainMs.value > 0 && remainMs.value < 3600_000)

  return { text, urgent, remainMs }
}