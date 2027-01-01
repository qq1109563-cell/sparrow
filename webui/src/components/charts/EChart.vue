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
let resizeFrame: number | null = null
let renderFrame: number | null = null
let pendingRenderReplace = false
let motionQuery: MediaQueryList | null = null
let disposed = false

function themeOption(option: EChartsCoreOption): EChartsCoreOption {
  const c = chartColors()
  const base: EChartsCoreOption = {
    color: c.series,
    textStyle: { color: c.text, fontFamily: '-apple-system, BlinkMacSystemFont, "SF Pro Text", "PingFang SC", sans-serif' },
    tooltip: {
      ...tooltipBase(c),
      axisPointer: { lineStyle: { color: c.primary || c.pink, opacity: 0.38, width: 1 } },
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
      pageIconColor: c.primary || c.pink,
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

function hasEmptySeries(option: EChartsCoreOption): boolean {
  const series = (option as { series?: unknown }).series
  if (!Array.isArray(series)) return false
  if (series.length === 0) return true
  const dataSets = series
    .filter((item): item is Record<string, unknown> => Boolean(item) && typeof item === 'object')
    .map((item) => item.data)
    .filter((data): data is unknown[] => Array.isArray(data))
  return dataSets.length > 0 && dataSets.every((data) => data.length === 0)
}

function showLoading(empty = false): void {
  if (!chart.value) return
  const c = chartColors()
  chart.value.showLoading('default', {
    color: c.primary || c.pink,
    textColor: c.text2,
    text: empty ? '暂无数据' : undefined,
    maskColor: empty ? 'transparent' : getThemeColor('--overlay'),
    lineWidth: 2,
    fontSize: 12,
    fontFamily: '-apple-system, BlinkMacSystemFont, "SF Pro Text", "PingFang SC", sans-serif',
    spinnerRadius: empty ? 0 : 10,
  })
}

function getThemeColor(variable: string): string {
  if (typeof window === 'undefined') return 'transparent'
  return getComputedStyle(document.documentElement).getPropertyValue(variable).trim() || 'transparent'
}

function prefersReducedMotion(): boolean {
  return typeof window !== 'undefined' && typeof window.matchMedia === 'function'
    && window.matchMedia('(prefers-reduced-motion: reduce)').matches
}

function render(replace = false): void {
  if (disposed || !chart.value) return
  const empty = hasEmptySeries(props.option)
  showLoading(empty)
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
  if (merged.tooltip && typeof merged.tooltip === 'object' && !Array.isArray(merged.tooltip)) {
    merged.tooltip = { ...(merged.tooltip as Record<string, unknown>), confine: true }
  }
  chart.value.setOption(merged, { notMerge: replace || props.notMerge, lazyUpdate: true })
  if (!empty) chart.value.hideLoading()
}

function scheduleRender(replace = false): void {
  if (disposed) return
  pendingRenderReplace = pendingRenderReplace || replace
  if (renderFrame !== null) return
  if (typeof window === 'undefined') {
    const replaceNow = pendingRenderReplace
    pendingRenderReplace = false
    render(replaceNow)
    return
  }
  renderFrame = window.requestAnimationFrame(() => {
    renderFrame = null
    const replaceNow = pendingRenderReplace
    pendingRenderReplace = false
    render(replaceNow)
  })
}

function resizeChart(): void {
  resizeFrame = null
  const instance = chart.value
  const container = el.value
  if (disposed || !instance || !container) return
  if (container.clientWidth <= 0 || container.clientHeight <= 0) return
  instance.resize({ animation: { duration: 0 } })
}

function scheduleResize(): void {
  if (disposed || resizeFrame !== null || typeof window === 'undefined') return
  resizeFrame = window.requestAnimationFrame(resizeChart)
}

function handleMotionPreferenceChange(): void {
  scheduleRender(true)
}

function handleChartClick(params: unknown): void {
  emit('click', params)
}

onMounted(() => {
  if (!el.value) return
  disposed = false
  chart.value = echarts.init(el.value, undefined, { renderer: 'canvas' })
  chart.value.on('click', handleChartClick)
  render(true)
  if (typeof ResizeObserver !== 'undefined') {
    observer = new ResizeObserver(() => scheduleResize())
    observer.observe(el.value)
  }
  if (typeof window !== 'undefined' && typeof window.matchMedia === 'function') {
    motionQuery = window.matchMedia('(prefers-reduced-motion: reduce)')
    motionQuery.addEventListener?.('change', handleMotionPreferenceChange)
  }
})

onBeforeUnmount(() => {
  disposed = true
  observer?.disconnect()
  observer = null
  if (resizeFrame !== null && typeof window !== 'undefined') {
    window.cancelAnimationFrame(resizeFrame)
    resizeFrame = null
  }
  if (renderFrame !== null && typeof window !== 'undefined') {
    window.cancelAnimationFrame(renderFrame)
    renderFrame = null
  }
  pendingRenderReplace = false
  motionQuery?.removeEventListener?.('change', handleMotionPreferenceChange)
  motionQuery = null
  chart.value?.off('click', handleChartClick)
  chart.value?.dispose()
  chart.value = null
})

watch(() => props.option, () => scheduleRender(), { deep: false })
watch(
  [() => ui.dark, () => ui.palette],
  () => scheduleRender(true),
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
  box-shadow: inset 0 1px 0 color-mix(in srgb, var(--rome-glass-highlight) 24%, transparent), 0 10px 28px -24px var(--rome-primary-solid);
  isolation: isolate;
}
</style>
