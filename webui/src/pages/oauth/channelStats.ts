import { api } from '@/api/client'
import { compact, pctValue, tps, usd } from '@/utils/format'
import type { StatsMetricData } from '@/api/types'
export { tps }

export type StatsPeriod = 'today' | '3d' | '7d' | 'month' | 'lifetime'
export const MODEL_PERIODS: { value: StatsPeriod; label: string }[] = [
  { value: 'today', label: '今天' },
  { value: '7d', label: '7 天' },
  { value: 'month', label: '本月' },
  { value: 'lifetime', label: '全部' },
]

export interface ModelRow {
  key: string
  metrics: StatsMetricData
}

/** Per-model stats of one account, using getStatsBreakdown with a channel filter. */
export async function loadAccountModelStats(accountId: string, period: StatsPeriod): Promise<ModelRow[]> {
  const res = await api.get<ModelRow[]>('/stats/breakdown', {
    dimension: 'model',
    period,
    channel: `oauth:${accountId}`,
    pageSize: 20,
  })
  return Array.isArray(res.data) ? res.data : []
}

/** Structural: works for StatsMetricData, OAuthLocalUsageStatsData and OAuthLocalStatsData. */
type AnyStats = {
  promptTokens?: number | null
  inputTokens?: number | null
  cacheCreationTokens?: number | null
  cacheReadTokens?: number | null
  cacheReadRatio?: number | null
} | null | undefined

/** promptTokens includes input, cache creation, and cache read tokens. */
export function promptTokens(m: AnyStats): number {
  if (!m) return 0
  const direct = m.promptTokens
  if (typeof direct === 'number' && Number.isFinite(direct)) return Math.max(0, direct)
  return [m.inputTokens, m.cacheCreationTokens, m.cacheReadTokens].reduce<number>((sum, value) => sum + (typeof value === 'number' && Number.isFinite(value) ? Math.max(0, value) : 0), 0)
}

/** Cache-read share of prompt tokens in percent (server: cacheReadRatio 0–1). */
export function cacheShare(m: AnyStats): number | null {
  if (!m) return null
  if (typeof m.cacheReadRatio === 'number' && Number.isFinite(m.cacheReadRatio)) {
    const ratio = Math.min(1, Math.max(0, m.cacheReadRatio))
    return ratio > 0 ? ratio * 100 : null
  }
  const p = promptTokens(m)
  const cached = typeof m.cacheReadTokens === 'number' && Number.isFinite(m.cacheReadTokens) ? Math.max(0, m.cacheReadTokens) : 0
  return p > 0 && cached > 0 ? Math.min(100, (cached / p) * 100) : null
}


type LocalUsage = AnyStats & {
  outputTokens?: number | null
  averageTokensPerSecond?: number | null
  costTicks?: number | null
  costedSuccess?: number | null
}

type WindowQuotaContext = {
  label?: string | null
  usedPercent?: number | null
  remainingPercent?: number | null
} | null | undefined

function isWeeklyWindowLabel(label: string | null | undefined): boolean {
  if (!label) return false
  return label.includes('7 天') || label.includes('每周') || label.includes('周额度') || /\b7d\b/i.test(label)
}

export function windowQuotaProjection(
  l: LocalUsage | null | undefined,
  item?: WindowQuotaContext,
): { tokens: number; costTicks: number | null } | null {
  if (!l || !item || !isWeeklyWindowLabel(item.label)) return null
  const used =
    typeof item.usedPercent === 'number' && Number.isFinite(item.usedPercent)
        ? item.usedPercent
      : typeof item.remainingPercent === 'number' && Number.isFinite(item.remainingPercent)
        ? 100 - item.remainingPercent
        : null
  if (used === null || used <= 0 || used > 100) return null
  const output = typeof l.outputTokens === 'number' && Number.isFinite(l.outputTokens) ? Math.max(0, l.outputTokens) : 0
  const totalTokens = promptTokens(l) + output
  if (totalTokens <= 0) return null
  const tokens = Math.round((totalTokens * 100) / used)
  const costRaw = typeof l.costTicks === 'number' && Number.isFinite(l.costTicks) ? Math.max(0, l.costTicks) : 0
  const costed = costRaw > 0 || (typeof l.costedSuccess === 'number' && l.costedSuccess > 0)
  const costTicks = costed ? Math.round((costRaw * 100) / used) : null
  return { tokens, costTicks }
}

/** "↑37.0M ↓111.5K · 缓存 36.8M (99.4%) · 均 108 t/s · $11.226": what went through Sparrow in a window. */
export function localUsageLine(l: LocalUsage | null | undefined, item?: WindowQuotaContext): string {
  if (!l) return ''
  const prompt = promptTokens(l)
  const output = typeof l.outputTokens === 'number' && Number.isFinite(l.outputTokens) ? Math.max(0, l.outputTokens) : 0
  // An idle window still gets its line (all zeros) so every bar in a list has the same shape.
  const parts = [`↑${compact(prompt)} ↓${compact(output)}`]
  const share = cacheShare(l)
  const cached = typeof l.cacheReadTokens === 'number' && Number.isFinite(l.cacheReadTokens) ? Math.max(0, l.cacheReadTokens) : 0
  parts.push(`缓存 ${compact(cached)}${share != null ? `（${pctValue(share)}）` : ''}`)
  parts.push(`均 ${typeof l.averageTokensPerSecond === 'number' && Number.isFinite(l.averageTokensPerSecond) && l.averageTokensPerSecond > 0 ? tps(l.averageTokensPerSecond) : '—'}`)
  parts.push(usd(typeof l.costTicks === 'number' && Number.isFinite(l.costTicks) ? l.costTicks : 0))
  const proj = windowQuotaProjection(l, item)
  if (proj) {
    parts.push(`7 天额度预测 ${compact(proj.tokens)}${proj.costTicks ? `（${usd(proj.costTicks)}）` : ''}`)
  }
  return parts.join(' · ')
}
