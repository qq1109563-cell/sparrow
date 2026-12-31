import { onBeforeUnmount, onMounted, ref, type Ref } from 'vue'

type Entry = { now: Ref<number>; interval: number; last: number }
const entries = new Set<Entry>()
let timer: number | undefined

function schedule(): void {
  window.clearTimeout(timer)
  if (!entries.size || document.visibilityState !== 'visible') return
  const delay = Math.min(...Array.from(entries, (entry) => entry.interval))
  timer = window.setTimeout(() => {
    const timestamp = Date.now()
    for (const entry of entries) {
      if (timestamp - entry.last >= entry.interval) {
        entry.last = timestamp
        entry.now.value = timestamp
      }
    }
    schedule()
  }, delay)
}

function onVisibilityChange(): void {
  if (document.visibilityState === 'visible') {
    const timestamp = Date.now()
    for (const entry of entries) {
      entry.last = timestamp
      entry.now.value = timestamp
    }
  }
  schedule()
}

/** Reactive wall clock for relative countdowns; updates on a shared interval while mounted. */
export function useNow(intervalMs = 30_000): Ref<number> {
  const now = ref(Date.now())
  const entry: Entry = { now, interval: Math.max(1, intervalMs), last: now.value }
  onMounted(() => {
    entry.last = Date.now()
    now.value = entry.last
    entries.add(entry)
    if (entries.size === 1) document.addEventListener('visibilitychange', onVisibilityChange)
    schedule()
  })
  onBeforeUnmount(() => {
    entries.delete(entry)
    if (!entries.size) {
      window.clearTimeout(timer)
      timer = undefined
      document.removeEventListener('visibilitychange', onVisibilityChange)
    } else {
      schedule()
    }
  })
  return now
}
