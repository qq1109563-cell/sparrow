// One batch for the whole overview: every card renders from the same snapshot, so the page paints
// once instead of block by block (the old per-card loading made the layout jump several times).
import { reactive } from 'vue'
import { loadOutcomeTimeline, type OutcomeTimeline } from '@/utils/outcomes'
import { api } from '@/api/client'
import type { OAuthAccountSummaryData, StatsBreakdownData, StatsSummaryData, TimePoint, TimeSeriesData } from '@/api/types'
import { refreshCatalog } from '@/stores/catalog'
import { loadCompare, type Compare } from '@/utils/compare'


export const ov = reactive({
  ready: false,
  loading: false,
  loadedAt: 0,
  error: '',
  partialError: false,
  summary: null as StatsSummaryData | null,
  hourly: [] as TimePoint[],
  tenMinutes: [] as TimePoint[],
  models: [] as StatsBreakdownData[],
  channels: [] as StatsBreakdownData[],
  apiKeys: [] as StatsBreakdownData[],
  outcomes: null as OutcomeTimeline | null,
  accounts: [] as OAuthAccountSummaryData[],
  /** Today against yesterday up to the same time; also today's sparklines. */
  compare: null as Compare | null,
})

let loadSequence = 0

function totalSeries(res: { data: TimeSeriesData } | null): TimePoint[] {
  if (!res) return []
  return res.data.series.find((s) => s.key === 'total')?.points || res.data.series[0]?.points || []
}

export async function loadOverview(): Promise<void> {
  const sequence = ++loadSequence
  ov.loading = true
  try {
    let failedCount = 0
    const track = <T>(p: Promise<T>, fallback: T): Promise<T> =>
      p.catch(() => {
        failedCount += 1
        return fallback
      })
    const [summary, hourly, tenMinutes, models, channels, apiKeys, outcomes, accounts, , compare] = await Promise.all([
      track(api.get<StatsSummaryData>('/stats/summary', { period: 'today' }), null),
      track(api.get<TimeSeriesData>('/stats/timeseries', { range: '24h', bucket: 'hour' }), null),
      track(api.get<TimeSeriesData>('/stats/timeseries', { range: '24h', bucket: '10m' }), null),
      track(api.get<StatsBreakdownData[]>('/stats/breakdown', { dimension: 'model', period: 'today', sort: 'cost', pageSize: 8 }), null),
      track(api.get<StatsBreakdownData[]>('/stats/breakdown', { dimension: 'channel', period: 'today', sort: 'tokens', pageSize: 200 }), null),
      track(api.get<StatsBreakdownData[]>('/stats/breakdown', { dimension: 'apiKey', period: 'today', sort: 'cost', pageSize: 50 }), null),
      track(loadOutcomeTimeline('channel', { today: true }), null),
      track(api.get<{ items: OAuthAccountSummaryData[] }>('/oauth/accounts', { pageSize: 200 }), null),
      track(refreshCatalog(true), undefined),
      track(loadCompare({ period: 'today' }), null),
    ])
    if (sequence !== loadSequence) return
    if (summary) ov.summary = summary.data
    if (hourly) ov.hourly = totalSeries(hourly)
    if (tenMinutes) ov.tenMinutes = totalSeries(tenMinutes)
    if (models) ov.models = models.data
    if (channels) ov.channels = channels.data
    if (apiKeys) ov.apiKeys = apiKeys.data
    if (outcomes) ov.outcomes = outcomes
    if (accounts) ov.accounts = accounts.data.items
    if (compare) ov.compare = compare
    ov.error = !summary ? '概览数据加载失败，请检查服务连接后重试。' : ''
    ov.partialError = Boolean(summary && failedCount > 0)
    ov.loadedAt = Date.now()
    ov.ready = true
  } finally {
    if (sequence === loadSequence) ov.loading = false
  }
}
