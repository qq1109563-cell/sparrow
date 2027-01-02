<script setup lang="ts">
import { computed, defineAsyncComponent, onBeforeUnmount, onMounted, reactive, ref, watch } from 'vue'
import { Activity, CircleCheck, Coins, DatabaseZap, Inbox, Layers, RefreshCw, Settings2, Timer, TriangleAlert, UsersRound, Waypoints, Zap } from '@lucide/vue'
import { onEvent } from '@/api/events'
import type { RequestLogData, TimeSeriesData } from '@/api/types'
import { catalog } from '@/stores/catalog'
import { ui } from '@/stores/ui'
import { live, qps, seedQps } from '@/stores/live'
import { api } from '@/api/client'
import { goPage } from '@/links'
import { clock, compact, integer, ms, usd } from '@/utils/format'
import StatTile from '@/components/ui/StatTile.vue'
import Btn from '@/components/ui/Btn.vue'
import Disclosure from '@/components/ui/Disclosure.vue'
import RomeBanner from '@/components/rome/RomeBanner.vue'
import TrafficTrend from './TrafficTrend.vue'
import OnboardingCard from './OnboardingCard.vue'
import { hasApiKey, hasRequests, hasSuccessRequest, hasUpstream, isZeroData, loadOverview, ov, partialError } from './data'
import { cacheShare, outcomeLine, pctText, promptOf, successRateOf, tpsText, type Metrics } from './metrics'
import { deltas, sparks as compareSparks } from '@/utils/compare'

const HealthTimeline = defineAsyncComponent(() => import('./HealthTimeline.vue'))
const TokenMix = defineAsyncComponent(() => import('./TokenMix.vue'))
const UsageRanking = defineAsyncComponent(() => import('./UsageRanking.vue'))
const ChannelHealth = defineAsyncComponent(() => import('./ChannelHealth.vue'))
const AccountQuota = defineAsyncComponent(() => import('./AccountQuota.vue'))
const FamilyTable = defineAsyncComponent(() => import('./FamilyTable.vue'))

const detailsOpen = ref(ui.isExpert)
watch(() => ui.isExpert, expert => { detailsOpen.value = expert })

const dismissKey = 'sparrow.onboarding.dismissed'
const dismissed = ref(false)
try { dismissed.value = localStorage.getItem(dismissKey) === '1' } catch { /* Storage is optional. */ }
const reopened = ref(false)
const expanded = ref<boolean | null>(null)
const complete = computed(() => hasUpstream.value && hasApiKey.value && hasSuccessRequest.value)
const setupPending = computed(() => ov.ready && !hasRequests.value && (!hasUpstream.value || !hasApiKey.value))
const running = computed(() => ov.ready && (hasRequests.value || (hasUpstream.value && hasApiKey.value)))
const showGuide = computed(() => reopened.value || (!dismissed.value && !complete.value && (isZeroData.value || running.value || setupPending.value)))
const keyError = computed(() => ov.ready && ov.apiKeyCount === null)

function setGuideVisible(visible: boolean) {
  dismissed.value = !visible
  reopened.value = visible
  expanded.value = visible ? true : null
  try {
    if (visible) localStorage.removeItem(dismissKey)
    else localStorage.setItem(dismissKey, '1')
  } catch { /* Keep the current choice in memory when storage is blocked. */ }
}

watch(complete, done => {
  if (done) {
    reopened.value = false
    expanded.value = null
  }
})

// Requests finished since the last summary snapshot (the summary is cached ~15 s server-side).
const delta = reactive({ total: 0, success: 0, error: 0, prompt: 0, output: 0, cacheRead: 0, cacheWrite: 0, cost: 0 })
const now = ref(Date.now())
const emptyDelta = () => ({ total: 0, success: 0, error: 0, prompt: 0, output: 0, cacheRead: 0, cacheWrite: 0, cost: 0 })

async function refresh(): Promise<void> {
  Object.assign(delta, emptyDelta())
  await loadOverview()
}

const off = onEvent('request.finished', ({ log }: { log: RequestLogData }) => {
  if (log.status === 'success') ov.sawSuccess = true
  if (!ov.summary) return
  delta.total += 1
  if (log.status === 'success') delta.success += 1
  else if (log.status === 'error') delta.error += 1
  delta.prompt += log.promptTokens
  delta.output += log.outputTokens
  delta.cacheRead += log.cacheReadTokens
  delta.cacheWrite += log.cacheCreationTokens
  delta.cost += log.billing?.costTicks ?? log.costTicks
})

let poll: number | undefined
let tick: number | undefined
onMounted(() => {
  refresh()
  if (!live.finished)
    api
      .get<TimeSeriesData>('/stats/timeseries', { range: '1h', bucket: 'minute' })
      .then((res) => seedQps(res.data.series.find((s) => s.key === 'total')?.points || [], res.data.bucketSeconds || 60))
      .catch(() => undefined)
  poll = window.setInterval(() => document.visibilityState === 'visible' && refresh(), 30_000)
  tick = window.setInterval(() => (now.value = Date.now()), 1000)
})
onBeforeUnmount(() => {
  off()
  window.clearInterval(poll)
  window.clearInterval(tick)
})

const m = computed<Metrics | null>(() => {
  const o = ov.summary?.overall
  if (!o) return null
  if (!delta.total) return o
  const total = o.total + delta.total
  const successCount = o.successCount + delta.success
  const promptTokens = promptOf(o) + delta.prompt
  const cacheReadTokens = o.cacheReadTokens + delta.cacheRead
  return {
    ...o,
    total,
    successCount,
    errorCount: o.errorCount + delta.error,
    outputTokens: o.outputTokens + delta.output,
    cacheReadTokens,
    cacheCreationTokens: o.cacheCreationTokens + delta.cacheWrite,
    costTicks: o.costTicks + delta.cost,
    promptTokens,
    cacheReadRatio: promptTokens ? cacheReadTokens / promptTokens : null,
    successRate: total ? successCount / total : null,
  }
})

const success = computed(() => successRateOf(m.value))
const successTone = computed(() => {
  const v = success.value
  if (v == null) return ''
  return v >= 0.99 ? 'green' : v >= 0.95 ? 'orange' : 'red'
})

/** Today's sparklines and the change against yesterday up to the same time. */
const sparks = computed(() => compareSparks(ov.compare))
const change = computed(() => deltas(ov.compare, 'today'))

const perMinute = computed(() => {
  void qps.version
  const n = qps.ok.length
  let s = 0
  for (let i = n - 60; i < n; i++) s += (qps.ok[i] || 0) + (qps.err[i] || 0)
  return s
})
const minuteSpark = computed(() => {
  void qps.version
  const out: number[] = []
  const n = qps.ok.length
  for (let i = n - 900; i < n; i += 60) {
    let s = 0
    for (let j = i; j < i + 60; j++) s += (qps.ok[j] || 0) + (qps.err[j] || 0)
    out.push(s)
  }
  return out
})
const waiting = computed(() => live.snapshot?.channelTotals.waiting ?? catalog.status?.concurrency.channelTotals.waiting ?? 0)

</script>

<template>
  <div class="ov" :class="{ 'is-loading': ov.loading && !ov.ready }" :aria-busy="ov.loading">
    <RomeBanner />
    <div class="sec-row">
      <div class="sec-heading">
        <h3 class="sec">今日概览</h3>
        <span class="clock num mono">{{ clock(now) }}</span>
      </div>
      <div class="sec-toolbar">
        <nav v-if="!isZeroData || !showGuide" class="quick-links" aria-label="常用入口">
          <Btn class="quick-link" size="sm" variant="ghost" title="账号" aria-label="账号" @click="goPage('/oauth')">
            <UsersRound aria-hidden="true" />
            <span class="quick-label">账号</span>
          </Btn>
          <Btn class="quick-link" size="sm" variant="ghost" title="API 渠道" aria-label="API 渠道" @click="goPage('/channels')">
            <Waypoints aria-hidden="true" />
            <span class="quick-label"><span class="quick-wide">API 渠道</span><span class="quick-compact">渠道</span></span>
          </Btn>
          <Btn class="quick-link quick-settings" size="sm" variant="ghost" title="系统设置" aria-label="系统设置" @click="goPage('/settings')">
            <Settings2 aria-hidden="true" />
            <span class="quick-label"><span class="quick-wide">系统设置</span><span class="quick-compact">设置</span></span>
          </Btn>
        </nav>
        <div class="sec-actions">
          <Btn class="guide-btn" size="sm" variant="ghost" :aria-expanded="showGuide" @click="setGuideVisible(!showGuide)">开箱指引</Btn>
          <Btn class="refresh-btn" size="sm" variant="secondary" :loading="ov.loading && ov.ready" @click="refresh"><RefreshCw /> 刷新</Btn>
        </div>
      </div>
    </div>
    <div v-if="ov.error || partialError || keyError" class="ov-alert" role="alert">
      <TriangleAlert aria-hidden="true" />
      <span>
        {{ ov.error || (partialError ? '部分概览指标加载失败，当前展示的数据可能不完整。' : '') }}
        {{ keyError ? '无法读取 API Key 数量，请检查权限或重试。' : '' }}
      </span>
      <Btn size="sm" variant="secondary" :loading="ov.loading" @click="refresh">重试</Btn>
    </div>
    <div v-if="!ov.ready" class="overview-skeleton" role="status" aria-label="正在加载概览">
      <div v-for="i in 4" :key="i" class="skeleton-tile" aria-hidden="true">
        <div class="skeleton-tile-head">
          <span class="skeleton-line skeleton-label" />
          <span class="skeleton-dot" />
        </div>
        <span class="skeleton-line skeleton-value" />
        <span class="skeleton-line skeleton-sub" />
      </div>
    </div>
    <OnboardingCard v-if="showGuide" :expanded="expanded ?? isZeroData"
      @update:expanded="expanded = $event" @dismiss="setGuideVisible(false)" />
    <template v-if="running">
      <section class="kpis">
        <StatTile label="今日请求" :icon="Inbox" tone="blue" :loading="!ov.ready" :value="m ? integer(m.total) : null"
          :sub="m ? outcomeLine(m) : ''" :spark="sparks.requests" :delta="change.requests" />
        <StatTile label="成功率" :icon="CircleCheck" tone="green" :loading="!ov.ready" :value="m ? pctText(success) : null"
          :value-tone="successTone" :sub="m ? `${integer(m.successCount)} / ${integer(m.total)}` : ''" :spark="sparks.success" :delta="change.success" />
        <StatTile label="Token" :icon="Layers" tone="purple" :loading="!ov.ready" :value="m ? compact(promptOf(m) + m.outputTokens) : null"
          :sub="m ? `读入 ${compact(promptOf(m))} · 写出 ${compact(m.outputTokens)}` : ''" :spark="sparks.tokens" :delta="change.tokens" />
        <StatTile label="今日金额" :icon="Coins" tone="orange" :loading="!ov.ready" :value="m ? usd(m.costTicks) : null"
          :sub="m ? (m.unpricedSuccess ? `未计价 ${integer(m.unpricedSuccess)} 次` : `实际 ${usd(m.actualCostTicks)} · 估算 ${usd(m.estimatedCostTicks)}`) : ''" :spark="sparks.cost" :delta="change.cost" />
      </section>
      <TrafficTrend :points="ov.hourly" :ready="ov.ready" />

      <Disclosure v-model:open="detailsOpen" title="详细监控与排行" summary="性能指标、渠道健康、用量排行与协议明细">
        <div v-if="detailsOpen" class="details">
          <section class="kpis">
            <StatTile label="缓存占比" :icon="DatabaseZap" tone="teal" :loading="!ov.ready" :value="m ? pctText(cacheShare(m)) : null"
              :sub="m ? `缓存读 ${compact(m.cacheReadTokens)} · 命中 ${integer(m.cacheHitRequests)} 次` : ''" :spark="sparks.cache" :delta="change.cache" />
            <StatTile label="首字" :icon="Timer" tone="cyan" :loading="!ov.ready" :value="m ? ms(m.averageFirstTokenMilliseconds) : null"
              :sub="m ? `总耗时 ${ms(m.averageTotalMilliseconds)} · 连接 ${ms(m.averageConnectMilliseconds)}` : ''" :spark="sparks.firstToken" :delta="change.firstToken" />
            <StatTile label="生成速度" :icon="Zap" tone="indigo" :loading="!ov.ready" :value="m ? tpsText(m.averageTokensPerSecond) : null"
              :sub="m ? `峰值 ${tpsText(m.maximumTokensPerSecond)} · 最低 ${tpsText(m.minimumTokensPerSecond)}` : ''" :spark="sparks.tps" :delta="change.tps" />
            <StatTile label="当前负载" :icon="Activity" tone="blue" :value="integer(perMinute)" unit="次/分"
              :sub="`进行中 ${live.inFlight.size} · 排队 ${waiting}`" :spark="minuteSpark" @click="goPage('/live')" />
          </section>

          <section class="row a">
            <HealthTimeline :points="ov.tenMinutes" :ready="ov.ready" />
            <TokenMix :m="m" :ready="ov.ready" />
          </section>

          <section class="row b">
            <UsageRanking :ready="ov.ready" />
            <ChannelHealth :ready="ov.ready" />
            <AccountQuota :ready="ov.ready" />
          </section>

          <FamilyTable :ready="ov.ready" />
        </div>
      </Disclosure>
    </template>
  </div>
</template>

<style scoped>
.ov {
  max-width: 1720px;
  margin: 0 auto;
  --overview-gap: 18px;
  --overview-radius: 16px;
  padding: 24px 28px 48px;
  display: flex;
  flex-direction: column;
  gap: var(--overview-gap);
}
.ov-alert {
  display: flex;
  align-items: center;
  gap: 10px;
  padding: 10px 14px;
  border: 1px solid color-mix(in srgb, var(--orange) 36%, var(--border));
  border-radius: 14px;
  background: color-mix(in srgb, var(--orange) 10%, var(--surface));
  color: var(--text);
  font-size: 13px;
}
.ov-alert svg {
  width: 16px;
  height: 16px;
  flex-shrink: 0;
  color: var(--text-orange, var(--orange));
}
.ov-alert span {
  flex: 1;
  min-width: 0;
}
.overview-skeleton {
  display: grid;
  grid-template-columns: repeat(4, minmax(0, 1fr));
  gap: var(--overview-gap);
}
.skeleton-tile {
  display: flex;
  flex-direction: column;
  gap: 12px;
  min-height: 136px;
  padding: 20px 22px 18px;
  border: 1px solid var(--border);
  border-radius: var(--overview-radius);
  background: var(--rome-glass);
  box-shadow: var(--glass-specular), var(--shadow-sm);
}
.skeleton-tile-head {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 8px;
}
.skeleton-dot {
  width: 28px;
  height: 28px;
  border-radius: 9px;
  background: var(--fill-2);
  animation: overview-skeleton-pulse 1.2s ease-in-out infinite;
}
.skeleton-line {
  display: block;
  height: 10px;
  border-radius: 999px;
  background: var(--fill-2);
  animation: overview-skeleton-pulse 1.2s ease-in-out infinite;
}
.skeleton-label { width: 68px; height: 11px; }
.skeleton-value { width: 112px; height: 26px; border-radius: 8px; margin-top: 2px; animation-delay: 90ms; }
.skeleton-sub { width: 78%; height: 10px; opacity: .72; margin-top: auto; animation-delay: 180ms; }
@keyframes overview-skeleton-pulse {
  0%, 100% { opacity: .48; }
  50% { opacity: .92; }
}
.ov :deep(.card),
.ov :deep(.tile) {
  border-radius: var(--overview-radius);
  border-color: var(--border);
  background: var(--rome-glass);
  -webkit-backdrop-filter: var(--glass-blur);
  backdrop-filter: var(--glass-blur);
  box-shadow: var(--glass-specular), var(--shadow-sm);
}
.ov :deep(.card-head) {
  padding: 20px 22px 0;
}
.ov :deep(.card-body) {
  padding: 18px 22px 22px;
}
.ov :deep(.card.flush .card-body) {
  padding: 0;
}
.ov :deep(.card.flush .card-head) {
  padding-bottom: 16px;
}
.ov :deep(.card-title) {
  font-size: 15px;
  letter-spacing: -0.018em;
}
.ov :deep(.card-sub) {
  line-height: 1.5;
}
.ov :deep(.num) {
  font-variant-numeric: tabular-nums;
  font-feature-settings: 'tnum' 1;
}
.sec-row {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 12px 16px;
  min-height: 38px;
  margin-top: 0;
  padding: 2px 0;
}
.sec-heading {
  display: flex;
  align-items: baseline;
  gap: 10px;
  min-width: 0;
}
.sec-heading .sec {
  margin-top: 0;
}
.clock {
  font-size: 12.5px;
  font-weight: 500;
  color: var(--text-3);
  letter-spacing: 0.01em;
}
.sec-toolbar {
  display: flex;
  align-items: center;
  justify-content: flex-end;
  gap: 8px;
  flex-wrap: wrap;
  min-width: 0;
}
.sec-actions {
  display: inline-flex;
  align-items: center;
  gap: 6px;
}
.sec-actions :deep(.btn) {
  height: 32px;
  min-height: 32px;
  border-radius: 10px;
  padding-inline: 11px;
}
.sec-actions .guide-btn {
  border-color: transparent;
  background: transparent;
  box-shadow: none;
  color: var(--text-2);
}
.sec-actions .guide-btn:hover:not(:disabled) {
  border-color: transparent;
  background: var(--fill-2);
  box-shadow: none;
  color: var(--text);
}
.sec-actions .refresh-btn {
  border-color: color-mix(in srgb, var(--border-strong) 80%, var(--border));
}
.sec-actions .refresh-btn:hover:not(:disabled) {
  border-color: var(--border-strong);
}
.quick-links {
  display: inline-flex;
  align-items: center;
  gap: 2px;
  padding: 3px;
  border: 1px solid var(--border);
  border-radius: 12px;
  background: color-mix(in srgb, var(--fill-2) 68%, transparent);
  flex: 0 1 auto;
  min-width: 0;
}
.quick-links .quick-link {
  flex: 0 0 auto;
  min-width: 0;
  height: 26px;
  min-height: 26px;
  padding-inline: 9px;
  border-radius: 9px;
  border-color: transparent;
  background: transparent;
  box-shadow: none;
  color: var(--text-2);
}
.quick-links .quick-link:hover:not(:disabled) {
  border-color: transparent;
  background: var(--surface-solid);
  color: var(--text);
  box-shadow: var(--shadow-sm);
}
.quick-link :deep(svg) {
  width: 13px;
  height: 13px;
}
.quick-label {
  overflow: hidden;
  text-overflow: ellipsis;
}
.quick-compact {
  display: none;
}
.sec {
  display: flex;
  align-items: center;
  gap: 8px;
  margin-top: 4px;
  font-size: 18px;
  font-weight: 680;
  letter-spacing: -0.025em;
}
.sec::before {
  content: '';
  width: 3px;
  height: 16px;
  border-radius: 2px;
  background: var(--accent);
}
.kpis {
  display: grid;
  grid-template-columns: repeat(4, minmax(0, 1fr));
  gap: var(--overview-gap);
  align-items: stretch;
}
.kpis > * {
  min-height: 136px;
}
.kpis :deep(.tile) {
  min-height: 100%;
  padding: 20px 22px 18px;
}
.kpis :deep(.value) {
  font-size: clamp(28px, 2.2vw, 36px);
  letter-spacing: -0.04em;
}
.kpis :deep(.label) {
  font-size: 13px;
  font-weight: 560;
}
.details {
  display: grid;
  grid-template-columns: minmax(0, 1fr);
  gap: var(--overview-gap);
}
.row {
  display: grid;
  gap: var(--overview-gap);
}
.row.a {
  grid-template-columns: minmax(0, 1.5fr) minmax(0, 1fr);
}
/* One height for the three list cards; each list fills its card and scrolls, so the bottoms line up. */
.row.b {
  grid-template-columns: repeat(3, minmax(0, 1fr));
  grid-auto-rows: 468px;
}
@media (max-width: 1439px) {
  .details .kpis {
    grid-template-columns: repeat(2, minmax(0, 1fr));
  }
  .row.b {
    grid-template-columns: minmax(0, 1fr) minmax(0, 1fr);
  }
  .row.b > :last-child {
    grid-column: 1 / -1;
  }
}
@media (max-width: 1023px) {
  .kpis,
  .overview-skeleton {
    grid-template-columns: repeat(2, minmax(0, 1fr));
  }
  .ov {
    padding-inline: 20px;
  }
  .row.a,
  .row.b {
    grid-template-columns: minmax(0, 1fr);
  }
  .row.b > :last-child {
    grid-column: auto;
  }
}
@media (max-width: 960px) {
  .sec-row {
    flex-wrap: wrap;
    gap: 8px 12px;
    padding-block: 2px;
  }
  .quick-wide {
    display: none;
  }
  .quick-compact {
    display: inline;
  }
}
@media (max-width: 767px) {
  .ov {
    --overview-gap: 12px;
    --overview-radius: 16px;
    padding: 14px 12px 32px;
    gap: var(--overview-gap);
  }
  .ov :deep(.card-head) {
    padding: 16px 16px 0;
  }
  .ov :deep(.card-body) {
    padding: 14px 16px 18px;
  }
  .ov :deep(.card.flush .card-body) {
    padding: 0;
  }
  .kpis > *,
  .skeleton-tile {
    min-height: 124px;
  }
  .kpis :deep(.tile),
  .skeleton-tile {
    padding: 16px 14px 14px;
  }
  .kpis :deep(.value) {
    font-size: 25px;
  }
  .quick-links {
    display: none;
  }
  .sec-toolbar {
    margin-left: auto;
  }
  .sec-actions :deep(.btn) {
    padding-inline: 9px;
  }
}
@media (max-width: 480px) {
  .ov {
    padding-inline: 10px;
  }
  .clock { font-size: 12px; }
  .kpis,
  .details .kpis,
  .overview-skeleton {
    grid-template-columns: minmax(0, 1fr);
  }
}
@media (prefers-reduced-motion: no-preference) {
  .ov :deep(.card),
  .ov :deep(.tile) {
    transition: box-shadow 180ms ease, border-color 180ms ease;
  }
  .ov :deep(.card:hover),
  .ov :deep(.tile:hover) {
    border-color: color-mix(in srgb, var(--accent) 28%, var(--border));
    box-shadow: var(--glass-specular), var(--card-highlight), var(--shadow-md);
  }
}
@media (prefers-reduced-motion: reduce) {
  .skeleton-line,
  .skeleton-dot { animation: none; }
}
</style>
