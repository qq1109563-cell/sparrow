<script setup lang="ts">
import { computed } from 'vue'

// `remaining` flips the scale: the value is what is left, so a low value is the alarming one.
const props = defineProps<{ value: number | null | undefined; warn?: number; danger?: number; remaining?: boolean }>()

const pct = computed(() => Math.max(0, Math.min(100, props.value ?? 0)))
const tone = computed(() => {
  if (props.value === null || props.value === undefined) return 'idle'
  if (props.remaining) {
    if (pct.value < (props.danger ?? 15)) return 'danger'
    if (pct.value < (props.warn ?? 40)) return 'warn'
    return 'left'
  }
  if (pct.value >= (props.danger ?? 90)) return 'danger'
  if (pct.value >= (props.warn ?? 70)) return 'warn'
  return 'ok'
})
</script>

<template>
  <div class="meter" :class="tone" role="meter" :aria-valuenow="pct" aria-valuemin="0" aria-valuemax="100" :aria-valuetext="`${pct}%${tone === 'idle' ? '，暂无数据' : ''}`">
    <span :style="{ width: `${pct}%` }" />
  </div>
</template>

<style scoped>
.meter {
  position: relative;
  height: 8px;
  border-radius: 999px;
  background: color-mix(in srgb, var(--track) 78%, var(--surface-sunken));
  box-shadow: inset 0 0 0 1px var(--rome-glass-border);
  overflow: hidden;
}
.meter span {
  display: block;
  height: 100%;
  border-radius: inherit;
  box-shadow: inset 0 0.5px 0 var(--rome-glass-highlight), 0 0 8px color-mix(in srgb, var(--rome-primary-solid) 20%, transparent);
  transition: width 0.65s var(--ease-out), background 0.25s var(--ease-out);
}
.meter span::after {
  content: '';
  display: block;
  width: 34%;
  height: 100%;
  margin-left: auto;
  border-radius: inherit;
  background: linear-gradient(90deg, transparent, var(--rome-glass-highlight));
}
.ok span { background: linear-gradient(90deg, var(--teal), var(--rome-primary-solid)); }
.left span { background: var(--green); }
.warn span { background: linear-gradient(90deg, var(--yellow), var(--orange)); }
.danger span { background: linear-gradient(90deg, var(--orange), var(--red)); }
.idle span { background: transparent; }
@media (prefers-reduced-motion: reduce) {
  .meter span { transition: none; }
}
</style>
