<script setup lang="ts">
import { computed, onBeforeUnmount, onMounted, reactive, ref, watch } from 'vue'
import { CircleCheck, CircleX, Eraser, FlaskConical, Layers, Link2Off, ListFilter, LoaderCircle, Pencil, Play, RefreshCw, SlidersHorizontal, Trash2, TriangleAlert } from '@lucide/vue'
import { api, ApiError, enc, type Schemas } from '@/api/client'
import type { Operation } from '@/api/operations'
import { runAction } from '@/composables/useResource'
import { goLogs, openChannel, openModel } from '@/links'
import { refreshCatalog } from '@/stores/catalog'
import { confirmAction } from '@/stores/dialogs'
import { closeInspector, toast } from '@/stores/ui'
import { capacity, compact, dateTime, duration, integer, ms, pctValue, usd } from '@/utils/format'
import { channelProvider } from '@/utils/providers'
import { errorDetail, errorTitle } from '@/utils/errors'
import Badge from '@/components/ui/Badge.vue'
import Btn from '@/components/ui/Btn.vue'
import KeyValue from '@/components/ui/KeyValue.vue'
import NumberInput from '@/components/ui/NumberInput.vue'
import ProviderIcon from '@/components/ProviderIcon.vue'
import Skeleton from '@/components/ui/Skeleton.vue'
import Select from '@/components/ui/Select.vue'
import Switch from '@/components/ui/Switch.vue'
import Disclosure from '@/components/ui/Disclosure.vue'
import { useProxyRoute } from '@/composables/useProxyRoute'
import DetailSection from '@/components/DetailSection.vue'
import ModelList from '@/components/ModelList.vue'
import ModelListRow from '@/components/ModelListRow.vue'
import SettingRow from '@/components/SettingRow.vue'
import UsageTiles, { type UsageTile } from '@/components/UsageTiles.vue'
import { deltas, loadCompare, type Compare } from '@/utils/compare'
import { localUsageLine } from '@/pages/oauth/channelStats'
import ChannelEditModal from './ChannelEditModal.vue'
import ChannelModelsModal from './ChannelModelsModal.vue'
import CompatModal from './CompatModal.vue'
import { fetchAll, modelStore, type ModelData } from '@/pages/models/shared'
import UsageBlock from './UsageBlock.vue'
import { channelStatus, loadCatalog, notifyChannelsChanged, protocolInfo, runOperation, toUsage, tps, type Catalog, type Channel, type ChannelDetailData, type ProbeResult, type Tone } from './meta'

const props = defineProps<{ id: string }>()

const data = ref<ChannelDetailData | null>(null)
const loading = ref(false)
const error = ref('')
const notFound = ref(false)
const busy = ref('')
const usageRefreshPending = ref(false)
const route = useProxyRoute('channels', () => props.id)
const editOpen = ref(false)
const modelsOpen = ref(false)
const compatOpen = ref(false)
let timer: number | undefined
const now = ref(Date.now())
let ticker: number | undefined
const refreshTimers = new Set<number>()
let usageRefreshTimer: number | undefined

function clearRefreshTimers(): void {
  for (const id of refreshTimers) window.clearTimeout(id)
  refreshTimers.clear()
  usageRefreshTimer = undefined
}

function scheduleLoad(wait: number): void {
  let id = 0
  id = window.setTimeout(() => {
    refreshTimers.delete(id)
    load()
  }, wait)
  refreshTimers.add(id)
}

let loadSequence = 0
async function load(): Promise<void> {
  const sequence = ++loadSequence
  const id = props.id
  loading.value = true
  try {
    const next = (await api.get<ChannelDetailData>(`/channels/${enc(id)}`)).data
    if (sequence !== loadSequence) return
    data.value = next
    error.value = ''
    loadCompare({ period: 'month', channel: props.id })
      .then((x) => { if (sequence === loadSequence) compare.value = x })
      .catch(() => undefined)
    notFound.value = false
  } catch (err) {
    if (sequence !== loadSequence) return
    notFound.value = err instanceof ApiError && err.code === 'RESOURCE_NOT_FOUND'
    error.value = notFound.value ? '这个渠道不存在，可能已被删除或改名。' : errorTitle(err)
  } finally {
    if (sequence === loadSequence) loading.value = false
  }
}
onMounted(() => {
  load()
  ticker = window.setInterval(() => (now.value = Date.now()), 1000)
  timer = window.setInterval(() => {
    if (document.visibilityState === 'visible' && !editOpen.value && !modelsOpen.value && !compatOpen.value && !busy.value) load()
  }, 20_000)
})
onBeforeUnmount(() => {
  loadSequence++
  resetProbes()
  window.clearInterval(timer)
  window.clearInterval(ticker)
  clearRefreshTimers()
})
watch(() => props.id, () => {
  clearRefreshTimers()
  data.value = null
  compare.value = null
  error.value = ''
  usageRefreshPending.value = false
  resetProbes()
  load()
})

const c = computed(() => data.value)
const status = computed(() => (c.value ? channelStatus(c.value) : { text: '', tone: 'neutral' as Tone }))
const catalog = ref<Catalog | null>(null)
loadCatalog()
  .then((x) => (catalog.value = x))
  .catch(() => undefined)
const providerInfo = computed(() => {
  const d = c.value
  if (!d?.providerId) return '自定义地址'
  const p = catalog.value?.providers.find((x) => x.id === d.providerId)
  const preset = p?.presets.find((x) => x.id === d.providerPresetId)
  return [p?.name || d.providerId, preset?.name || d.providerPresetId].filter(Boolean).join(' · ')
})

function merge(next: Channel): void {
  if (!data.value) return
  data.value = { ...data.value, ...next }
}
async function afterSave(next: Channel): Promise<void> {
  notifyChannelsChanged()
  if (next.id !== props.id) {
    await refreshCatalog(true).catch(() => undefined)
    openChannel(next.id)
    return
  }
  resetProbes()
  merge(next)
  load()
}

async function patch(body: Schemas['ChannelUpdateRequest'], okText: string): Promise<void> {
  if (!data.value || busy.value) return
  busy.value = Object.keys(body)[0]
  try {
    const res = await api.patch<Channel>(`/channels/${enc(props.id)}`, body, { ifMatch: data.value.revision })
    merge(res.data)
    notifyChannelsChanged()
    toast(okText, 'success')
  } catch (err) {
    toast(errorTitle(err), 'error', errorDetail(err), 7000)
    load()
  } finally {
    busy.value = ''
  }
}

function compatText(f: { mode: string; models: string[]; allModels: boolean } | undefined): string {
  if (!f || f.mode !== 'force') return '自动'
  return f.allModels ? '强制 · 全部模型' : `强制 · ${f.models.length} 个模型`
}
const compatSummary = computed(() => {
  const d = c.value
  if (!d) return ''
  const parts = [`Fast 模式 ${compatText(d.compatibility.fast)}`]
  if (d.protocol === 'anthropic') parts.unshift(`1M 上下文 ${compatText(d.compatibility.context1m)}`)
  return parts.join(' · ')
})

const connection = computed(() => {
  const d = c.value
  if (!d) return []
  const p = protocolInfo(d.protocol)
  return [
    { label: '服务商', value: providerInfo.value },
    { label: '协议', value: p ? `${p.label} · ${p.path}` : '未知协议' },
    { label: '地址', value: d.url || d.baseUrl, mono: true, full: true },
    { label: '密钥', value: d.apiKeyConfigured ? d.apiKeyMaskedHint || '已配置' : '未配置', mono: true, tone: d.apiKeyConfigured ? undefined : ('red' as const) },
  ]
})

// ---- 最大并发, edited in place ----
const ccDraft = ref<number | null>(0)
watch(
  () => c.value?.maxConcurrent,
  (v) => (ccDraft.value = v ?? 0),
  { immediate: true },
)
const ccDirty = computed(() => c.value !== null && ccDraft.value !== null && ccDraft.value !== (c.value.maxConcurrent ?? 0))
async function saveConcurrency(): Promise<void> {
  if (!ccDirty.value || ccDraft.value === null) return
  const v = ccDraft.value
  await patch({ maxConcurrent: v }, v ? `最大并发已设为 ${v}` : '已改为默认并发')
}

const monthUsage = computed(() => toUsage(c.value?.monthStats))
/** This month against last month up to the same point. */
const compare = ref<Compare | null>(null)
const change = computed(() => deltas(compare.value, 'month'))
const tiles = computed<UsageTile[]>(() => {
  const u = monthUsage.value
  if (!u || !u.total) return []
  const share = u.cacheReadRatio != null ? u.cacheReadRatio * 100 : u.prompt ? (u.cacheRead / u.prompt) * 100 : null
  const d = change.value
  return [
    { k: '读入 ↑（含缓存）', v: compact(u.prompt), delta: d.prompt },
    { k: '写出 ↓', v: compact(u.output), delta: d.output },
    { k: '金额', v: usd(u.costTicks), delta: d.cost },
    { k: '缓存读取', v: compact(u.cacheRead), s: share !== null ? `占读入 ${pctValue(share)}` : '', delta: d.cacheRead },
    { k: '平均速度', v: tps(u.avgTps), s: u.maxTps !== null ? `峰值 ${tps(u.maxTps)} · 最低 ${tps(u.minTps)}` : '' },
    { k: '请求', v: integer(u.total), s: u.error ? `失败 ${integer(u.error)}` : '全部成功', bad: Boolean(u.error), delta: d.requests },
  ]
})
const statsByModel = computed(() => Object.fromEntries((c.value?.modelStats || []).map((m) => [m.finalModel, m])))
const otherModelStats = computed(() => {
  const reals = new Set((c.value?.models || []).map((m) => m.real))
  return (c.value?.modelStats || []).filter((m) => !reals.has(m.finalModel))
})
const hasFaults = computed(() => Boolean(c.value?.cooldownCount || c.value?.permanentCooldownCount ||
  c.value?.runtimeModels.some((m) => m.cooldownKind || m.errorCount)))

function remaining(until: string | null | undefined): string {
  if (!until) return ''
  const left = Math.round((new Date(until).getTime() - now.value) / 1000)
  return left > 0 ? ` · 还剩 ${duration(left)}` : ' · 即将恢复'
}
type RuntimeModel = ChannelDetailData['runtimeModels'][number]
/** Only problems get a badge, like the OAuth account model list. */
function modelProblem(m: RuntimeModel): { text: string; tone: Tone } | null {
  if (m.cooldownKind === 'permanent') return { text: '永久冷却', tone: 'red' }
  if (m.cooldownKind === 'quota') return { text: '额度冷却', tone: 'orange' }
  if (m.cooldownKind === 'temporary') return { text: '冷却中', tone: 'orange' }
  if (m.errorCount) return { text: '连续失败 ' + m.errorCount + ' 次', tone: 'red' }
  if (m.recentRequests > 0 && m.recentSuccessRate != null && m.recentSuccessRate < 95) return { text: `近期成功 ${pctValue(m.recentSuccessRate)}`, tone: m.recentSuccessRate < 50 ? 'red' : 'orange' }
  return null
}
function modelMeta(m: RuntimeModel): string {
  const parts: string[] = []
  if (m.contextWindow) parts.push(`上下文 ${capacity(m.contextWindow)}`)
  if (m.maxOutputTokens) parts.push(`输出 ${capacity(m.maxOutputTokens)}`)
  return parts.join(' · ')
}
// Usable models first (problems on top), disabled ones last; same order as the OAuth account list.
const sortedModels = computed(() =>
  [...(c.value?.runtimeModels || [])].sort((a, b) =>
    Number(a.disabled || a.globallyDisabled) - Number(b.disabled || b.globallyDisabled)
    || Number(Boolean(modelProblem(b))) - Number(Boolean(modelProblem(a)))),
)
const provider = computed(() => (c.value ? channelProvider(c.value.id, c.value.providerId) : ''))

async function toggleModel(m: RuntimeModel, enabled: boolean): Promise<void> {
  if (busy.value || m.globallyDisabled) return
  const id = props.id
  if (!enabled) {
    const ok = await confirmAction({
      title: '停用 ' + m.alias + '？',
      detail: '仅停用当前渠道的这个模型，其他来源不受影响。',
      confirmText: '停用此来源',
      danger: true,
    })
    if (!ok) return
  }
  if (id !== props.id || busy.value) return
  busy.value = 'model:' + m.real
  try {
    // The model center may resolve the same upstream model under a different canonical name.
    const { items } = await fetchAll<ModelData>('/models', { sourceType: 'api', sourceId: id, text: m.real })
    if (id !== props.id) return
    const model = items.find((item) => item.editable && item.identity.type !== 'video' && item.sources?.some((src) =>
      src.type === 'api' && src.id === id && src.outboundModel === m.real))
    if (!model?.revision) {
      toast('未找到可编辑的模型来源，请在模型中心检查', 'warning')
      return
    }
    await api.patch('/models/actions/state', {
      scope: { type: 'api', id },
      selection: { mode: 'ids', modelIds: [model.modelId] },
      target: { enabled },
    } satisfies Schemas['ModelStateRequest'], { ifMatch: model.revision })
    modelStore.loadedAt = 0
    notifyChannelsChanged()
    toast(enabled ? '已启用此来源' : '已停用此来源', 'success')
  } catch (err) {
    toast(errorTitle(err), 'error', errorDetail(err), 7000)
  } finally {
    if (id === props.id) await load()
    busy.value = ''
  }
}

// Diagnostics run only after the user explicitly chooses a model or the batch action.
interface ProbeState {
  status: 'running' | 'ok' | 'fail'
  ms?: number
  reason?: string
  note?: string
}
const probes = reactive<Record<string, ProbeState>>(Object.create(null))
const probingAll = ref(false)
const probeProgress = ref({ current: 0, total: 0 })
let probeSequence = 0
function resetProbes(): void {
  probeSequence++
  probingAll.value = false
  probeProgress.value = { current: 0, total: 0 }
  for (const key of Object.keys(probes)) delete probes[key]
}
const probing = computed(() => probingAll.value || Object.values(probes).some((x) => x.status === 'running'))
const probeSummary = computed(() => {
  const vals = Object.values(probes)
  return { ok: vals.filter((x) => x.status === 'ok').length, fail: vals.filter((x) => x.status === 'fail').length }
})
async function probe(model: string): Promise<void> {
  const sequence = probeSequence
  probes[model] = { status: 'running' }
  const out = await runOperation<ProbeResult>(() => api.post<Operation>(`/channels/${enc(props.id)}/diagnostic-probes`, { model }))
  if (sequence !== probeSequence) return
  if (!out.ok) probes[model] = { status: 'fail', reason: out.error }
  else if (out.result?.ok) {
    const note = out.result.permanent_cooldown_cleared ? '已自动解除永久冷却' : out.result.cooldown_cleared ? '已自动清除冷却与失败计数' : undefined
    probes[model] = { status: 'ok', ms: out.result.elapsed_ms, note }
    if (note) load()
  } else probes[model] = { status: 'fail', ms: out.result?.elapsed_ms, reason: out.result?.reason || '未知错误' }
}
async function probeAll(): Promise<void> {
  const sequence = probeSequence
  const models = [...(c.value?.runtimeModels || [])]
  probingAll.value = true
  probeProgress.value = { current: 0, total: models.length }
  try {
    for (const [index, m] of models.entries()) {
      if (sequence !== probeSequence) break
      probeProgress.value = { current: index + 1, total: models.length }
      await probe(m.real)
    }
  } finally {
    if (sequence === probeSequence) probingAll.value = false
  }
}

async function refreshUsage(): Promise<void> {
  busy.value = 'usage'
  usageRefreshPending.value = true
  const out = await runOperation<{ affected: number; queued: boolean | null }>(() => api.post<Operation>(`/channels/${enc(props.id)}/actions/refresh-usage`))
  busy.value = ''
  if (!out.ok) {
    usageRefreshPending.value = false
    toast('刷新额度失败', 'error', out.error)
    return
  }
  toast(out.result?.queued ? '已请求更新上游额度' : '暂时无需重复更新', 'success')
  for (const wait of [1500, 4000, 8000]) scheduleLoad(wait)
  if (usageRefreshTimer !== undefined) {
    window.clearTimeout(usageRefreshTimer)
    refreshTimers.delete(usageRefreshTimer)
  }
  usageRefreshTimer = window.setTimeout(() => {
    if (usageRefreshTimer !== undefined) refreshTimers.delete(usageRefreshTimer)
    usageRefreshTimer = undefined
    usageRefreshPending.value = false
  }, 8500)
  refreshTimers.add(usageRefreshTimer)
}

async function clearErrors(): Promise<void> {
  busy.value = 'errors'
  const res = await runAction(() => api.post<{ affected: number }>(`/channels/${enc(props.id)}/actions/clear-errors`))
  busy.value = ''
  if (res) toast(`已清除 ${res.affected} 条冷却记录`, 'success')
  notifyChannelsChanged()
  load()
}
async function clearAffinity(): Promise<void> {
  busy.value = 'affinity'
  const res = await runAction(() => api.post<{ affected: number }>(`/channels/${enc(props.id)}/actions/clear-affinity`))
  busy.value = ''
  if (res) toast(`已清空 ${res.affected} 条亲和记录`, 'success')
  load()
}

async function remove(): Promise<void> {
  const d = data.value
  if (!d) return
  const ok = await confirmAction({
    title: `删除渠道「${d.name}」？`,
    detail: `这个渠道有 ${d.modelCount} 个模型。删除后会一并清理这个渠道的冷却和亲和记录，并从负载均衡队列中移除，不可恢复。`,
    confirmText: '删除',
    danger: true,
  })
  if (!ok) return
  busy.value = 'delete'
  try {
    await api.del(`/channels/${enc(props.id)}`, { ifMatch: d.revision })
    toast(`已删除 ${d.name}`, 'success')
    notifyChannelsChanged()
    refreshCatalog(true).catch(() => undefined)
    closeInspector()
  } catch (err) {
    toast(errorTitle(err), 'error', errorDetail(err), 7000)
    load()
  } finally {
    busy.value = ''
  }
}
</script>

<template>
  <div class="d">
    <div v-if="error" class="err">
      <TriangleAlert />
      <span>{{ error }}</span>
      <Btn v-if="!notFound" size="sm" :loading="loading" :disabled="loading" @click="load">重试</Btn>
    </div>
    <template v-else-if="c">
      <section class="hero">
        <div class="top">
          <ProviderIcon :provider="provider" :size="42" :state="!c.enabled ? 'disabled' : status.tone === 'red' ? 'error' : 'idle'" />
          <div class="titles">
            <p class="name">{{ c.name }}</p>
            <p class="state" role="status" aria-live="polite">
              <span class="faint">{{ providerInfo }}</span>
            </p>
          </div>
          <div class="hero-actions">
            <Badge :tone="status.tone" dot>{{ status.text }}</Badge>
            <Switch :model-value="c.enabled" :loading="busy === 'enabled'" :disabled="!!busy" label="启用渠道" @update:model-value="patch({ enabled: $event }, $event ? '已启用' : '已停用')" />
          </div>
        </div>
        <div class="quick-actions" aria-label="常用操作">
          <Btn size="sm" @click="editOpen = true"><Pencil /> 编辑连接</Btn>
          <Btn v-if="c.providerUsage.supported" size="sm" :loading="busy === 'usage'" :disabled="!!busy" @click="refreshUsage"><RefreshCw /> 刷新额度</Btn>
        </div>
        <UsageBlock :usage="c.providerUsage" :month="monthUsage" :refreshing="usageRefreshPending" />
      </section>

      <DetailSection title="模型" :note="String(c.modelCount)">
        <template #actions>
          <Btn size="sm" @click="modelsOpen = true"><Layers /> 管理模型</Btn>
          <Btn v-if="hasFaults" size="sm" class="clear" :disabled="!!busy" :loading="busy === 'errors'" @click="clearErrors"><Eraser /> 清除模型故障</Btn>
        </template>
        <ModelList>
          <ModelListRow v-for="m in sortedModels" :id="m.alias" :key="m.real" :off="m.disabled || m.globallyDisabled">
            <template #badges>
              <Badge v-if="m.globallyDisabled" tone="neutral">全局停用</Badge>
              <Badge v-else-if="m.disabled" tone="neutral">本渠道停用</Badge>
              <Badge v-if="modelProblem(m)" :tone="modelProblem(m)!.tone">{{ modelProblem(m)!.text }}</Badge>
            </template>
            <template #side>
              <Switch :model-value="!m.disabled && !m.globallyDisabled" :disabled="!!busy || m.globallyDisabled" :loading="busy === 'model:' + m.real" :label="'启用模型 ' + m.alias" @update:model-value="toggleModel(m, $event)" />
            </template>
          </ModelListRow>
        </ModelList>
        <Disclosure v-if="sortedModels.length" title="模型探测" :default-open="false">
          <div class="probe-actions">
            <span class="small">探测会发起真实调用，成功后可能解除冷却。</span>
            <Btn size="sm" :loading="probingAll" :disabled="probing" @click="probeAll"><Play /> {{ probingAll ? `正在探测 (${probeProgress.current} / ${probeProgress.total})` : '探测全部' }}</Btn>
          </div>
          <p v-if="probingAll" class="small probe-progress" role="status" aria-live="polite">正在探测 ({{ probeProgress.current }} / {{ probeProgress.total }})</p>
          <p v-if="probeSummary.ok || probeSummary.fail" class="small" role="status">通过 {{ probeSummary.ok }} · 失败 {{ probeSummary.fail }}</p>
          <div v-for="m in sortedModels" :key="m.real" class="model-detail">
            <div class="probe-actions">
              <span class="mono">{{ m.alias }}</span>
              <span v-if="probes[m.real]" class="probe" :class="probes[m.real].status">
                <LoaderCircle v-if="probes[m.real].status === 'running'" class="spin" />
                <CircleCheck v-else-if="probes[m.real].status === 'ok'" />
                <CircleX v-else />
                <span v-if="probes[m.real].ms != null" class="mono">{{ probes[m.real].ms }}ms</span>
              </span>
              <Btn size="sm" :disabled="probing" :aria-label="'探测 ' + m.alias" @click="probe(m.real)"><FlaskConical /> 探测</Btn>
            </div>
            <p v-if="probes[m.real]?.reason" class="sub c-red">{{ probes[m.real].reason }}</p>
            <p v-if="probes[m.real]?.note" class="sub c-green">{{ probes[m.real].note }}</p>
          </div>
        </Disclosure>
      </DetailSection>

      <Disclosure :key="c.id" title="高级与维护" :default-open="false">
        <div class="advanced">
          <div class="settings">
            <SettingRow title="最大并发" hint="同时处理的请求上限，0 表示使用默认值">
              <span @keydown.enter="saveConcurrency"><NumberInput v-model="ccDraft" :min="0" :max="10000" integer width="92px" /></span>
              <Btn v-if="ccDirty" size="sm" variant="primary" :loading="busy === 'maxConcurrent'" @click="saveConcurrency">保存</Btn>
            </SettingRow>
            <SettingRow title="出口代理" :hint="route.hint">
              <Select :model-value="route.value" :options="route.options" :disabled="!route.ready || route.saving" width="172px" @update:model-value="route.set" />
            </SettingRow>
            <SettingRow v-if="c.protocol === 'anthropic' || c.ccMimicry" title="CC 伪装" hint="以 Claude Code 客户端身份请求上游">
              <Switch :model-value="c.ccMimicry" :loading="busy === 'ccMimicry'" label="CC 伪装" @update:model-value="patch({ ccMimicry: $event }, $event ? '已开启 CC 伪装' : '已关闭 CC 伪装')" />
            </SettingRow>
            <SettingRow title="剔除 temperature" hint="转发前去掉 temperature 参数，用于不接受它的上游">
              <Switch :model-value="c.omitTemperature" :loading="busy === 'omitTemperature'" label="剔除 temperature" @update:model-value="patch({ omitTemperature: $event }, '已更新')" />
            </SettingRow>
            <SettingRow title="剔除 thinking" hint="转发前去掉 thinking 参数，用于不支持思考的上游">
              <Switch :model-value="c.omitThinking" :loading="busy === 'omitThinking'" label="剔除 thinking" @update:model-value="patch({ omitThinking: $event }, '已更新')" />
            </SettingRow>
            <SettingRow title="兼容性" :hint="compatSummary">
              <Btn size="sm" @click="compatOpen = true"><SlidersHorizontal /> 设置…</Btn>
            </SettingRow>
          </div>
          <h3>连接明细</h3>
          <KeyValue :items="connection" />
          <h3>本月统计与冷却</h3>
          <UsageTiles v-if="tiles.length" :tiles="tiles" />
          <div v-for="m in sortedModels" :key="m.real" class="model-detail">
            <button type="button" class="inline-link mono" @click="openModel(m.alias)">{{ m.alias }}</button>
            <p v-if="m.real !== m.alias" class="sub mono">上游名 {{ m.real }}</p>
            <p v-if="modelMeta(m)" class="sub">{{ modelMeta(m) }}</p>
            <p v-if="m.cooldownKind" class="quota">
              {{ modelProblem(m)?.text }}<template v-if="m.cooldownUntil"> · {{ dateTime(m.cooldownUntil) }} 恢复{{ remaining(m.cooldownUntil) }}</template>
              <template v-if="m.cooldownKind === 'quota'"> · 额度恢复前自动跳过这个模型</template>
            </p>
            <p class="sub">
              <template v-if="statsByModel[m.real]">本月 {{ integer(statsByModel[m.real].total) }} 次 · {{ localUsageLine(statsByModel[m.real]) }}</template>
              <template v-else>本月暂无调用</template>
            </p>
            <p v-if="m.totalRequests" class="sub">
              近期 {{ integer(m.totalRequests) }} 次 · 连接 {{ ms(m.averageConnectMilliseconds) }} · 首字 {{ ms(m.averageFirstByteMilliseconds) }}<template v-if="m.score != null"> · 评分 {{ m.score.toFixed(2) }}</template>
              <template v-if="m.errorCount"> · <span class="c-orange">连续失败 {{ m.errorCount }}</span></template>
            </p>
          </div>
          <p v-if="otherModelStats.length" class="faint small">
            本月还有 {{ otherModelStats.length }} 个已不在列表中的模型产生过调用：
            <button v-for="m in otherModelStats" :key="m.finalModel" type="button" class="inline-link mono" @click="openModel(m.finalModel)">{{ m.finalModel }}</button>
          </p>
          <h3>维护</h3>
          <p class="small">亲和绑定：{{ c.affinityCount }} 个会话<template v-if="c.clientAffinityCount"> · 客户端 {{ c.clientAffinityCount }} 个</template></p>
          <div class="maint">
            <Btn size="sm" :loading="busy === 'affinity'" title="让已绑定到这个渠道的会话重新选择渠道" @click="clearAffinity"><Link2Off /> 清除亲和绑定</Btn>
            <Btn size="sm" variant="ghost" @click="goLogs({ channel: id })"><ListFilter /> 查看相关请求</Btn>
          </div>
          <section class="danger">
            <div>
              <p>删除渠道</p>
              <p class="faint small">同时清理这个渠道的冷却与亲和记录，并从负载均衡队列中移除，无法撤销。</p>
            </div>
            <Btn size="sm" variant="danger" :loading="busy === 'delete'" @click="remove"><Trash2 /> 删除渠道</Btn>
          </section>
        </div>
      </Disclosure>

      <ChannelEditModal :open="editOpen" :channel="c" @close="editOpen = false" @saved="afterSave" />
      <ChannelModelsModal :open="modelsOpen" :channel="c" @close="modelsOpen = false" @saved="afterSave" />
      <CompatModal :open="compatOpen" :channel="c" @close="compatOpen = false" @saved="(notifyChannelsChanged(), load())" />
    </template>
    <div v-else class="sk"><Skeleton h="44px" /><Skeleton h="90px" /><Skeleton h="110px" /><Skeleton h="180px" /></div>
  </div>
</template>

<style scoped>
.d {
  padding: 18px 18px 32px;
  display: flex;
  flex-direction: column;
  gap: 14px;
  overflow-wrap: anywhere;
  --text-3: var(--text-2);
  --red: var(--text-red);
  --orange: var(--text-orange);
  --green: var(--text-green);
  min-width: 0;
}
.hero {
  display: flex;
  flex-direction: column;
  gap: 14px;
  padding: 18px 18px 16px;
  border: 1px solid var(--glass-border);
  border-radius: var(--radius-lg);
  background: linear-gradient(145deg, var(--surface-raised), color-mix(in srgb, var(--glass-bg) 94%, var(--accent-soft)));
  box-shadow: var(--glass-specular), var(--card-highlight), var(--shadow-sm);
  backdrop-filter: var(--glass-blur);
  -webkit-backdrop-filter: var(--glass-blur);
}
.d :deep(.ds > header .a) {
  flex-wrap: wrap;
  justify-content: flex-end;
}
.d :deep(.ds > header .t) { flex-shrink: 0; }
.d :deep(.model-list .meta) { display: none; }
.d :deep(.model-list .off .main) { opacity: 1; }
.d :deep(.badge) { --badge-fg: color-mix(in srgb, var(--tone) 60%, var(--text)); }
.d :deep(.sr) { flex-wrap: wrap; }
.d :deep(.sr-txt) { flex: 1 1 125px; }
.d :deep(.sr-ctl) { margin-left: auto; }
.clear { color: var(--text-red); background: var(--surface-solid); }
.advanced { display: flex; flex-direction: column; gap: 12px; }
.advanced h3 { margin-top: 6px; font-size: 13px; }
.model-detail {
  padding-top: 8px;
  border-top: 1px solid var(--hairline);
  font-size: 12px;
}
.model-detail .sub { font-size: 12px; color: var(--text-2); }
.probe-actions {
  display: flex;
  align-items: center;
  justify-content: space-between;
  flex-wrap: wrap;
  gap: 6px;
  margin-bottom: 8px;
}
.probe-progress {
  margin: -2px 0 8px;
  color: var(--accent);
}
.top {
  display: flex;
  align-items: center;
  gap: 12px;
  min-width: 0;
}
.hero-actions { display: inline-flex; align-items: center; justify-content: flex-end; gap: 10px; flex: 0 0 auto; }
.quick-actions {
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  gap: 8px;
  padding-top: 2px;
}
.titles {
  flex: 1;
  min-width: 0;
}
.name {
  font-size: 17px;
  font-weight: 650;
  word-break: break-word;
  overflow-wrap: anywhere;
  color: var(--text);
}
.state {
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  gap: 6px;
  margin-top: 2px;
  font-size: 12.5px;
  font-weight: 600;
}
.state .faint {
  font-weight: 400;
}
.t-green { color: var(--text-green); }
.t-yellow { color: var(--text-orange); }
.t-orange { color: var(--text-orange); }
.t-red { color: var(--text-red); }
.t-neutral { color: var(--text-2); }
.maint {
  display: flex;
  flex-wrap: wrap;
  gap: 8px;
}
.d :deep(.kv .item) {
  min-width: 0;
}
.d :deep(.kv dd) {
  min-width: 0;
  overflow-wrap: anywhere;
  word-break: break-word;
}
.d :deep(.kv dd.mono) {
  font-variant-numeric: tabular-nums;
}
.inline-link:hover {
  color: var(--accent);
}
.quota {
  padding: 6px 8px;
  border-radius: 6px;
  font-size: 11.5px;
  color: var(--text-orange);
  background: color-mix(in srgb, var(--orange) 10%, transparent);
}
.inline-link {
  margin-right: 6px;
  font-size: 11.5px;
  text-decoration: underline dotted;
}
.small {
  font-size: 11.5px;
  line-height: 1.5;
}
.err {
  display: flex;
  align-items: center;
  gap: 8px;
  color: var(--text-2);
}
.err svg {
  width: 16px;
  height: 16px;
  color: var(--text-orange);
  flex-shrink: 0;
}
.sk {
  display: flex;
  flex-direction: column;
  gap: 10px;
}
.settings {
  display: flex;
  flex-direction: column;
  border-radius: var(--radius-md);
  background: color-mix(in srgb, var(--fill-3) 84%, transparent);
  box-shadow: inset 0 0 0 0.5px var(--hairline), inset 0 1px 0 color-mix(in srgb, white 42%, transparent);
  overflow: hidden;
}
.danger :deep(.v-danger),
.danger :deep(.v-danger:hover:not(:disabled)) {
  color: color-mix(in srgb, var(--text-red) 65%, var(--text));
  background: var(--surface-solid);
}
.danger :deep(.v-danger:hover:not(:disabled)) {
  background: color-mix(in srgb, var(--text-red) 8%, var(--surface-solid));
}
.danger {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 12px;
  padding: 12px 14px;
  border-radius: 14px;
  font-size: 13px;
  box-shadow: inset 0 0 0 0.5px color-mix(in srgb, var(--red) 35%, transparent);
  background: color-mix(in srgb, var(--red) 4%, transparent);
}
.danger .btn { min-width: 112px; min-height: 34px; justify-content: center; }
.probe {
  display: inline-flex;
  align-items: center;
  gap: 4px;
  font-size: 11.5px;
}
.probe svg {
  width: 14px;
  height: 14px;
}
.probe.ok {
  color: var(--text-green);
}
.probe.fail {
  color: var(--text-red);
}
.probe.running {
  color: var(--accent);
}
.d :deep(.ds:focus-within) {
  border-color: color-mix(in srgb, var(--accent) 36%, var(--glass-border));
  box-shadow: var(--glass-specular), var(--shadow-md), inset 0 0 0 1px color-mix(in srgb, var(--accent) 18%, transparent);
}
.spin {
  animation: spin 0.9s linear infinite;
}
@media (max-width: 560px) {
  .hero {
    padding: 14px;
  }
  .top {
    align-items: flex-start;
  }
  .d { padding-inline: 12px; }
  .d :deep(.ds) { padding-inline: 10px; }
  .d :deep(.cells) { grid-template-columns: repeat(2, minmax(0, 1fr)); }
  .d :deep(.cells > div) { grid-column: auto !important; }
  .d :deep(.cells .ck span) { white-space: normal; }
  .danger { flex-wrap: wrap; }
  .state {
    row-gap: 4px;
  }
}
</style>
