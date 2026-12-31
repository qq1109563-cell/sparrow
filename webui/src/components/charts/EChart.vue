<script setup lang="ts">
import { onBeforeUnmount, onMounted, ref, shallowRef, watch } from 'vue'
import * as echarts from 'echarts/core'
import { BarChart, LineChart, PieChart } from 'echarts/charts'
import { GridComponent, LegendComponent, TooltipComponent, MarkLineComponent } from 'echarts/components'
import { CanvasRenderer } from 'echarts/renderers'
import type { EChartsCoreOption } from 'echarts/core'
import { ui } from '@/stores/ui'
import { chartColors, tooltipBase } from './palette'

echarts.use([BarChart, LineChart, PieChart, GridComponent, LegendComponent, TooltipComponent, MarkLineComponent, CanvasRenderer])

const props = defineProps<{ option: EChartsCoreOption; height?: string; notMerge?: boolean }>()
const emit = defineEmits<{ click: [params: unknown] }>()

const el = ref<HTMLDivElement | null>(null)
const chart = shallowRef<echarts.ECharts | null>(null)
let observer: ResizeObserver | null = null

function themeOption(option: EChartsCoreOption): EChartsCoreOption {
  const c = chartColors()
  const base: EChartsCoreOption = {
    color: c.series,
    textStyle: { color: c.text, fontFamily: '-apple-system, BlinkMacSystemFont, "SF Pro Text", "PingFang SC", sans-serif' },
    tooltip: {
      ...tooltipBase(c),
      axisPointer: { lineStyle: { color: c.pink, opacity: 0.38, width: 1 } },
    },
  }
  const opt = option as Record<string, unknown>
  if (opt.legend && typeof opt.legend === 'object' && (opt.legend as { show?: boolean }).show !== false) {
    base.legend = {
      type: 'scroll',
      top: 4,
      right: 8,
      itemWidth: 9,
      itemHeight: 9,
      itemGap: 14,
      icon: 'roundRect',
      textStyle: { color: c.text2, fontSize: 11, fontWeight: 600 },
      pageTextStyle: { color: c.text2 },
      pageIconColor: c.pink,
      pageIconInactiveColor: c.grid,
      ...(opt.legend as Record<string, unknown>),
    }
  }
  return base
}

function applyAxisTheme(option: EChartsCoreOption, c: ReturnType<typeof chartColors>): EChartsCoreOption {
  const themed = { ...option } as EChartsCoreOption & { xAxis?: unknown; yAxis?: unknown }
  const apply = (axis: unknown): unknown => {
    const source = axis && typeof axis === 'object' ? axis as Record<string, unknown> : {}
    const axisLabel = source.axisLabel && typeof source.axisLabel === 'object' ? source.axisLabel as Record<string, unknown> : {}
    const splitLine = source.splitLine && typeof source.splitLine === 'object' ? source.splitLine as Record<string, unknown> : {}
    const lineStyle = splitLine.lineStyle && typeof splitLine.lineStyle === 'object' ? splitLine.lineStyle as Record<string, unknown> : {}
    return {
      ...source,
      axisLabel: { ...axisLabel, color: c.axis },
      splitLine: { ...splitLine, lineStyle: { ...lineStyle, color: c.grid } },
    }
  }
  if (themed.xAxis) themed.xAxis = Array.isArray(themed.xAxis) ? themed.xAxis.map(apply) : apply(themed.xAxis)
  if (themed.yAxis) themed.yAxis = Array.isArray(themed.yAxis) ? themed.yAxis.map(apply) : apply(themed.yAxis)
  return themed
}

function showLoading(): void {
  if (!chart.value) return
  const c = chartColors()
  chart.value.showLoading('default', {
    color: c.pink,
    textColor: c.text2,
    maskColor: ui.dark ? 'rgba(30,21,48,.42)' : 'rgba(255,253,254,.42)',
    lineWidth: 2,
    fontSize: 12,
    fontFamily: '-apple-system, BlinkMacSystemFont, "SF Pro Text", "PingFang SC", sans-serif',
    spinnerRadius: 10,
  })
}

function prefersReducedMotion(): boolean {
  return typeof window !== 'undefined' && typeof window.matchMedia === 'function'
    && window.matchMedia('(prefers-reduced-motion: reduce)').matches
}

function render(replace = false): void {
  if (!chart.value) return
  showLoading()
  const colors = chartColors()
  const themedOption = applyAxisTheme(props.option, colors)
  const motionOverride = prefersReducedMotion()
    ? { animation: false, animationDuration: 0, animationDurationUpdate: 0 }
    : {}
  const base = themeOption(props.option) as Record<string, unknown>
  const merged: EChartsCoreOption = {
    ...base,
    ...themedOption,
    ...motionOverride,
  }
  if (base.tooltip && themedOption.tooltip && typeof themedOption.tooltip === 'object' && !Array.isArray(themedOption.tooltip)) {
    merged.tooltip = { ...(base.tooltip as Record<string, unknown>), ...(themedOption.tooltip as Record<string, unknown>) }
  }
  if (base.legend && themedOption.legend && typeof themedOption.legend === 'object' && !Array.isArray(themedOption.legend)) {
    merged.legend = { ...(base.legend as Record<string, unknown>), ...(themedOption.legend as Record<string, unknown>) }
  }
  chart.value.setOption(merged, { notMerge: replace || props.notMerge, lazyUpdate: true })
  chart.value.hideLoading()
}

onMounted(() => {
  if (!el.value) return
  chart.value = echarts.init(el.value, undefined, { renderer: 'canvas' })
  chart.value.on('click', (p) => emit('click', p))
  render(true)
  observer = new ResizeObserver(() => chart.value?.resize())
  observer.observe(el.value)
})

onBeforeUnmount(() => {
  observer?.disconnect()
  chart.value?.dispose()
})

watch(() => props.option, () => render(), { deep: false })
watch(
  () => ui.dark,
  () => render(true),
)
</script>

<template>
  <div ref="el" class="echart" :style="{ height: height || '220px' }" />
</template>

<style scoped>
.echart {
  width: 100%;
  min-width: 0;
  position: relative;
  overflow: hidden;
  border: 0.5px solid color-mix(in srgb, var(--rome-primary-solid) 34%, var(--glass-border));
  border-radius: 18px;
  background: color-mix(in srgb, var(--surface-sunken) 68%, transparent);
  box-shadow: inset 0 1px 0 color-mix(in srgb, #fff 24%, transparent), 0 10px 28px -24px var(--rome-primary-solid);
  isolation: isolate;
}
</style>
