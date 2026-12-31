<script setup lang="ts">
import { computed } from 'vue'
import type { OutcomeItem } from '@/utils/outcomes'

/**
 * One cell per clock hour (newest on the right): grey = no requests, green = all fine,
 * orange = some failures, red = at least a fifth failed. A single failure among hundreds still shows.
 * `elapsed` < `count` draws the remaining cells as hours still to come (a "today" strip from 00:00).
 */
const props = withDefaults(defineProps<{
  item?: OutcomeItem | null
  from?: string | null
  step?: number
  count?: number
  elapsed?: number
  width?: number
  gap?: number
  height?: number
}>(), { item: null, from: null, step: 3600, count: 24, elapsed: undefined, width: 4, gap: 2, height: 16 })

const pad = (n: number) => String(n).padStart(2, '0')
const hm = (d: Date) => `${pad(d.getHours())}:${pad(d.getMinutes())}`

const cells = computed(() => {
  const start = props.from ? Date.parse(props.from) : 0
  return Array.from({ length: props.count }, (_, i) => {
    if (props.elapsed !== undefined && i >= props.elapsed) return { tone: 'future', title: '未到' }
    const b = props.item?.buckets[i]
    const total = b?.total ?? 0
    const errors = b?.errorCount ?? 0
    const tone = !total ? 'none' : !errors ? 'ok' : errors / total >= 0.2 ? 'bad' : 'warn'
    let title = ''
    if (start) {
      const a = new Date(start + i * props.step * 1000)
      const z = new Date(start + (i + 1) * props.step * 1000)
      title = `${hm(a)}–${hm(z)}  `
    }
    title += total ? `${total} 次${errors ? ` · 失败 ${errors}` : ''}${b?.cancelledCount ? ` · 取消 ${b.cancelledCount}` : ''}` : '无请求'
    return { tone, title }
  })
})
</script>

<template>
  <span class="strip" role="img" aria-label="每小时请求结果" :style="{ gap: `${gap}px`, height: `${height}px` }">
    <i v-for="(c, i) in cells" :key="i" :class="c.tone" :title="c.title" aria-hidden="true" :style="{ width: `${width}px` }" />
  </span>
</template>

<style scoped>
.strip {
  display: inline-flex;
  align-items: stretch;
  padding: 3px 4px;
  border: 1px solid var(--rome-glass-border);
  border-radius: 999px;
  background: color-mix(in srgb, var(--rome-glass) 78%, var(--surface-sunken));
  box-shadow: inset 0 1px 0 var(--rome-glass-highlight), var(--shadow-sm);
  flex-shrink: 0;
}
i {
  min-width: 2px;
  border-radius: 999px;
  background: color-mix(in srgb, var(--rome-primary-solid) 12%, var(--surface-sunken));
  transition: background 0.25s var(--ease-out), transform 0.2s var(--ease-spring);
}
i:hover {
  transform: scaleY(1.08);
}
i.ok {
  background: var(--green);
}
i.warn {
  background: var(--orange);
}
i.bad {
  background: var(--red);
}
i.future {
  background: color-mix(in srgb, var(--surface-sunken) 58%, transparent);
  box-shadow: inset 0 0 0 1px color-mix(in srgb, var(--rome-glass-border) 86%, var(--text-3));
}
@media (prefers-reduced-motion: reduce) {
  i { transition: none; }
}
</style>
