import { ref, onUnmounted } from 'vue'

export function usePolling(fn, interval = 2000) {
  const timer = ref(null)
  const running = ref(false)

  function tick() {
    if (document.hidden) return
    Promise.resolve(fn()).catch(() => {})
  }

  function start() {
    if (running.value) return
    running.value = true
    timer.value = setInterval(tick, interval)
    tick()
  }

  function stop() {
    running.value = false
    if (timer.value) {
      clearInterval(timer.value)
      timer.value = null
    }
  }

  onUnmounted(stop)

  return { start, stop, running }
}