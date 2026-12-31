<script setup lang="ts">
import { computed } from 'vue'
import type { TimePoint } from '@/api/types'
import { chartColors, tooltipBase } from '@/components/charts/palette'
import EChart from '@/components/charts/EChart.vue'
import Card from '@/components/ui/Card.vue'
import { axisNumber, compact, integer, usd } from '@/utils/format'
import { ui } from '@/stores/ui'

const props = defineProps<{ points: TimePoint[]; ready: boolean }>()

const BEIJING_OFFSET_MS = 8 * 3600_000

function beijingHour(value: string): string {
  const shifted = new Date(new Date(value).getTime() + BEIJING_OFFSET_MS)
  return String(shifted.getUTCHours()).padStart(2, '0')
}

function themeAccent(fallback: string): string {
  if (typeof document === 'undefined') return fallback
  const styles = getComputedStyle(document.documentElement)
  return styles.getPropertyValue('--chart-primary').trim() || styles.getPropertyValue('--accent').trim() || fallback
}

const legendColors = computed(() => {
  void ui.dark
  void ui.palette
  const c = chartColors()
  return { request: themeAccent(c.series[0]), token: c.green }
})

const option = computed(() => {
  const c = chartColors()
  const accent = themeAccent(c.series[0])
  const pts = props.points
  const labels = pts.map((p) => {
    return `${beijingHour(p.t)}:00`
  })
  const tokens = pts.map((p) => p.inputTokens + p.cacheReadTokens + p.cacheCreationTokens + p.outputTokens)
  return {
    animation: false,
    grid: { left: 42, right: 18, top: 16, bottom: 32, containLabel: true },
    tooltip: {
      ...tooltipBase(c),
      trigger: 'axis',
      confine: true,
      axisPointer: {
        type: 'line',
        lineStyle: { color: accent, width: 1, type: 'dashed', opacity: 0.7 },
      },
      formatter: (items: { dataIndex: number }[]) => {
        const p = pts[items[0]?.dataIndex ?? 0]
        if (!p) return ''
        return [
          `<b>${labels[items[0].dataIndex]}</b>`,
          `请求 ${integer(p.total)} · 失败 ${integer(p.errorCount)}`,
          `Token ${compact(tokens[items[0].dataIndex])}`,
          `金额 ${usd(p.costTicks)}`,
        ].join('<br>')
      },
    },
    xAxis: {
      type: 'category',
      data: labels,
      axisLine: { lineStyle: { color: c.grid } },
      axisTick: { show: false },
      axisLabel: { color: c.axis, fontSize: 10, fontVariantNumeric: 'tabular-nums', interval: 'auto', hideOverlap: true, margin: 8, overflow: 'truncate', ellipsis: '…' },
    },
    yAxis: [
      // Requests and tokens are whole numbers: no 0.2 ticks rounding to repeated labels on a quiet day.
      {
        type: 'value',
        minInterval: 1,
        splitLine: { lineStyle: { color: c.grid, type: 'dashed' } },
        axisLabel: { color: c.axis, fontSize: 11, formatter: (v: number) => axisNumber(v) },
      },
      {
        type: 'value',
        minInterval: 1,
        splitLine: { show: false },
        axisLabel: { color: c.axis, fontSize: 11, formatter: (v: number) => axisNumber(v) },
      },
    ],
    series: [
      {
        name: 'Token',
        type: 'bar',
        data: tokens,
        barMaxWidth: 16,
        itemStyle: { color: c.green, borderRadius: [5, 5, 0, 0] },
        emphasis: { itemStyle: { color: accent } },
      },
      {
        name: '请求',
        type: 'line',
        yAxisIndex: 1,
        data: pts.map((p) => p.total),
        smooth: true,
        symbol: 'circle',
        symbolSize: 5,
        lineStyle: { width: 2.5, color: accent },
        itemStyle: { color: accent },
        emphasis: { itemStyle: { color: c.orange, borderColor: accent, borderWidth: 2 } },
        areaStyle: { color: { type: 'linear', x: 0, y: 0, x2: 0, y2: 1, colorStops: [{ offset: 0, color: `${accent}42` }, { offset: 1, color: `${accent}00` }] } },
      },
    ],
  }
})
</script>

<template>
  <Card title="流量趋势 · 近 24 小时">
    <template #actions>
      <span class="legend"><i class="legend-dot" :style="{ '--legend-color': legendColors.request }" />请求</span>
      <span class="legend"><i class="legend-dot" :style="{ '--legend-color': legendColors.token }" />Token</span>
    </template>
    <div class="box">
      <EChart v-if="ready && points.length" :option="option" height="262px" />
      <div v-else class="chart-placeholder" role="status">
        <span class="placeholder-mark" aria-hidden="true">⌁</span>
        <span>{{ ready ? '暂无流量数据' : '正在加载流量数据…' }}</span>
      </div>
    </div>
  </Card>
</template>

<style scoped>
.box {
  height: 274px;
}
.legend {
  display: inline-flex;
  align-items: center;
  gap: 5px;
  font-size: 12px;
  font-variant-numeric: tabular-nums;
  color: var(--text-2);
  white-space: nowrap;
}
.legend-dot {
  width: 8px;
  height: 8px;
  border-radius: 50%;
  background: var(--legend-color);
  box-shadow: 0 0 0 2px color-mix(in srgb, var(--legend-color) 18%, transparent);
}
.chart-placeholder {
  height: 262px;
  display: grid;
  place-content: center;
  gap: 8px;
  color: var(--text-3);
  font-size: 12px;
  text-align: center;
  border: 1px dashed color-mix(in srgb, var(--rome-glass-border) 80%, transparent);
  border-radius: 16px;
  background: color-mix(in srgb, var(--surface-sunken) 42%, transparent);
}
.placeholder-mark {
  color: var(--text-2);
  font-size: 24px;
  line-height: 1;
}
@media (max-width: 390px) {
  .box { height: 252px; }
  .chart-placeholder { height: 240px; }
  .legend { font-size: 11px; }
}
</style>
