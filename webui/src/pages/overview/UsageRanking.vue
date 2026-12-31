<script setup lang="ts">
import { computed, ref } from 'vue'
import type { StatsBreakdownData } from '@/api/types'
import Card from '@/components/ui/Card.vue'
import Segmented from '@/components/ui/Segmented.vue'
import ProviderIcon from '@/components/ProviderIcon.vue'
import { channelName } from '@/stores/catalog'
import { channelProvider } from '@/utils/providers'
import { goPage, openApiKey, openChannel, openModel } from '@/links'
import { compact, integer, usd } from '@/utils/format'
import { inView, RANK_VIEWS, UNKNOWN_KEYS, VIEW_NAME, type RankView } from '@/pages/analytics/metrics'
import { ov } from './data'
import { pctText, promptOf, successRateOf } from './metrics'

defineProps<{ ready: boolean }>()

const view = ref<RankView>('model')

/** Today's top spenders of the chosen kind, by amount. */
const list = computed(() => {
  const source: StatsBreakdownData[] = view.value === 'model' ? ov.models : view.value === 'apiKey' ? ov.apiKeys : ov.channels
  const rows = source
    .filter((r) => !UNKNOWN_KEYS.has(r.key) && inView(view.value, r.key) && r.metrics.total > 0)
    .sort((a, b) => b.metrics.costTicks - a.metrics.costTicks || b.metrics.total - a.metrics.total)
    .slice(0, 8)
  const top = Math.max(...rows.map((r) => r.metrics.costTicks), 1)
  return rows.map((r) => ({ ...r, share: r.metrics.costTicks / top, owner: view.value === 'model' ? (r.channels?.[0] ?? null) : null }))
})
const byChannel = computed(() => view.value === 'oauth' || view.value === 'api')

function open(key: string): void {
  if (view.value === 'model') openModel(key)
  else if (view.value === 'apiKey') openApiKey(key)
  else openChannel(key)
}
</script>

<template>
  <Card title="用量排行（今日 · 按金额）">
    <template #actions>
      <button class="more" @click="goPage('/analytics', { period: 'today', dimension: view })">查看全部</button>
    </template>
    <Segmented v-model="view" size="sm" :options="RANK_VIEWS" class="tabs" />
    <div class="list">
      <button v-for="(r, i) in list" :key="r.key" class="item" @click="open(r.key)">
        <span class="rank" :class="`r${i + 1}`">{{ i + 1 }}</span>
        <div class="main">
          <div class="top">
            <span v-if="byChannel" class="who">
              <ProviderIcon :provider="channelProvider(r.key)" :size="15" />
              <span class="name">{{ channelName(r.key) }}</span>
            </span>
            <span v-else class="name" :class="{ mono: view === 'model' }">{{ r.key }}</span>
            <b class="cost num">{{ usd(r.metrics.costTicks) }}</b>
          </div>
          <div class="bar"><span :style="{ width: `${Math.max(r.share * 100, 2)}%` }" /></div>
          <div class="meta">
            <span>{{ integer(r.metrics.total) }} 次 · {{ pctText(successRateOf(r.metrics)) }}</span>
            <span>Token ↑{{ compact(promptOf(r.metrics)) }} ↓{{ compact(r.metrics.outputTokens) }}</span>
            <span v-if="r.owner" class="owner">
              <ProviderIcon :provider="channelProvider(r.owner.key)" :size="13" />
              {{ channelName(r.owner.key) }}
            </span>
          </div>
        </div>
      </button>
      <p v-if="ready && !list.length" class="empty">今天还没有{{ VIEW_NAME[view] }}产生请求</p>
    </div>
  </Card>
</template>

<style scoped>
.list {
  flex: 1;
  min-height: 0;
  display: flex;
  flex-direction: column;
  gap: 8px;
  overflow-y: auto;
  overflow-x: hidden;
  margin: 0 -8px;
}
.item {
  display: flex;
  align-items: flex-start;
  gap: 12px;
  padding: 12px;
  border: 1px solid color-mix(in srgb, var(--accent) 18%, var(--border));
  border-radius: var(--radius-lg);
  background: color-mix(in srgb, var(--surface-raised) 70%, transparent);
  box-shadow: var(--shadow-sm);
  text-align: left;
  cursor: pointer;
  transition: background .2s ease, border-color .2s ease, transform .2s ease, box-shadow .2s ease;
}
.item:hover {
  background: color-mix(in srgb, var(--surface-hover) 88%, var(--accent-soft));
  border-color: color-mix(in srgb, var(--accent-line) 72%, var(--border));
  box-shadow: var(--shadow-md);
  transform: translateY(-1px);
}
.rank {
  /* Five semantic palette families keep badge contrast under every theme. */
  --rank-gold: var(--rome-primary-solid);
  --rank-silver: var(--accent);
  --rank-bronze: var(--text-2);
  --rank-neutral: color-mix(in srgb, var(--accent-soft) 72%, var(--fill-2));
  --rank-contrast: var(--rome-primary-contrast);
  --rank-bg: var(--rank-neutral);
  --rank-fg: var(--text);
  --rank-edge: var(--accent-line);
  display: grid;
  place-items: center;
  width: 22px;
  height: 22px;
  flex-shrink: 0;
  border-radius: 6px;
  font-size: 12px;
  font-weight: 700;
  color: var(--rank-fg);
  background: var(--rank-bg);
  border: 1px solid var(--rank-edge);
}
.rank.r1 {
  --rank-bg: var(--rank-gold);
  --rank-fg: var(--rank-contrast);
  --rank-edge: var(--rank-gold);
}
.rank.r2 {
  --rank-bg: var(--rank-silver);
  --rank-fg: var(--text-inverse);
  --rank-edge: var(--rank-silver);
}
.rank.r3 {
  --rank-bg: var(--rank-bronze);
  --rank-fg: var(--surface-solid);
  --rank-edge: var(--rank-bronze);
}
.item:focus-visible,
.more:focus-visible {
  outline: 2px solid var(--accent);
  outline-offset: 3px;
}
.main {
  flex: 1;
  min-width: 0;
  display: flex;
  flex-direction: column;
  gap: 5px;
}
.top {
  display: flex;
  align-items: baseline;
  gap: 8px;
}
.name {
  flex: 1;
  min-width: 0;
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
  font-size: 13px;
  font-weight: 600;
}
.cost {
  font-size: 15px;
  letter-spacing: -0.02em;
}
.bar {
  height: 5px;
  border-radius: 3px;
  background: var(--track);
  overflow: hidden;
}
.bar span {
  display: block;
  height: 100%;
  border-radius: 3px;
  background: linear-gradient(90deg, var(--chart-primary, var(--accent)), color-mix(in srgb, var(--accent) 68%, var(--accent-soft)));
  box-shadow: 0 0 10px color-mix(in srgb, var(--accent) 34%, transparent);
}
.meta {
  display: flex;
  flex-wrap: wrap;
  gap: 2px 10px;
  font-size: 11.5px;
  color: var(--text-3);
}
.meta span:nth-child(2) { color: var(--text-green); }
.owner {
  display: inline-flex;
  align-items: center;
  gap: 4px;
  max-width: 180px;
  overflow: hidden;
  white-space: nowrap;
  color: var(--text-3);
}
.tabs {
  align-self: flex-start;
  margin-bottom: 8px;
}
.who {
  flex: 1;
  min-width: 0;
  display: inline-flex;
  align-items: center;
  gap: 6px;
}
.who :deep(.pi),
.owner :deep(.pi) {
  flex: 0 0 auto;
}
.more {
  font-size: 12.5px;
  color: var(--accent);
}
.empty {
  padding: 40px 0;
  text-align: center;
  color: var(--text-3);
}
</style>
