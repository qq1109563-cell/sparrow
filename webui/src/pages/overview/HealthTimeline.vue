<script setup lang="ts">
import { computed } from 'vue'
import type { TimePoint } from '@/api/types'
import { chartColors } from '@/components/charts/palette'
import Card from '@/components/ui/Card.vue'
import { goLogs } from '@/links'
import { ui } from '@/stores/ui'
import { integer, pct } from '@/utils/format'

const props = defineProps<{ points: TimePoint[]; ready: boolean }>()

const BEIJING_OFFSET_MS = 8 * 3600_000

function beijingDayStart(timestamp: number): number {
  const shifted = new Date(timestamp + BEIJING_OFFSET_MS)
  shifted.setUTCHours(0, 0, 0, 0)
  return shifted.getTime() - BEIJING_OFFSET_MS
}

function beijingTime(timestamp: number): string {
  const shifted = new Date(timestamp + BEIJING_OFFSET_MS)
  return `${String(shifted.getUTCHours()).padStart(2, '0')}:${String(shifted.getUTCMinutes()).padStart(2, '0')}`
}

const colors = computed(() => {
  void ui.palette
  void ui.dark
  return chartColors()
})

const timelineStyle = computed(() => ({
  '--timeline-success': colors.value.green,
  '--timeline-failure': colors.value.red,
  '--timeline-hover': colors.value.primary || colors.value.blue,
  '--timeline-focus': colors.value.orange,
  '--timeline-future': colors.value.purple,
}))

// Shade = how many requests the 10 minutes had (against today's busiest slot); a red corner tab = failures, larger for more.
type Cell = { key: string; state: 'none' | 'busy' | 'future'; level: number; flag: '' | 's' | 'm' | 'l'; from: number; total: number; success: number; errors: number }

const grid = computed(() => {
  const now = Date.now()
  const start = beijingDayStart(now)
  const byStart = new Map<number, TimePoint>()
  for (const p of props.points) byStart.set(new Date(p.t).getTime(), p)
  const rows: Cell[][] = []
  for (let r = 0; r < 6; r++) {
    const row: Cell[] = []
    for (let h = 0; h < 24; h++) {
      const from = start + h * 3600_000 + r * 600_000
      const p = byStart.get(from)
      const total = p?.total ?? 0
      const success = p?.successCount ?? 0
      const errors = p?.errorCount ?? 0
      const state: Cell['state'] = from > now ? 'future' : total ? 'busy' : 'none'
      const flag: Cell['flag'] = !errors ? '' : errors === 1 ? 's' : errors < 5 ? 'm' : 'l'
      row.push({ key: `${r}-${h}`, state, level: 0, flag, from, total, success, errors })
    }
    rows.push(row)
  }
  // Square-root scale so quiet slots still show next to the busiest one.
  const max = Math.max(1, ...rows.flat().map((c) => c.total))
  for (const c of rows.flat()) if (c.total) c.level = Math.max(1, Math.ceil(Math.sqrt(c.total / max) * 4))
  return rows
})
const busiest = computed(() => Math.max(0, ...grid.value.flat().map((c) => c.total)))

const totals = computed(() => {
  let total = 0
  let success = 0
  let errors = 0
  for (const row of grid.value) for (const c of row) (total += c.total), (success += c.success), (errors += c.errors)
  // Same success rate as every other card: successes over all requests (cancelled and running are not successes).
  return { total, errors, ok: success, other: total - success - errors, rate: total ? success / total : null }
})

function label(c: Cell): string {
  const t = beijingTime(c.from)
  if (c.state === 'future') return `${t} · 未到`
  if (!c.total) return `${t} · 无请求`
  return `${t} · ${integer(c.total)} 次 · 成功 ${integer(c.success)} · 失败 ${integer(c.errors)}`
}

function open(c: Cell): void {
  if (!c.total) return
  goLogs({ status: c.errors ? 'error' : undefined, from: c.from, to: c.from + 600_000 })
}
</script>

<template>
  <Card title="请求健康 · 今日" subtitle="10 分钟一格 · 点击查看">
    <template #actions>
      <span v-if="totals.rate != null" class="rate" :class="totals.rate >= 0.99 ? 'g' : totals.rate >= 0.95 ? 'o' : 'r'">
        {{ pct(totals.rate) }}
      </span>
    </template>
    <div v-if="ready && totals.total" class="wrap" :style="timelineStyle">
      <div class="counts">
        <span><i class="busy l4" />成功 {{ integer(totals.ok) }}</span>
        <span><i class="sample busy l4"><b class="flag m" /></i>失败 {{ integer(totals.errors) }}</span>
        <span v-if="totals.other" class="faint">取消 / 进行中 {{ integer(totals.other) }}</span>
      </div>
      <div class="hm">
        <div class="hours">
          <span v-for="h in [0, 6, 12, 18, 23]" :key="h" :style="{ gridColumn: h + 2 }">{{ String(h).padStart(2, '0') }}</span>
        </div>
        <div v-for="(row, r) in grid" :key="r" class="hrow">
          <span class="min">{{ r * 10 }}</span>
          <button
            v-for="c in row"
            :key="c.key"
            type="button"
            class="cell"
            :class="ready ? [c.state, c.level ? `l${c.level}` : ''] : 'none'"
            :title="label(c)"
            :aria-label="label(c)"
            :disabled="!c.total"
            @click="open(c)"
          >
            <i v-if="ready && c.flag" class="flag" :class="c.flag" />
          </button>
        </div>
      </div>
      <div class="legend">
        <span :title="`最忙的 10 分钟有 ${integer(busiest)} 次请求`">
          请求量 少 <i class="busy l1" /><i class="busy l2" /><i class="busy l3" /><i class="busy l4" /> 多
        </span>
        <span title="角标越大，失败越多"><i class="sample busy l2"><b class="flag s" /></i><i class="sample busy l2"><b class="flag l" /></i>失败</span>
        <span><i class="none" />无请求</span>
        <span><i class="future" />未到</span>
      </div>
    </div>
    <div v-else class="empty-state" role="status">
      <span class="empty-mark" aria-hidden="true">—</span>
      <span>{{ ready ? '暂无请求数据' : '加载中…' }}</span>
    </div>
  </Card>
</template>

<style scoped>
.wrap {
  height: 274px;
  display: flex;
  flex-direction: column;
  gap: 10px;
  min-width: 0;
}
.rate {
  padding: 2px 10px;
  border-radius: 999px;
  font-size: 13px;
  font-weight: 650;
  border: 1px solid color-mix(in srgb, currentColor 26%, transparent);
}
.rate.g {
  color: var(--text-green);
  background: color-mix(in srgb, var(--green) 20%, var(--surface-raised));
}
.rate.o {
  color: var(--text-orange);
  background: color-mix(in srgb, var(--orange) 20%, var(--surface-raised));
}
.rate.r {
  color: var(--text-red);
  background: color-mix(in srgb, var(--red) 20%, var(--surface-raised));
}
.counts {
  display: flex;
  justify-content: flex-end;
  gap: 12px;
  padding: 0 2px;
  font-size: 12px;
  font-variant-numeric: tabular-nums;
  color: var(--text-2);
}
.counts span,
.legend span {
  display: inline-flex;
  align-items: center;
  gap: 5px;
}
.counts i,
.legend i {
  width: 9px;
  height: 9px;
  border-radius: 2px;
}
.legend i + i {
  margin-left: -2px;
}
.hm {
  flex: 1;
  min-width: 560px;
  display: flex;
  flex-direction: column;
  gap: 4px;
}
.hours,
.hrow {
  display: grid;
  grid-template-columns: 22px repeat(24, minmax(0, 1fr));
  gap: 4px;
}
.hours,
.min {
  font-variant-numeric: tabular-nums;
}
.hours {
  font-size: 10.5px;
  color: var(--text-3);
}
.hrow {
  flex: 1;
}
.min {
  font-size: 10.5px;
  color: var(--text-3);
  align-self: center;
}
.cell {
  position: relative;
  overflow: hidden;
  border-radius: 5px;
  min-height: 14px;
  box-shadow: inset 0 0 0 0.5px color-mix(in srgb, var(--border) 42%, transparent);
}
.cell:not(:disabled):hover {
  outline: 2px solid var(--timeline-hover);
  outline-offset: 1px;
}
.cell:not(:disabled):focus-visible {
  outline: 2px solid var(--timeline-focus);
  outline-offset: 2px;
}
.cell:disabled { cursor: default; }
.none {
  background: var(--track);
}
.busy.l1 {
  background: color-mix(in srgb, var(--timeline-success) 28%, var(--track));
}
.busy.l2 {
  background: color-mix(in srgb, var(--timeline-success) 50%, var(--track));
}
.busy.l3 {
  background: color-mix(in srgb, var(--timeline-success) 75%, var(--track));
}
.busy.l4 {
  background: var(--timeline-success);
}
/* Failure tab folded into the cell's top-right corner, like a spreadsheet's comment marker. */
.flag {
  position: absolute;
  top: 0;
  right: 0;
  background: linear-gradient(to bottom left, var(--timeline-failure) 50%, transparent 50%);
}
.flag.s {
  width: 6px;
  height: 6px;
}
.flag.m {
  width: 9px;
  height: 9px;
}
.flag.l {
  width: 12px;
  height: 12px;
}
.sample {
  position: relative;
  overflow: hidden;
}
.counts .sample,
.legend .sample {
  width: 13px;
  height: 13px;
  border-radius: 3px;
}
.future {
  background: transparent;
  box-shadow: inset 0 0 0 1px color-mix(in srgb, var(--timeline-future) 55%, var(--border-strong));
}
.legend {
  display: flex;
  justify-content: center;
  flex-wrap: wrap;
  gap: 12px;
  font-size: 11.5px;
  font-variant-numeric: tabular-nums;
  color: var(--text-3);
}
.empty-state {
  height: 274px;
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
.empty-mark {
  color: var(--text-2);
  font-size: 22px;
  line-height: 1;
}
@media (max-width: 767px) {
  .wrap { overflow-x: auto; padding-bottom: 4px; scrollbar-width: thin; }
  .wrap::after {
    content: '左右滑动查看更多';
    align-self: center;
    padding: 3px 8px;
    border-radius: 999px;
    color: var(--text-3);
    background: color-mix(in srgb, var(--surface-raised) 86%, transparent);
    font-size: 11px;
    pointer-events: none;
  }
}
@media (max-width: 390px) {
  .empty-state { height: 252px; }
}
</style>
