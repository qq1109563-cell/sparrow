<script setup lang="ts">
import { computed, onBeforeUnmount, onMounted, ref } from 'vue'
import type { Schemas } from '@/api/client'
import { Plus } from '@lucide/vue'
import Card from '@/components/ui/Card.vue'
import ProviderIcon from '@/components/ProviderIcon.vue'
import { goPage, openAccount } from '@/links'
import { compact, dollars, integer, pctValue, relative, usd } from '@/utils/format'
import { ov } from './data'
import { accountState, countdown, quotaLabel, remainingAmount } from '@/pages/oauth/meta'
import { accountPauseSummary } from '@/pages/oauth/facts'
import OAuthPauseSummary from '@/components/OAuthPauseSummary.vue'
import { usageTimeText, usageTimeTitle } from '@/utils/oauthPause'

defineProps<{ ready: boolean }>()

type Item = Schemas['OAuthUsageItemData']

const now = ref(Date.now())
let tick: number | undefined
onMounted(() => (tick = window.setInterval(() => (now.value = Date.now()), 60_000)))
onBeforeUnmount(() => window.clearInterval(tick))

function remaining(i: Item): number | null {
  if (i.remainingPercent != null) return i.remainingPercent
  if (i.usedPercent != null) return 100 - i.usedPercent
  return null
}

function valueText(i: Item): string {
  const v = i.remaining ?? i.used
  if (v == null) return i.note || ''
  if (i.unit === 'usd') return dollars(v)
  return compact(v)
}

const rows = computed(() => {
  const today = new Map(ov.channels.map((r) => [r.key, r.metrics]))
  return ov.accounts
    .map((a) => {
      const m = today.get(`oauth:${a.accountId}`)
      const items = (a.card?.usageSections || []).flatMap((s) => s.items.map((it) => ({ ...it, label: quotaLabel(s, it) })))
      const bars = items.filter((i) => remaining(i) != null).slice(0, 6)
      const values = items.filter((i) => remaining(i) == null && (i.remaining != null || i.used != null)).slice(0, 2)
      return {
        a,
        requests: m?.total ?? 0,
        cost: m?.costTicks ?? 0,
        pause: accountPauseSummary(a, now.value),
        status: accountState(a),
        bars,
        values,
        fetchedAt: a.card?.usageFetchedAt ?? null,
      }
    })
})
</script>

<template>
  <Card title="OAuth 账号额度" subtitle="余额、窗口额度与状态">
    <template #actions>
      <button class="more" @click="goPage('/oauth')">全部账号</button>
    </template>
    <div class="list">
      <button v-for="r in rows" :key="r.a.accountId" class="item" @click="openAccount(r.a.accountId, r.a.displayName)">
        <div class="head">
          <ProviderIcon :provider="r.a.provider" :size="22" />
          <div class="who">
            <div class="l1">
              <span class="name truncate">{{ r.a.displayName }}</span>
              <span v-if="r.status.key !== 'available'" class="tag" :class="r.status.tone">{{ r.status.label }}</span>
            </div>
            <span class="plan truncate">{{ r.a.card?.plan.label || r.a.provider }}</span>
          </div>
          <div class="use num" title="今日用量">
            <b>{{ usd(r.cost) }}</b>
            <span>今日 {{ integer(r.requests) }} 次</span>
          </div>
        </div>
        <OAuthPauseSummary v-if="r.pause" :status="r.pause" />
        <div v-if="r.bars.length || r.values.length" class="quota">
          <div v-for="(q, i) in r.bars" :key="i" class="q">
            <span class="ql">{{ q.label }}</span>
            <span class="qbar">
              <span
                :style="{ width: `${Math.max(0, Math.min(100, remaining(q) ?? 0))}%` }"
                :class="(remaining(q) ?? 0) < 15 ? 'r' : (remaining(q) ?? 0) < 40 ? 'o' : 'g'"
              />
            </span>
            <span class="qv num">剩 {{ pctValue(remaining(q) ?? 0) }}</span>
            <span class="qr" :title="usageTimeTitle(q)">{{ usageTimeText(q, at => countdown(at, now)) || remainingAmount(q) }}</span>
          </div>
          <div v-if="r.values.length" class="vals">
            <span v-for="(v, i) in r.values" :key="i">{{ v.label }} <b class="num" :title="usageTimeTitle(v)">{{ valueText(v) }}</b></span>
          </div>
        </div>
        <p v-else class="noq">{{ r.fetchedAt ? `额度更新于 ${relative(r.fetchedAt)}，无额度窗口` : '尚未获取额度数据' }}</p>
      </button>
      <div v-if="ready && !rows.length" class="empty-state" role="status">
        <span class="empty-mark" aria-hidden="true">—</span>
        <p>尚未配置 OAuth 账号</p>
        <button class="empty-action" @click.stop="goPage('/oauth')"><Plus /> 去添加 OAuth 账户</button>
      </div>
    </div>
  </Card>
</template>

<style scoped>
.list {
  flex: 1;
  min-height: 0;
  display: flex;
  flex-direction: column;
  gap: 10px;
  overflow-y: auto;
  overflow-x: hidden;
  margin: 0 -8px;
  scrollbar-width: thin;
}
.item {
  display: flex;
  flex-direction: column;
  gap: 10px;
  padding: 12px;
  border: 1px solid color-mix(in srgb, var(--accent) 18%, var(--border));
  border-radius: var(--radius-lg);
  background: color-mix(in srgb, var(--surface-raised) 70%, transparent);
  box-shadow: var(--shadow-sm);
  text-align: left;
  transition: background .2s ease, border-color .2s ease, transform .2s ease, box-shadow .2s ease;
  cursor: pointer;
  box-shadow: inset 0 1px 0 var(--glass-specular), var(--shadow-sm);
  backdrop-filter: blur(var(--glass-blur, 12px));
}
.item + .item {
  border-top: 1px solid color-mix(in srgb, var(--border) 62%, transparent);
}
.item:hover {
  background: color-mix(in srgb, var(--surface-hover) 88%, var(--accent-soft));
  border-color: color-mix(in srgb, var(--accent-line) 72%, var(--border));
  box-shadow: var(--shadow-md);
  transform: translateY(-1px);
}
.item:focus-visible,
.more:focus-visible {
  outline: 2px solid var(--accent);
  outline-offset: 3px;
}
.head {
  display: flex;
  align-items: center;
  gap: 8px;
  min-width: 0;
}
.who {
  flex: 1;
  min-width: 0;
  display: flex;
  flex-direction: column;
}
.l1 {
  display: flex;
  align-items: center;
  gap: 6px;
  min-width: 0;
}
.name {
  font-size: 13px;
  font-weight: 600;
  min-width: 0;
}
.plan {
  font-size: 11.5px;
  color: var(--text-3);
  min-width: 0;
}
.use {
  flex-shrink: 0;
  display: flex;
  flex-direction: column;
  align-items: flex-end;
  font-size: 11.5px;
  color: var(--text-3);
}
.use b {
  font-size: 15px;
  letter-spacing: -0.02em;
  color: var(--text);
}
.tag {
  flex-shrink: 0;
  padding: 0 6px;
  border-radius: 999px;
  font-size: 11px;
  font-weight: 650;
  border: 1px solid color-mix(in srgb, currentColor 28%, transparent);
}
.tag.red {
  color: var(--text-red);
  background: color-mix(in srgb, var(--red) 20%, var(--surface-raised));
}
.tag.orange {
  color: var(--text-orange);
  background: color-mix(in srgb, var(--orange) 20%, var(--surface-raised));
}
.tag.neutral {
  color: var(--text-3);
  background: color-mix(in srgb, var(--fill-2) 86%, var(--surface-raised));
}
/* One grid per account, so its bars line up whatever the widths of their texts. */
.quota {
  display: grid;
  grid-template-columns: 58px minmax(0, 1fr) auto auto;
  align-items: center;
  gap: 4px 8px;
  padding: 8px 0 0 30px;
  border-top: 1px solid color-mix(in srgb, var(--border) 56%, transparent);
  font-size: 11.5px;
}
.q {
  display: contents;
}
.vals {
  grid-column: 1 / -1;
}
.ql {
  color: var(--text-2);
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
}
.qbar {
  height: 7px;
  border-radius: 3px;
  background: color-mix(in srgb, var(--accent) 18%, var(--track));
  box-shadow: inset 0 0 0 1px color-mix(in srgb, var(--accent-line) 64%, var(--border-strong));
  overflow: hidden;
}
.qbar span {
  display: block;
  height: 100%;
  border-radius: 3px;
  background: var(--chart-primary, var(--accent));
}
.qbar .g {
  background: var(--green);
  box-shadow: 0 0 8px color-mix(in srgb, var(--green) 32%, transparent);
}
.qbar .o {
  background: var(--orange);
  box-shadow: 0 0 8px color-mix(in srgb, var(--orange) 32%, transparent);
}
.qbar .r {
  background: var(--red);
  box-shadow: 0 0 8px color-mix(in srgb, var(--red) 32%, transparent);
}
.qv {
  font-weight: 650;
  text-align: right;
  white-space: nowrap;
}
.qr {
  color: var(--text-3);
  text-align: right;
  white-space: nowrap;
}
.vals {
  display: flex;
  flex-wrap: wrap;
  gap: 4px 14px;
  font-size: 11.5px;
  color: var(--text-2);
}
.noq {
  padding-left: 30px;
  font-size: 11.5px;
  color: var(--text-3);
}
.more {
  font-size: 12.5px;
  color: var(--accent);
}
.empty-state {
  display: grid;
  place-items: center;
  gap: 8px;
  padding: 34px 16px;
  border: 1px dashed color-mix(in srgb, var(--rome-glass-border) 80%, transparent);
  border-radius: var(--radius-lg);
  background: color-mix(in srgb, var(--surface-sunken) 42%, transparent);
  text-align: center;
  color: var(--text-3);
}
.empty-state p {
  margin: 0;
}
.empty-mark {
  color: var(--text-2);
  font-size: 22px;
  line-height: 1;
}
.empty-action {
  display: inline-flex;
  align-items: center;
  gap: 6px;
  min-height: 30px;
  padding: 0 11px;
  border: 1px solid color-mix(in srgb, var(--accent) 34%, var(--border));
  border-radius: 999px;
  color: var(--rome-primary-contrast);
  background: var(--rome-primary-solid);
  font-size: 12px;
  font-weight: 650;
}
.empty-action:hover {
  background: var(--rome-primary-hover);
}
.empty-action:focus-visible {
  outline: 2px solid var(--accent);
  outline-offset: 3px;
}
.empty-action :deep(svg) {
  width: 14px;
  height: 14px;
}
@media (max-width: 767px) {
  .list { overflow-x: auto; padding-bottom: 4px; }
  .item { min-width: 340px; }
  .list::after {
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
</style>
