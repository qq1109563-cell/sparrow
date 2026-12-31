<script setup lang="ts">
import { computed } from 'vue'
import Card from '@/components/ui/Card.vue'
import { compact, pct } from '@/utils/format'
import { ui } from '@/stores/ui'
import { hasUsageData, type Metrics } from './metrics'

const props = defineProps<{ m: Metrics | null; ready: boolean }>()

const parts = computed(() => {
  void ui.dark
  void ui.palette
  const m = props.m
  const rows = [
    { key: 'read', label: '缓存读', value: m?.cacheReadTokens ?? 0, color: 'var(--orange)' },
    { key: 'input', label: '输入（未缓存）', value: m?.inputTokens ?? 0, color: 'var(--blue)' },
    { key: 'write', label: '缓存写', value: m?.cacheCreationTokens ?? 0, color: 'var(--chart-primary, var(--accent))' },
    { key: 'output', label: '输出', value: m?.outputTokens ?? 0, color: 'var(--green)' },
  ]
  const total = rows.reduce((a, r) => a + r.value, 0)
  return { total, rows: rows.map((r) => ({ ...r, share: total ? r.value / total : 0 })) }
})
</script>

<template>
  <Card title="Token 构成 · 今日">
    <div v-if="ready && hasUsageData(m)" class="wrap">
      <div class="total">
        <span>总量</span>
        <b class="num">{{ ready ? compact(parts.total) : '—' }}</b>
      </div>
      <div
        v-for="r in parts.rows"
        :key="r.key"
        class="row"
        :title="`${r.label} · ${compact(r.value)} · ${pct(r.share)}`"
        :aria-label="`${r.label}，${compact(r.value)}，占比 ${pct(r.share)}`"
      >
        <div class="line">
          <span class="lab"><i :style="{ background: r.color }" />{{ r.label }}</span>
          <span class="val num">{{ compact(r.value) }}</span>
          <span class="pct num">{{ pct(r.share) }}</span>
        </div>
        <div class="bar"><span :style="{ width: `${Math.max(r.share * 100, r.value ? 1 : 0)}%`, background: r.color }" /></div>
      </div>
    </div>
    <div v-else class="empty-state" role="status">
      <span class="empty-mark" aria-hidden="true">◌</span>
      <span>{{ ready ? '暂无 Token 数据' : '加载中…' }}</span>
    </div>
  </Card>
</template>

<style scoped>
.wrap {
  height: 274px;
  display: flex;
  flex-direction: column;
  justify-content: space-between;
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
  font-size: 24px;
  line-height: 1;
}
.total {
  display: flex;
  align-items: baseline;
  justify-content: space-between;
  padding-bottom: 10px;
  border-bottom: 1px solid var(--hairline);
  font-size: 12px;
  color: var(--text-3);
}
.total b {
  font-size: 28px;
  letter-spacing: -0.04em;
  font-weight: 700;
  color: var(--text);
}
.row {
  display: flex;
  flex-direction: column;
  gap: 7px;
  border-radius: 10px;
  transition: background 160ms ease, transform 160ms ease;
}
.row:hover {
  background: color-mix(in srgb, var(--rome-glass-highlight) 44%, transparent);
  transform: translateX(2px);
}
.line {
  display: flex;
  align-items: center;
  gap: 8px;
  font-size: 13px;
  font-variant-numeric: tabular-nums;
  font-feature-settings: 'tnum' 1;
}
.lab {
  flex: 1;
  display: inline-flex;
  align-items: center;
  gap: 7px;
  color: var(--text-2);
}
.lab i {
  width: 8px;
  height: 8px;
  border-radius: 2px;
}
.val {
  font-weight: 650;
}
.pct {
  width: 48px;
  text-align: right;
  font-size: 12px;
  color: var(--text-3);
}
@media (max-width: 390px) {
  .wrap,
  .empty-state { height: 252px; }
  .line { gap: 6px; font-size: 12px; }
  .pct { width: 44px; }
}
.bar {
  height: 8px;
  border-radius: 4px;
  background: var(--track);
  overflow: hidden;
}
.bar span {
  display: block;
  height: 100%;
  border-radius: 3px;
  transition: width 240ms ease, filter 160ms ease;
}
.row:hover .bar span {
  filter: saturate(1.15) brightness(1.04);
}
@media (prefers-reduced-motion: reduce) {
  .row,
  .bar span {
    transition: none;
  }
}
</style>
