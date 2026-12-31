<script setup lang="ts">
import { computed, useId } from 'vue'
import { ui } from '@/stores/ui'

const props = withDefaults(
  defineProps<{ values: number[]; color?: string; height?: number; highlightLast?: boolean }>(),
  { height: 32 },
)

const resolvedColor = computed(() => {
  void ui.dark
  void ui.palette
  return props.color ?? 'var(--chart-primary, var(--accent))'
})

const id = useId()
const W = 120

const geometry = computed(() => {
  const vals = props.values.length ? props.values : [0]
  const max = Math.max(...vals, 1e-9)
  const min = Math.min(...vals, 0)
  const span = max - min || 1
  const step = vals.length > 1 ? W / (vals.length - 1) : W
  const pts = vals.map((v, i) => [i * step, props.height - 2 - ((v - min) / span) * (props.height - 6)] as const)
  const line = pts.map(([x, y], i) => `${i ? 'L' : 'M'}${x.toFixed(1)},${y.toFixed(1)}`).join(' ')
  const area = `${line} L${W},${props.height} L0,${props.height} Z`
  const last = pts[pts.length - 1]
  return { line, area, last }
})
</script>

<template>
  <svg class="spark" :viewBox="`0 0 ${W} ${height}`" preserveAspectRatio="none" :style="{ height: `${height}px` }" aria-hidden="true" focusable="false" shape-rendering="geometricPrecision">
    <defs>
      <linearGradient :id="`g${id}`" x1="0" x2="0" y1="0" y2="1">
        <stop offset="0%" :style="{ stopColor: resolvedColor, stopOpacity: 0.32 }" />
        <stop offset="100%" :style="{ stopColor: resolvedColor, stopOpacity: 0 }" />
      </linearGradient>
    </defs>
    <path :d="geometry.area" :fill="`url(#g${id})`" />
    <path :d="geometry.line" class="line" fill="none" :style="{ stroke: resolvedColor }" stroke-width="1.8" vector-effect="non-scaling-stroke" stroke-linecap="round" stroke-linejoin="round" />
    <circle v-if="highlightLast" class="halo" :cx="geometry.last[0]" :cy="geometry.last[1]" r="5.5" :style="{ fill: resolvedColor }" />
    <circle v-if="highlightLast" class="dot" :cx="geometry.last[0]" :cy="geometry.last[1]" r="2.6" :style="{ fill: resolvedColor }" />
  </svg>
</template>

<style scoped>
.spark {
  display: block;
  width: 100%;
  overflow: visible;
}
.line {
  filter: drop-shadow(0 1px 2px color-mix(in srgb, var(--chart-primary, var(--accent)) 28%, transparent));
}
.halo {
  opacity: 0.14;
}
.dot {
  stroke: var(--rome-glass);
  stroke-width: 1.4px;
  vector-effect: non-scaling-stroke;
}
</style>
