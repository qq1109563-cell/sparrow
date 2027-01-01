<script setup lang="ts">
import { computed, defineAsyncComponent, onBeforeUnmount, onMounted, ref, watch } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { ListFilter, RefreshCw, Radio } from '@lucide/vue'
import { api, type Schemas } from '@/api/client'
import { refreshCatalog } from '@/stores/catalog'
import { errorTitle } from '@/utils/errors'
import { relative } from '@/utils/format'
import { goLogs, goPage } from '@/links'
import Page from '@/components/ui/Page.vue'
import Btn from '@/components/ui/Btn.vue'
import Empty from '@/components/ui/Empty.vue'
import Segmented from '@/components/ui/Segmented.vue'
import KpiGrid from './KpiGrid.vue'
import { loadCompare, type Compare } from '@/utils/compare'
import GroupTrend from './GroupTrend.vue'
import RankingCard from './RankingCard.vue'
import Disclosure from '@/components/ui/Disclosure.vue'
import { FOCI, inView, parseFocus, parsePeriod, parseView, PERIODS, periodStart, viewDim, type Focus, type Period, type RankView } from './metrics'

const FamilyCards = defineAsyncComponent(() => import('./FamilyCards.vue'))
const CacheMisses = defineAsyncComponent(() => import('./CacheMisses.vue'))

type Summary = Schemas['StatsSummaryData']
type Row = Schemas['StatsBreakdownData']

const route = useRoute()
const router = useRouter()

// Deep link: /analytics?period=7d&dimension=channel&metric=cost — applied on entry and whenever the query changes.
const period = ref<Period>(parsePeriod(route.query.period) || 'today')
const view = ref<RankView>(parseView(route.query.dimension) || 'model')
const dim = computed(() => viewDim(view.value))
const focus = ref<Focus>(parseFocus(route.query.metric) || 'requests')

watch(
  () => route.query,
  (q) => {
    if (route.path !== '/analytics') return
    period.value = parsePeriod(q.period) || 'today'
    view.value = parseView(q.dimension) || 'model'
    focus.value = parseFocus(q.metric) || 'requests'
  },
)

watch([period, view, focus], () => {
  const want: Record<string, string> = { period: period.value, dimension: view.value }
  if (focus.value !== 'requests') want.metric = focus.value
  const cur = route.query
  const same =
    cur.period === want.period && cur.dimension === want.dimension && (cur.metric || undefined) === (want.metric || undefined)
  if (!same) router.replace({ path: '/analytics', query: want })
})

const summary = ref<Summary | null>(null)
const summaryLoading = ref(false)
const summaryError = ref('')
const rows = ref<Row[]>([])
const rowsTruncated = ref(false)
const rowsLoading = ref(false)
const rowsError = ref('')
const rankRows = computed(() => rows.value.filter((r) => inView(view.value, r.key)))
const overallTotal = computed(() => summary.value?.overall?.total ?? 0)
const hasAnalyticsData = computed(() => overallTotal.value > 0)
const detailSummary = computed(() => `${Object.keys(summary.value?.families || {}).length} 个协议家族 · 缓存样本按需加载`)
const detailsOpen = ref(false)
const detailsMounted = ref(false)
const loadedAt = ref(0)
/** This period against the one before it; null for 累计. */
const compare = ref<Compare | null>(null)
const now = ref(Date.now())

let sSeq = 0
async function loadSummary(): Promise<void> {
  const my = ++sSeq
  summaryLoading.value = true
  try {
    const p = period.value
    const [res, cmp] = await Promise.all([
      api.get<Summary>('/stats/summary', { period: p }),
      p === 'lifetime' ? Promise.resolve(null) : loadCompare({ period: p }).catch(() => null),
    ])
    if (my !== sSeq) return
    summary.value = res.data
    compare.value = cmp
    summaryError.value = ''
    loadedAt.value = Date.now()
  } catch (err) {
    if (my === sSeq) summaryError.value = errorTitle(err)
  } finally {
    if (my === sSeq) summaryLoading.value = false
  }
}

let bSeq = 0
async function loadRows(): Promise<void> {
  const my = ++bSeq
  rowsLoading.value = true
  try {
    const res = await api.get<Row[]>('/stats/breakdown', {
      dimension: dim.value,
      period: period.value,
      sort: 'total',
      descending: true,
      pageSize: 200,
    })
    if (my !== bSeq) return
    rows.value = res.data
    rowsTruncated.value = Boolean(res.meta.hasNext)
    rowsError.value = ''
  } catch (err) {
    if (my === bSeq) rowsError.value = errorTitle(err)
  } finally {
    if (my === bSeq) rowsLoading.value = false
  }
}

const trend = ref<InstanceType<typeof GroupTrend> | null>(null)
const misses = ref<InstanceType<typeof CacheMisses> | null>(null)

function refresh(): void {
  window.dispatchEvent(new Event('sparrow:analytics-refresh'))
  loadSummary()
  loadRows()
  trend.value?.reload()
  misses.value?.reload()
}

watch(period, () => {
  loadSummary()
  loadRows()
})
watch(dim, (d, old) => {
  if (d !== old) rows.value = []
  loadRows()
})
watch(detailsOpen, (open) => {
  if (open) detailsMounted.value = true
})

let timer: number | undefined
let tick: number | undefined
onMounted(() => {
  refreshCatalog()
  loadSummary()
  loadRows()
  // Statistics are served from the backend's period cache, so every range (lifetime too) refreshes itself.
  timer = window.setInterval(() => {
    if (document.visibilityState !== 'visible') return
    window.dispatchEvent(new Event('sparrow:analytics-refresh'))
    loadSummary()
    loadRows()
    misses.value?.reload()
  }, 60_000)
  tick = window.setInterval(() => (now.value = Date.now()), 15_000)
})
onBeforeUnmount(() => {
  window.clearInterval(timer)
  window.clearInterval(tick)
})
</script>

<template>
  <Page title="统计分析" subtitle="用量、金额与请求分布">
    <template #actions>
      <span v-if="loadedAt" class="faint upd">更新于 {{ relative(loadedAt, now) }}</span>
      <Btn :loading="summaryLoading || rowsLoading" @click="refresh"><RefreshCw /> 刷新</Btn>
      <Btn @click="goLogs({ from: periodStart(period) })"><ListFilter /> 查看这段时间的请求</Btn>
    </template>
    <template #toolbar>
      <div class="toolbar-controls">
        <div class="toolbar-cluster">
          <span class="lab faint">范围</span>
          <Segmented v-model="period" size="sm" :options="PERIODS" aria-label="时间范围" />
        </div>
        <div class="toolbar-cluster metric-cluster">
          <span class="lab faint">指标</span>
          <Segmented v-model="focus" size="sm" :options="FOCI" aria-label="核心指标" />
        </div>
      </div>
    </template>

    <p v-if="summaryError" class="err">统计加载失败：{{ summaryError }}</p>
    <template v-if="summaryLoading && !summary">
      <KpiGrid :metrics="null" :compare="null" :period="period === 'lifetime' ? null : period" :focus="focus" :loading="true" />
    </template>
    <Empty v-else-if="summary && !hasAnalyticsData" class="analytics-empty" title="先完成一次 API 请求，统计数据会显示在这里。">
      <template #icon><Radio /></template>
      <div class="empty-actions">
        <Segmented v-model="period" size="sm" :options="PERIODS" aria-label="快捷时间范围" />
        <Btn variant="primary" @click="goPage('/live')">去实时请求</Btn>
      </div>
    </Empty>
    <template v-else>
      <KpiGrid :metrics="summary?.overall || null" :compare="compare" :period="period === 'lifetime' ? null : period" :focus="focus" :error="summaryError" :loading="summaryLoading" @focus="focus = $event" @retry="loadSummary" />
      <GroupTrend ref="trend" :dim="dim" :focus="focus" />
      <RankingCard v-model:view="view" :rows="rankRows" :dim="dim" :period="period" :focus="focus" :loading="rowsLoading" :truncated="rowsTruncated" :error="rowsError" />
      <Disclosure v-model:open="detailsOpen" title="详细分析" :summary="detailSummary">
        <div v-if="detailsMounted" class="two">
          <FamilyCards :families="summary?.families || null" :overall="summary?.overall || null" :loading="summaryLoading" />
          <div class="side"><CacheMisses ref="misses" :period="period" /></div>
        </div>
      </Disclosure>
    </template>
  </Page>
</template>

<style scoped>
.toolbar-controls {
  display: flex;
  flex: 0 1 auto;
  flex-wrap: wrap;
  align-items: center;
  gap: 8px;
  min-width: 0;
}
.toolbar-cluster {
  display: inline-flex;
  align-items: center;
  flex: 0 1 auto;
  gap: 7px;
  min-width: min(100%, 320px);
  min-height: 34px;
  padding: 4px 6px 4px 10px;
  border: 1px solid color-mix(in srgb, var(--glass-border) 72%, var(--border));
  border-radius: 14px;
  background: color-mix(in srgb, var(--glass-bg) 86%, transparent);
  box-shadow: var(--glass-specular), var(--shadow-sm);
  -webkit-backdrop-filter: var(--glass-blur);
  backdrop-filter: var(--glass-blur);
  transition: border-color 0.2s, background 0.2s, box-shadow 0.2s;
}
.toolbar-cluster :deep(.seg),
.toolbar-cluster :deep(.ctl.trig) {
  height: 34px;
  min-height: 34px;
}
.toolbar-cluster:focus-within {
  border-color: color-mix(in srgb, var(--rome-primary-solid) 36%, var(--glass-border));
  box-shadow: inset 0 1px 0 var(--rome-glass-highlight), var(--shadow-md);
}
.lab {
  font-size: 12px;
  font-weight: 600;
  letter-spacing: 0.01em;
  white-space: nowrap;
}
.upd {
  font-size: 12px;
}
.err {
  padding: 10px 14px;
  border-radius: var(--radius-md);
  color: var(--red);
  background: color-mix(in srgb, var(--red) 10%, transparent);
  font-size: 12.5px;
}
.empty-actions { display: flex; align-items: center; justify-content: center; flex-wrap: wrap; gap: 10px; }
.analytics-empty {
  min-height: 220px;
  margin: 2px 0 4px;
  padding: 40px 24px;
  border-radius: 20px;
  border-color: color-mix(in srgb, var(--rome-glass-border) 78%, var(--border));
  background: color-mix(in srgb, var(--rome-glass) 86%, var(--surface));
  box-shadow: inset 0 1px 0 var(--rome-glass-highlight), var(--shadow-sm);
}
.side {
  display: flex;
  flex-direction: column;
  gap: 16px;
  min-width: 0;
}
.side > * {
  height: auto;
}
.side > :last-child {
  flex: 1;
}
.two {
  display: grid;
  grid-template-columns: minmax(0, 1.25fr) minmax(0, 1fr);
  gap: 12px;
  align-items: stretch;
}
/* Analytics uses one glass treatment for every card without changing the shared Card component. */
:deep(.card) {
  border-radius: 20px;
  border-color: color-mix(in srgb, var(--glass-border) 78%, var(--border));
  background: color-mix(in srgb, var(--glass-bg) 90%, var(--surface));
  box-shadow: var(--glass-specular), var(--shadow-md);
  -webkit-backdrop-filter: var(--glass-blur);
  backdrop-filter: var(--glass-blur);
}
:deep(.card-head) {
  padding: 18px 20px 0;
}
:deep(.card.flush .card-head) {
  padding-bottom: 16px;
}
:deep(.card-body) {
  padding: 16px 20px 20px;
}
:deep(.card.flush .card-body) {
  padding: 0;
}
:deep(.card-title) {
  font-size: 15px;
  letter-spacing: -0.015em;
}
:deep(.card-title svg) {
  width: 17px;
  height: 17px;
  padding: 6px;
  box-sizing: content-box;
  border-radius: 10px;
  color: var(--accent);
  background: var(--accent-soft);
}
:deep(.card-sub) {
  margin-top: 5px;
  line-height: 1.45;
}
@container (max-width: 1100px) {
  .side {
  display: flex;
  flex-direction: column;
  gap: 16px;
  min-width: 0;
}
.side > * {
  height: auto;
}
.side > :last-child {
  flex: 1;
}
.two {
    grid-template-columns: minmax(0, 1fr);
  }
}
@container (max-width: 600px) {
  .toolbar-controls {
    flex: 1 1 100%;
    gap: 6px;
  }
  .toolbar-cluster {
    flex: 1 1 280px;
    min-width: 0;
    padding-inline: 8px;
  }
  .metric-cluster {
    flex-basis: 280px;
  }
}

.toolbar-cluster {
  gap: 7px;
  min-height: 34px;
  padding: 4px 6px 4px 10px;
  border-color: color-mix(in srgb, var(--rome-primary-solid) 18%, var(--glass-border));
  background: color-mix(in srgb, var(--rome-glass) 82%, transparent);
  box-shadow: inset 0 1px 0 var(--rome-glass-highlight), var(--shadow-md);
}
.toolbar-cluster :deep(.seg) {
  border-color: color-mix(in srgb, var(--rome-primary-solid) 12%, var(--glass-border));
  background: color-mix(in srgb, var(--surface-sunken) 42%, transparent);
}
.err {
  border: 1px solid color-mix(in srgb, var(--red) 24%, transparent);
  background: color-mix(in srgb, var(--red) 10%, var(--rome-glass));
}
.two, .side { gap: 14px; }
:deep(.card) {
  border-color: color-mix(in srgb, var(--rome-primary-solid) 14%, var(--glass-border));
  background: color-mix(in srgb, var(--rome-glass) 86%, var(--surface));
  box-shadow: inset 0 1px 0 var(--rome-glass-highlight), var(--shadow-lg);
}
:deep(.card-head) { padding: 16px 18px 0; }
:deep(.card-body) { padding: 14px 18px 18px; }
@media (max-width: 767px) {
  .two, .side { gap: 14px; }
  :deep(.card-head) { padding: 14px 14px 0; }
  :deep(.card-body) { padding: 12px 14px 14px; }
}

:global(:root[data-theme='light'][data-palette='snow']) .toolbar-cluster {
  border: 1px solid var(--border);
  box-shadow: 0 2px 10px color-mix(in srgb, var(--text) 8%, transparent);
}
:global(:root[data-theme='light'][data-palette='snow']) :deep(.card) {
  border: 1px solid var(--border);
  box-shadow: 0 4px 16px color-mix(in srgb, var(--text) 9%, transparent);
}
</style>
