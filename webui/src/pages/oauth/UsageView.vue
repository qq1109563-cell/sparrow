<script setup lang="ts">
import { computed } from 'vue'
import { pctValue } from '@/utils/format'
import Meter from '@/components/ui/Meter.vue'
import { localUsageLine } from './channelStats'
import { usageTimeText, usageTimeTitle } from '@/utils/oauthPause'
import { countdown, noteLabel, num, quotaLabel, remainingAmount, sectionTitle, usageValue, WINDOW_LABEL, windowName, type UsageItem, type UsageSection, type UsageWindow } from './meta'

const props = withDefaults(
  defineProps<{
    sections?: UsageSection[] | null
    /** Legacy 5h / 7d / 30d windows; used when the server sent no sections. */
    windows?: UsageWindow[] | null
    compact?: boolean
    now: number
    /** Max rows in compact mode. */
    limit?: number
  }>(),
  { limit: 4 },
)

const list = computed<UsageSection[]>(() => {
  if (props.sections?.length) return props.sections
  const items: UsageItem[] = (Array.isArray(props.windows) ? props.windows : [])
    .filter((w) => num(w.usedPercent) !== null)
    .map((w) => ({ label: WINDOW_LABEL[w.name] || w.name, usedPercent: w.usedPercent, resetsAt: w.resetsAt }))
  return items.length ? [{ id: 'windows', title: '用量窗口', items }] : []
})

interface Row {
  key: string
  label: string
  item: UsageItem
  pct: number | null
}
/** Compact: percent rows first (they are what the card is for), then a value row or two. */
const compactRows = computed<Row[]>(() => {
  const pctRows: Row[] = []
  const valueRows: Row[] = []
  for (const s of list.value) {
    for (const [i, it] of s.items.entries()) {
      const pct = num(it.usedPercent)
      const label = quotaLabel(s, it)
      const row = { key: `${s.id}-${i}`, label, item: it, pct }
      if (pct !== null) pctRows.push(row)
      else if (usageValue(it) || it.note) valueRows.push(row)
    }
  }
  return [...pctRows, ...valueRows].slice(0, props.limit)
})
const hidden = computed(() => {
  let n = 0
  for (const s of list.value) for (const it of s.items) if (num(it.usedPercent) !== null || usageValue(it) || it.note) n++
  return Math.max(0, n - compactRows.value.length)
})

function reset(it: UsageItem): string {
  return usageTimeText(it, at => countdown(at, props.now))
}
function note(it: UsageItem): string {
  if (it.note === 'resetsAt=最近到期') return '最近到期'
  return noteLabel(it.note)
}
/** What went through Sparrow inside this upstream window: tokens, cache, speed and cost. */
function tone(left: number): string {
  return left < 15 ? 'r' : left < 40 ? 'o' : ''
}
function remainingPercent(used: unknown): number {
  const value = typeof used === 'number' && Number.isFinite(used) ? used : 0
  return Math.min(100, Math.max(0, 100 - value))
}
function localLine(it: UsageItem): string {
  return localUsageLine(it.local, it)
}
</script>

<template>
  <div class="uv" :class="{ compact }">
    <template v-if="compact">
      <template v-for="r in compactRows" :key="r.key">
        <div v-if="r.pct !== null" class="win">
          <div class="wh">
            <span class="k-wrap">
              <span class="k truncate" :title="r.label">{{ r.label }}</span>
            </span>
            <span class="v">剩余 <b class="mono" :class="tone(remainingPercent(r.pct))">{{ pctValue(remainingPercent(r.pct)) }}</b><template v-if="remainingAmount(r.item)"> · {{ remainingAmount(r.item) }}</template><template v-if="reset(r.item)"> · {{ reset(r.item) }}</template></span>
          </div>
          <Meter :value="remainingPercent(r.pct)" remaining />
          <p v-if="localLine(r.item)" class="loc mono">{{ localLine(r.item) }}</p>
        </div>
        <div v-else class="vrow">
          <span class="k truncate" :title="r.label">{{ r.label }}</span>
          <span class="text truncate">{{ usageValue(r.item) }}<span v-if="r.item.note" class="faint">{{ usageValue(r.item) ? ' · ' : '' }}{{ note(r.item) }}</span><span v-if="reset(r.item)" class="faint"> · {{ reset(r.item) }}</span></span>
        </div>
      </template>
      <p v-if="hidden" class="more">另有 {{ hidden }} 项明细，打开详情查看</p>
    </template>

    <template v-else>
      <section v-for="s in list" :key="s.id" class="sec">
        <p class="st">{{ sectionTitle(s) }}</p>
        <template v-for="(it, i) in s.items" :key="i">
          <div v-if="num(it.usedPercent) !== null" class="win">
            <div class="wh">
              <span class="k-wrap">
                <span class="k" :title="it.label">{{ windowName(it.label) }}</span>
              </span>
              <span class="v" :title="usageTimeTitle(it)">剩余 <b class="mono" :class="tone(remainingPercent(it.usedPercent))">{{ pctValue(remainingPercent(it.usedPercent)) }}</b><template v-if="remainingAmount(it)"> · {{ remainingAmount(it) }}</template><template v-if="reset(it)"> · {{ reset(it) }}</template></span>
            </div>
            <Meter :value="remainingPercent(it.usedPercent)" remaining />
            <p v-if="localLine(it)" class="loc mono">{{ localLine(it) }}</p>
            <p v-if="(!remainingAmount(it) && usageValue(it)) || it.note" class="sub">
              <template v-if="!remainingAmount(it)">{{ usageValue(it) }}</template><template v-if="it.note"><template v-if="!remainingAmount(it) && usageValue(it)"> · </template>{{ note(it) }}</template>
            </p>
          </div>
          <div v-else class="vrow">
            <span class="k" :title="it.label">{{ windowName(it.label) }}</span>
            <span class="text">
              {{ usageValue(it) }}<template v-if="it.note"><template v-if="usageValue(it)"> · </template><span class="muted">{{ note(it) }}</span></template>
              <template v-if="!usageValue(it) && !it.note">—</template>
            </span>
            <span v-if="it.resetsAt" class="r" :title="usageTimeTitle(it)">{{ reset(it) }}</span>
          </div>
        </template>
      </section>
    </template>
  </div>
</template>

<style scoped>
.uv {
  display: flex;
  flex-direction: column;
  gap: 12px;
  min-width: 0;
}
.win {
  display: flex;
  flex-direction: column;
  gap: 7px;
  padding: 9px 10px 10px;
  border-radius: 16px;
  background: color-mix(in srgb, var(--fill-3) 72%, transparent);
  box-shadow: inset 0 1px 0 color-mix(in srgb, white 32%, transparent);
  min-width: 0;
}
.win :deep(.meter) {
  height: 9px;
  border: 1px solid color-mix(in srgb, var(--border) 70%, transparent);
  box-shadow: inset 0 1px 2px color-mix(in srgb, black 8%, transparent);
}
.wh {
  display: flex;
  flex-wrap: wrap;
  align-items: baseline;
  justify-content: space-between;
  gap: 2px 10px;
  font-size: 12px;
}
.k-wrap {
  display: inline-flex;
  align-items: center;
  gap: 5px;
  min-width: 0;
  max-width: 100%;
  flex-shrink: 0;
}
.k {
  color: var(--text-2);
  min-width: 0;
}
.v {
  margin-left: auto;
  font-size: 11.5px;
  font-variant-numeric: tabular-nums;
  color: var(--text-3);
  text-align: right;
  min-width: 0;
  white-space: nowrap;
}
.v b {
  font-size: 13px;
  font-weight: 650;
  color: var(--text);
}
.v b.o {
  color: var(--text-orange);
}
.v b.r {
  color: var(--text-red);
}
.loc {
  font-size: 11px;
  color: var(--text-3);
}
.sub {
  font-size: 11px;
  color: var(--text-3);
}
.vrow {
  display: grid;
  grid-template-columns: minmax(56px, 104px) minmax(0, 1fr) auto;
  align-items: baseline;
  gap: 8px;
  font-size: 12px;
  padding: 8px 10px;
  border-radius: 14px;
  background: color-mix(in srgb, var(--fill-3) 52%, transparent);
}
.compact .vrow {
  grid-template-columns: 78px minmax(0, 1fr);
  font-size: 11.5px;
}
.text {
  font-variant-numeric: tabular-nums;
  min-width: 0;
}
.r {
  font-size: 11px;
  color: var(--text-3);
  white-space: nowrap;
  font-variant-numeric: tabular-nums;
}
.more {
  font-size: 11px;
  color: var(--text-3);
}
.uv:not(.compact) {
  gap: 14px;
}
.sec {
  display: flex;
  flex-direction: column;
  gap: 12px;
  padding: 14px;
  border-radius: 20px;
  background: color-mix(in srgb, var(--surface-raised) 64%, transparent);
  box-shadow: inset 0 1px 0 color-mix(in srgb, white 42%, transparent), inset 0 0 0 0.5px var(--hairline);
  -webkit-backdrop-filter: blur(16px) saturate(125%);
  backdrop-filter: blur(16px) saturate(125%);
  min-width: 0;
}
.st {
  font-size: 11.5px;
  font-weight: 600;
  color: var(--text-2);
}
@media (max-width: 460px) {
  .v {
    width: 100%;
    margin-left: 0;
    text-align: left;
  }
  .wh {
    gap: 4px;
  }
  .vrow {
    grid-template-columns: minmax(64px, 34%) minmax(0, 1fr);
  }
  .vrow .r {
    grid-column: 2;
  }
}
.uv:not(.compact) .k {
  word-break: break-word;
}

/* Quota windows are the focal point of OAuth cards, so keep the meter readable on both skies. */
.win {
  border: 1px solid color-mix(in srgb, var(--accent) 14%, transparent);
  background: linear-gradient(145deg, color-mix(in srgb, var(--rome-glass) 72%, transparent), color-mix(in srgb, var(--accent-soft) 46%, var(--fill-3)));
  box-shadow: var(--glass-specular), 0 8px 20px color-mix(in srgb, var(--accent) 7%, transparent);
}
.win :deep(.meter) {
  height: 10px;
  border-color: color-mix(in srgb, var(--accent) 18%, var(--border));
  background: color-mix(in srgb, var(--track) 78%, var(--rome-glass));
}
.vrow {
  border: 1px solid color-mix(in srgb, var(--accent) 10%, transparent);
  background: color-mix(in srgb, var(--rome-glass) 64%, var(--accent-soft));
}
.sec {
  border: 1px solid var(--glass-border);
  background: color-mix(in srgb, var(--rome-glass) 76%, var(--accent-soft));
  box-shadow: var(--glass-specular), var(--shadow-sm);
}
.st {
  color: var(--accent);
  letter-spacing: .02em;
}
</style>
