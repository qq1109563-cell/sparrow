<script setup lang="ts">
import { computed } from 'vue'
import type { TimePoint } from '@/api/types'
import { chartColors, tooltipBase } from '@/components/charts/palette'
import EChart from '@/components/charts/EChart.vue'
import Card from '@/components/ui/Card.vue'
import { axisNumber, compact, integer, usd } from '@/utils/format'

const props = defineProps<{ points: TimePoint[]; ready: boolean }>()

const option = computed(() => {
  const c = chartColors()
  const pts = props.points
  const labels = pts.map((p) => {
    const d = new Date(p.t)
    return `${String(d.getHours()).padStart(2, '0')}:00`
  })
  const tokens = pts.map((p) => p.inputTokens + p.cacheReadTokens + p.cacheCreationTokens + p.outputTokens)
  return {
    animation: false,
    grid: { left: 46, right: 40, top: 16, bottom: 26 },
    tooltip: {
      ...tooltipBase(c),
      trigger: 'axis',
      confine: true,
      axisPointer: {
        type: 'line',
        lineStyle: { color: c.pink, width: 1, type: 'dashed', opacity: 0.7 },
      },
      formatter: (items: { dataIndex: number }[]) => {
        const p = pts[items[0]?.dataIndex ?? 0]
        if (!p) return ''
        return [
          `<b>${labels[items[0].dataIndex]}</b>`,
          `请求 ${integer(p.total)}（失败 ${integer(p.errorCount)}）`,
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
      axisLabel: { color: c.axis, fontSize: 11, interval: 'auto', hideOverlap: true },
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
        emphasis: { itemStyle: { color: c.purple } },
      },
      {
        name: '请求',
        type: 'line',
        yAxisIndex: 1,
        data: pts.map((p) => p.total),
        smooth: true,
        symbol: 'circle',
        symbolSize: 5,
        lineStyle: { width: 2.5, color: c.pink },
        itemStyle: { color: c.pink },
        emphasis: { itemStyle: { color: c.orange, borderColor: c.pink, borderWidth: 2 } },
        areaStyle: { color: { type: 'linear', x: 0, y: 0, x2: 0, y2: 1, colorStops: [{ offset: 0, color: `${c.pink}42` }, { offset: 1, color: `${c.pink}00` }] } },
      },
    ],
  }
})
</script>

<template>
  <Card title="流量趋势（近 24 小时）">
    <template #actions>
      <span class="legend"><i class="lb" />请求</span>
      <span class="legend"><i class="lg" />Token</span>
    </template>
    <div class="box">
      <EChart v-if="ready && points.length" :option="option" height="262px" />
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
  color: var(--text-2);
  white-space: nowrap;
}
.legend i {
  width: 8px;
  height: 8px;
  border-radius: 50%;
}
.lb {
  background: var(--pink);
}
.lg {
  background: var(--green);
}
</style>
