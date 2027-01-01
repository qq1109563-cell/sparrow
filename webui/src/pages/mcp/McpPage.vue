<script setup lang="ts">
import { computed, onMounted, ref, watch } from 'vue'
import { ChartBar, ChevronLeft, ChevronRight, KeyRound, Plug, Puzzle, RefreshCw, ScrollText, TriangleAlert } from '@lucide/vue'
import { api, ApiError, type Schemas } from '@/api/client'
import { inspector, openInspector, toast } from '@/stores/ui'
import { dateTime, integer, ms, percent, relative } from '@/utils/format'
import { errorDetail, errorTitle } from '@/utils/errors'
import { goPage, openApiKey } from '@/links'
import Page from '@/components/ui/Page.vue'
import Btn from '@/components/ui/Btn.vue'
import Card from '@/components/ui/Card.vue'
import Callout from '@/components/ui/Callout.vue'
import CopyText from '@/components/ui/CopyText.vue'
import Disclosure from '@/components/ui/Disclosure.vue'
import Empty from '@/components/ui/Empty.vue'
import Field from '@/components/ui/Field.vue'
import Meter from '@/components/ui/Meter.vue'
import NumberInput from '@/components/ui/NumberInput.vue'
import Segmented from '@/components/ui/Segmented.vue'
import Select from '@/components/ui/Select.vue'
import SettingsSection from '@/components/ui/SettingsSection.vue'
import Skeleton from '@/components/ui/Skeleton.vue'
import StatusDot from '@/components/ui/StatusDot.vue'
import Switch from '@/components/ui/Switch.vue'
import { adoptServer, useResource, useSection } from '@/composables/useResource'
import { keyBus } from '../keys/meta'
import McpLogDetail from './McpLogDetail.vue'
import { errorLabel, STATUS_LABEL, subjectOf, toolIcon, toolLabel, TOOLS } from './labels'

type Settings = Schemas['McpSettingsData']
type Log = Schemas['McpCallLogData']
type LogList = Schemas['McpLogListData']
type Stats = Schemas['McpStatsData']

const res = useResource<Settings>('/mcp', { successText: 'MCP 设置已保存' })
const adv = useSection(res, ['mediaTtlSeconds', 'maxRequestBodyBytes'])
const data = computed(() => res.data.value)
const d = computed(() => res.draft.value)

const MB = 1024 * 1024
const bodyMb = computed({
  get: () => (d.value ? Math.round((d.value.maxRequestBodyBytes / MB) * 10) / 10 : null),
  set: (v: number | null) => {
    if (d.value && v !== null) d.value.maxRequestBodyBytes = Math.round(v * MB)
  },
})
const ttlMin = computed({
  get: () => (d.value ? Math.round((d.value.mediaTtlSeconds / 60) * 10) / 10 : null),
  set: (v: number | null) => {
    if (d.value && v !== null) d.value.mediaTtlSeconds = Math.round(v * 60)
  },
})

const state = computed(() => {
  const s = data.value
  if (!s) return { label: '加载中', tone: 'gray' as const }
  if (!s.enabled) return { label: '已关闭', tone: 'gray' as const }
  if (!s.runtime.mounted) return { label: '装配失败', tone: 'orange' as const }
  return { label: '运行中', tone: 'green' as const }
})
const tools = computed(() => TOOLS.filter((t) => typeof data.value?.tools[t.name] === 'boolean'))
const enabledTools = computed(() => tools.value.filter((t) => data.value?.tools[t.name]).length)
const endpoint = computed(() => `${window.location.origin}${data.value?.runtime.path || '/mcp'}`)
const configJson = computed(() =>
  JSON.stringify({ mcpServers: { sparrow: { type: 'http', url: endpoint.value, headers: { Authorization: 'Bearer <YOUR_API_KEY>' } } } }, null, 2),
)
const bridgeCmd = computed(() => `npx -y mcp-remote ${endpoint.value} --header "Authorization: Bearer <YOUR_API_KEY>"`)
const serviceSummary = computed(() => `${data.value?.runtime.path || '/mcp'} · ${data.value?.runtime.mediaPath || '媒体资源'}`)

async function write(fn: (rev?: string) => Promise<{ data: Settings }>, ok: string): Promise<boolean> {
  try {
    const out = await fn(res.data.value?.revision)
    adoptServer(res, out.data)
    toast(ok, 'success')
    return true
  } catch (err) {
    if (err instanceof ApiError && err.code === 'REVISION_CONFLICT') {
      await res.load()
      toast('MCP 设置已在别处被修改', 'warning', '已载入最新数据，请重新操作。')
    } else toast(errorTitle(err), 'error', errorDetail(err), 7000)
    return false
  }
}

const busy = ref('')
async function toggleService(v: boolean): Promise<void> {
  busy.value = 'service'
  await write((rev) => api.patch<Settings>('/mcp', { enabled: v }, { ifMatch: rev }), v ? '已开启 MCP 服务' : '已关闭 MCP 服务')
  busy.value = ''
}
async function toggleTool(name: string, v: boolean): Promise<void> {
  busy.value = name
  await write((rev) => api.put<Settings>('/mcp/tools', { toolName: name, enabled: v }, { ifMatch: rev }), `已${v ? '开启' : '关闭'}「${toolLabel(name)}」`)
  busy.value = ''
}

// ---- keys that may use MCP ----
type KeySummary = Pick<Schemas['ApiKeyData'], 'keyId' | 'name' | 'enabled' | 'allowMcp'>
const keys = ref<KeySummary[] | null>(null)
const keysErr = ref('')
const keysOpen = ref(false)
let keysRequested = false
let keysSeq = 0
async function loadKeys(): Promise<void> {
  const current = ++keysSeq
  keys.value = null
  keysErr.value = ''
  try {
    const all: KeySummary[] = []
    for (let page = 1; ; page++) {
      const r = await api.get<Schemas['ApiKeyListData']>('/api-keys', { page, pageSize: 200 })
      if (current !== keysSeq) return
      for (const { keyId, name, enabled, allowMcp } of r.data.items) all.push({ keyId, name, enabled, allowMcp })
      if (!r.meta.hasNext) break
    }
    keys.value = all
  } catch (err) {
    if (current === keysSeq) keysErr.value = errorTitle(err)
  }
}
watch(() => keyBus.version, () => {
  if (keysOpen.value) loadKeys()
})
onMounted(() => {
  keysRequested = true
  loadKeys()
})
const mcpKeys = computed(() => keys.value?.filter((k) => k.allowMcp) ?? [])
const serviceReady = computed(() => Boolean(data.value?.enabled && data.value.runtime.mounted))
const toolsReady = computed(() => serviceReady.value && enabledTools.value > 0)
const keyReady = computed(() => mcpKeys.value.some((k) => k.enabled))
const onboardingSteps = computed(() => [
  { label: '开启 MCP 服务', detail: serviceReady.value ? '服务已运行' : '打开服务总开关', done: serviceReady.value },
  { label: '启用工具 / 搜索来源', detail: toolsReady.value ? `${enabledTools.value} 个工具可用` : '至少启用一个工具', done: toolsReady.value },
  { label: '准备 MCP API Key', detail: keyReady.value ? '已有可用 Key' : '创建并启用 MCP 权限', done: keyReady.value },
])
const nextStep = computed(() => onboardingSteps.value.find((step) => !step.done) ?? null)
async function continueOnboarding(): Promise<void> {
  if (!data.value) return
  if (!serviceReady.value) { await toggleService(true); return }
  if (!toolsReady.value) { document.querySelector('.tools-card')?.scrollIntoView({ behavior: 'smooth', block: 'start' }); return }
  if (!keyReady.value) { goPage('/keys'); return }
  document.querySelector('.config-card')?.scrollIntoView({ behavior: 'smooth', block: 'start' })
}

// ---- stats & logs ----
const period = ref<'today' | 'month'>('today')
const stats = ref<Stats | null>(null)
const statsErr = ref('')
const activityOpen = ref(false)
let activityRequested = false
async function loadStats(): Promise<void> {
  try {
    stats.value = (await api.get<Stats>('/mcp/stats', { period: period.value })).data
    statsErr.value = ''
  } catch (err) {
    statsErr.value = errorTitle(err)
  }
}
const statTotals = computed(() => {
  const items = stats.value?.items || []
  const calls = items.reduce((a, r) => a + r.calls, 0)
  const success = items.reduce((a, r) => a + r.success, 0)
  const failed = items.reduce((a, r) => a + r.failed, 0)
  const avg = calls ? items.reduce((a, r) => a + r.avgElapsedMs * r.calls, 0) / calls : null
  return { calls, success, failed, avg, max: Math.max(1, ...items.map((r) => r.calls)) }
})

const tool = ref('')
const key = ref('')
const page = ref(1)
const PAGE = 20
const logs = ref<LogList | null>(null)
const logsLoading = ref(false)
const logsErr = ref('')
const now = ref(Date.now())
let seq = 0
async function loadLogs(): Promise<void> {
  const my = ++seq
  logsLoading.value = true
  try {
    const r = await api.get<LogList>('/mcp/logs', {
      period: period.value,
      toolName: tool.value || undefined,
      apiKeyName: key.value || undefined,
      page: page.value,
      pageSize: PAGE,
    })
    if (my !== seq) return
    logs.value = r.data
    logsErr.value = ''
    now.value = Date.now()
  } catch (err) {
    if (my === seq) logsErr.value = errorTitle(err)
  } finally {
    if (my === seq) logsLoading.value = false
  }
}
watch(period, () => {
  page.value = 1
  if (activityOpen.value) {
    loadStats()
    loadLogs()
  }
})
watch([tool, key], () => {
  page.value = 1
  if (activityOpen.value) loadLogs()
})
function go(dlt: number): void {
  if (!activityOpen.value) return
  page.value = Math.max(1, page.value + dlt)
  loadLogs()
}
function refreshLogs(): void {
  if (!activityOpen.value) return
  loadLogs()
}
function refresh(): void {
  res.load()
  if (keysOpen.value) loadKeys()
  if (activityOpen.value) {
    loadStats()
    loadLogs()
  }
}
function onKeysOpen(open: boolean): void {
  keysOpen.value = open
  if (open && !keysRequested) {
    keysRequested = true
    loadKeys()
  }
}
function onActivityOpen(open: boolean): void {
  activityOpen.value = open
  if (open && !activityRequested) {
    activityRequested = true
    loadStats()
    loadLogs()
  }
}

function openLog(l: Log): void {
  openInspector(`mcplog:${l.id}`, 'MCP 调用详情', McpLogDetail, { log: l }, `${toolLabel(l.toolName)} · ${dateTime(l.createdAt)}`)
}
const selected = computed(() => (inspector.open && inspector.key.startsWith('mcplog:') ? inspector.key.slice(7) : ''))

const toolOptions = computed(() => [{ value: '', label: '全部工具' }, ...tools.value.map((t) => ({ value: t.name, label: t.label }))])
const keyOptions = computed(() => [{ value: '', label: '全部 Key' }, ...(keys.value ?? []).map((k) => ({ value: k.name, label: k.name }))])

</script>

<template>
  <Page title="MCP" subtitle="Sparrow 自带的 MCP 服务：让 Claude Code、Cursor 等客户端直接调用搜索、抓取、图片和视频工具。">
    <template #actions>
      <Btn icon title="刷新" @click="refresh"><RefreshCw /></Btn>
    </template>

    <Callout v-if="res.error.value" tone="danger" compact>MCP 设置加载失败：{{ errorTitle(res.error.value) }}</Callout>

    <div class="top">
      <Card class="mcp-card status-card" title="服务状态">
        <template #icon><Plug /></template>
        <template #actions>
          <Switch :model-value="data?.enabled" :loading="busy === 'service'" :disabled="!data" label="MCP 总开关" @update:model-value="toggleService" />
        </template>
        <div v-if="!data" class="skl"><Skeleton h="28px" w="40%" /><Skeleton h="14px" /><Skeleton h="14px" w="60%" /></div>
        <template v-else>
          <div class="status">
            <StatusDot :tone="state.tone" :size="10" :pulse="state.tone === 'green'" />
            <span class="st">{{ state.label }}</span>
            <span class="faint">· 已启用 {{ enabledTools }}/{{ tools.length }} 个工具</span>
          </div>
          <Callout v-if="data.runtime.reason" tone="warning" compact><TriangleAlert /> {{ data.runtime.reason }}</Callout>
          <div class="endpoint">
            <div>
              <p class="endpoint-label">服务地址</p>
              <CopyText :text="endpoint" />
            </div>
            <span class="endpoint-hint">HTTP / Streamable HTTP</span>
          </div>
          <Disclosure title="服务详情" :summary="serviceSummary" :count="keys ? mcpKeys.length : undefined" :open="keysOpen" @update:open="onKeysOpen">
            <dl class="kv">
              <div><dt>服务路径</dt><dd class="mono">{{ data.runtime.path }}</dd></div>
              <div><dt>媒体资源路径</dt><dd class="mono">{{ data.runtime.mediaPath }}</dd></div>
            </dl>
            <div class="keys">
              <p class="kt">已授权 MCP 的 API Key <span v-if="keys" class="faint">{{ mcpKeys.length }} 个</span></p>
              <p v-if="keysErr" class="small c-red" role="alert">加载 API Key 失败：{{ keysErr }}</p>
              <Skeleton v-else-if="!keys" h="26px" w="60%" r="999px" />
              <div v-else-if="mcpKeys.length" class="chips">
                <button v-for="k in mcpKeys" :key="k.keyId" type="button" class="chip" :class="{ off: !k.enabled }" @click="openApiKey(k.keyId)">
                  <KeyRound />{{ k.name }}<span v-if="!k.enabled" class="faint">（已停用）</span>
                </button>
              </div>
              <p v-else class="faint small">还没有 Key 开启 MCP。请到「下游 API Key」里为某个 Key 开启。</p>
              <Btn size="sm" variant="ghost" @click="goPage('/keys')">管理 API Key</Btn>
            </div>
          </Disclosure>
        </template>
      </Card>

      <div class="mcp-steps" role="note">
        <b>接入 MCP</b>
        <ol><li v-for="step in onboardingSteps" :key="step.label" :class="{ done: step.done, active: nextStep?.label === step.label }"><span class="step-copy"><strong>{{ step.label }}</strong><small>{{ step.detail }}</small></span></li></ol>
        <Btn size="sm" variant="ghost" @click="continueOnboarding"><KeyRound /> {{ nextStep ? `继续：${nextStep.label}` : '查看接入配置' }}</Btn>
      </div>
      <Card class="mcp-card config-card" title="接入方式" subtitle="在 MCP 客户端里填入以下配置，把 &lt;YOUR_API_KEY&gt; 换成开启了 MCP 的 Key">
        <template #icon><Puzzle /></template>
        <p class="lbl">HTTP 客户端（Claude Code / Cursor 等）</p>
        <div class="code">
          <div class="code-head">
            <span class="code-caption">mcp.json</span>
            <CopyText class="copy-pill" :text="configJson" display="复制" />
          </div>
          <pre>{{ configJson }}</pre>
        </div>
        <p class="lbl">不支持 HTTP 的客户端，用 mcp-remote 桥接</p>
        <div class="code">
          <div class="code-head">
            <span class="code-caption">终端命令</span>
            <CopyText class="copy-pill" :text="bridgeCmd" display="复制" />
          </div>
          <pre>{{ bridgeCmd }}</pre>
        </div>
      </Card>
    </div>

    <Card class="mcp-card tools-card" title="工具" subtitle="关闭后，所有客户端都无法调用该工具；单个 Key 能用哪些工具在「下游 API Key」里设置">
      <template #icon><Puzzle /></template>
      <div v-if="!data" class="tools"><Skeleton v-for="t in TOOLS" :key="t.name" h="84px" r="10px" /></div>
      <div v-else class="tools">
        <div v-for="t in tools" :id="`tool-${t.name}`" :key="t.name" class="tool" :class="{ off: !data.tools[t.name] || !data.enabled || !data.runtime.mounted }" role="group" :aria-labelledby="`tool-name-${t.name}`">
          <span class="ti"><component :is="t.icon" /></span>
          <div class="tt">
            <p :id="`tool-name-${t.name}`" class="tn">{{ t.label }} <span class="mono faint">{{ t.name }}</span></p>
            <p class="td">{{ t.desc }}</p>
          </div>
          <div class="tool-toggle">
            <span>{{ data.tools[t.name] ? '已启用' : '已关闭' }}</span>
            <Switch :model-value="Boolean(data.tools[t.name])" :loading="busy === t.name" :label="t.label" @update:model-value="(v: boolean) => toggleTool(t.name, v)" />
          </div>
        </div>
      </div>
      <Callout v-if="data && !data.enabled" tone="warning" compact>MCP 总开关已关闭，工具开关暂不生效。</Callout>
      <Callout v-else-if="data && !data.runtime.mounted" tone="danger" compact>MCP 装配失败，工具暂不可用。</Callout>
    </Card>

    <Disclosure title="高级设置" summary="媒体链接有效期 · 请求体大小上限" :default-open="false">
      <SettingsSection
        title="媒体与请求限制"
        description="调整工具返回的媒体链接有效期和整个 JSON 请求体上限。"
        :loading="res.loading.value && !d"
        :dirty="adv.dirty.value"
        :saving="adv.saving.value"
        @save="adv.save()"
        @reset="adv.reset()"
      >
        <template v-if="d">
          <Field inline label="媒体链接有效期" hint="工具返回的图片 / 视频链接多久后失效（1 分钟 – 7 天）">
            <NumberInput v-model="ttlMin" :min="1" :max="10080" unit="分钟" />
          </Field>
          <Field inline label="请求体上限" hint="限制整个 JSON 请求体（1 – 256 MB），含内联图片。">
            <NumberInput v-model="bodyMb" :min="1" :max="256" unit="MB" />
          </Field>
        </template>
      </SettingsSection>
    </Disclosure>

    <Disclosure class="activity-disclosure" title="调用记录与统计" :summary="period === 'today' ? '今天' : '本月'" :count="statTotals.calls" :open="activityOpen" @update:open="onActivityOpen">
      <div class="bottom">
        <Card title="调用统计" :subtitle="period === 'today' ? '今天' : '本月'" flush>
        <template #icon><ChartBar /></template>
        <template #actions>
          <Segmented
            v-model="period"
            size="sm"
            :options="[
              { value: 'today', label: '今天' },
              { value: 'month', label: '本月' },
            ]"
          />
        </template>
        <p v-if="statsErr" class="state">{{ statsErr }}</p>
        <div v-else-if="!stats" class="skl pad"><Skeleton v-for="i in 3" :key="i" h="14px" /></div>
        <Empty v-else-if="!stats.items.length" title="这段时间还没有调用" />
        <div v-else class="stats">
          <div class="sum">
            <div><p class="k">调用</p><p class="v">{{ integer(statTotals.calls) }}</p></div>
            <div><p class="k">成功</p><p class="v c-green">{{ integer(statTotals.success) }}</p></div>
            <div><p class="k">失败</p><p class="v" :class="{ 'c-red': statTotals.failed }">{{ integer(statTotals.failed) }}</p></div>
            <div><p class="k">平均耗时</p><p class="v">{{ ms(statTotals.avg) }}</p></div>
          </div>
          <button
            v-for="r in stats.items"
            :key="r.toolName"
            type="button"
            class="srow"
            :class="{ on: tool === r.toolName }"
            title="只看这个工具的调用记录"
            @click="tool = tool === r.toolName ? '' : r.toolName"
          >
            <span class="s1">
              <component :is="toolIcon(r.toolName)" class="si" />
              <span class="sn">{{ toolLabel(r.toolName) }}</span>
              <span class="num">{{ integer(r.calls) }} 次</span>
            </span>
            <Meter :value="(r.calls / statTotals.max) * 100" :warn="101" :danger="101" />
            <span class="s2 faint">
              <span>成功 {{ integer(r.success) }}</span>
              <span>失败 <b :class="{ 'c-red': r.failed }">{{ integer(r.failed) }}</b></span>
              <span>成功率 {{ percent(r.success, r.calls) }}</span>
              <span>平均 {{ ms(r.avgElapsedMs) }}</span>
              <span>最近 {{ relative(r.lastAt * 1000, now) }}</span>
            </span>
          </button>
        </div>
        </Card>

        <Card title="调用记录" subtitle="包括被拒绝、没有发出上游请求的调用；点击查看详情" flush>
        <template #icon><ScrollText /></template>
        <template #actions>
          <Select v-model="tool" width="120px" :options="toolOptions" />
          <Select v-model="key" width="130px" :options="keyOptions" />
          <Btn size="sm" variant="ghost" icon title="刷新" :loading="logsLoading" @click="refreshLogs"><RefreshCw /></Btn>
        </template>
        <p v-if="logsErr" class="state">{{ logsErr }}</p>
        <div v-else class="logs">
          <template v-if="logsLoading && !logs">
            <div v-for="i in 8" :key="i" class="pad"><Skeleton h="14px" /></div>
          </template>
          <Empty v-else-if="!logs?.items.length" title="没有调用记录" :detail="tool || key ? '换个筛选条件试试' : undefined" />
          <div v-else :class="{ dim: logsLoading }">
            <button
              v-for="l in logs.items"
              :key="l.id"
              type="button"
              class="lrow"
              :class="[`s-${l.status}`, { sel: selected === String(l.id) }]"
              @click="openLog(l)"
            >
              <span class="lt mono">{{ dateTime(l.createdAt) }}</span>
              <span class="ls"><i class="dot" />{{ STATUS_LABEL[l.status] || l.status }}</span>
              <span class="ltool"><component :is="toolIcon(l.toolName)" class="si" />{{ toolLabel(l.toolName) }}</span>
              <span class="lq truncate" :title="subjectOf(l).value">{{ subjectOf(l).value || '—' }}</span>
              <span class="lm mono">{{ ms(l.elapsedMs) }}<span class="faint"> · {{ l.resultCount }} 项</span></span>
              <span class="lk truncate">
                <span v-if="l.errorCode" class="c-red">{{ errorLabel(l.errorCode) }}</span>
                <span v-else class="faint">{{ l.apiKeyName || '—' }}</span>
              </span>
            </button>
          </div>
        </div>
        <div class="pager">
          <span class="faint">第 {{ page }} 页</span>
          <Btn icon size="sm" :disabled="page <= 1 || logsLoading" @click="go(-1)"><ChevronLeft /></Btn>
          <Btn icon size="sm" :disabled="!logs?.hasNext || logsLoading" @click="go(1)"><ChevronRight /></Btn>
        </div>
        </Card>
      </div>
    </Disclosure>
  </Page>
</template>

<style scoped>
.err {
  padding: 10px 14px;
  border-radius: var(--radius-md);
  color: var(--red);
  background: color-mix(in srgb, var(--red) 10%, transparent);
  font-size: 12.5px;
}
.top,
.bottom {
  display: grid;
  grid-template-columns: minmax(0, 1fr) minmax(0, 1fr);
  gap: 16px;
  align-items: stretch;
}
.mcp-card {
  overflow: hidden;
  border-color: color-mix(in srgb, var(--border) 68%, var(--accent) 32%);
  background: color-mix(in srgb, var(--surface) 88%, var(--accent-soft) 12%);
  box-shadow: 0 18px 44px color-mix(in srgb, var(--text) 7%, transparent), inset 0 1px 0 color-mix(in srgb, var(--surface-solid) 38%, transparent);
}
.config-card {
  background: linear-gradient(145deg, color-mix(in srgb, var(--surface) 88%, var(--accent-soft) 12%), color-mix(in srgb, var(--surface-raised) 92%, var(--blue) 8%));
}
.config-card :deep(.card-body) { gap: 14px; }
.bottom {
  grid-template-columns: minmax(0, 1fr) minmax(0, 1.7fr);
}
@container (max-width: 1000px) {
  .top,
  .bottom {
    grid-template-columns: minmax(0, 1fr);
  }
}
.skl {
  display: flex;
  flex-direction: column;
  gap: 10px;
}
.pad {
  padding: 12px 14px;
}
.status {
  display: flex;
  align-items: center;
  gap: 8px;
  font-size: 12.5px;
}
.endpoint {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 12px;
  margin-top: 12px;
  padding: 11px 12px;
  border: 1px solid color-mix(in srgb, var(--accent-line) 72%, var(--border));
  border-radius: 14px;
  background: color-mix(in srgb, var(--surface-raised) 82%, var(--accent-soft) 18%);
}
.endpoint-label {
  margin-bottom: 3px;
  color: var(--text-3);
  font-size: 10.5px;
  letter-spacing: .02em;
}
.endpoint-hint {
  flex: 0 0 auto;
  color: var(--text-3);
  font-size: 10.5px;
  white-space: nowrap;
}
.status-card :deep(.disclosure) {
  margin-top: 10px;
  border-color: color-mix(in srgb, var(--border) 72%, var(--accent));
  background: color-mix(in srgb, var(--surface-raised) 76%, var(--accent-soft) 24%);
}
.status-card :deep(.disclosure .content) {
  padding: 10px 12px 12px;
}
.st {
  font-family: var(--font-display);
  font-size: 20px;
  font-weight: 700;
}
.warn {
  display: flex;
  align-items: center;
  gap: 6px;
  margin-top: 8px;
  font-size: 12px;
  color: var(--orange);
}
.warn svg {
  width: 14px;
  height: 14px;
}
.kv {
  margin: 12px 0 0;
  display: grid;
  grid-template-columns: repeat(2, minmax(0, 1fr));
  gap: 10px 16px;
}
.kv .full {
  grid-column: 1 / -1;
}
dt {
  font-size: 11px;
  color: var(--text-3);
}
dd {
  margin: 2px 0 0;
  font-size: 12.5px;
  min-width: 0;
}
.keys {
  margin-top: 14px;
  padding-top: 12px;
  border-top: 0.5px solid var(--hairline);
  display: flex;
  flex-direction: column;
  align-items: flex-start;
  gap: 8px;
}
.kt {
  font-size: 12px;
  font-weight: 600;
}
.chips {
  display: flex;
  flex-wrap: wrap;
  gap: 6px;
}
.chip {
  display: inline-flex;
  align-items: center;
  gap: 5px;
  height: 26px;
  padding: 0 10px;
  border-radius: 999px;
  font-size: 12px;
  background: var(--fill-2);
}
.chip:hover {
  color: var(--accent);
}
.chip svg {
  width: 12px;
  height: 12px;
  color: var(--yellow);
}
.small {
  font-size: 12px;
}
.lbl {
  margin: 0 0 6px;
  font-size: 12px;
  color: var(--text-2);
}
.lbl:not(:first-child) {
  margin-top: 12px;
}
.code {
  display: flex;
  flex-direction: column;
  gap: 0;
  padding: 10px;
  border: 0.5px solid color-mix(in srgb, var(--border) 72%, var(--accent) 28%);
  border-radius: 16px;
  background: color-mix(in srgb, var(--surface-sunken) 78%, var(--accent-soft) 22%);
  box-shadow: inset 0 1px 0 color-mix(in srgb, var(--surface-solid) 36%, transparent);
}
.code-head {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 10px;
  width: 100%;
  margin-bottom: 7px;
}
.code-caption { color: var(--text-3); font-size: 10.5px; }
.copy-pill {
  flex-shrink: 0;
  padding: 0 9px;
  border-radius: 999px;
  color: var(--accent);
  background: color-mix(in srgb, var(--accent-soft) 78%, transparent);
}
.copy-pill :deep(.t) { font-family: var(--font-sans); font-size: 11px; font-weight: 600; }
.copy-pill :deep(.b) { width: 18px; height: 18px; color: currentColor; }
.copy-pill :deep(.b.done) { color: var(--green); background: color-mix(in srgb, var(--green) 16%, transparent); }
.copy-pill :deep(.b:hover) { background: transparent; }
.code pre {
  width: 100%;
  min-width: 0;
  margin: 0;
  padding: 3px 4px 2px;
  background: transparent;
  box-shadow: none;
  font-family: var(--font-mono);
  font-size: 11.5px;
  line-height: 1.55;
  white-space: pre;
  overflow-x: auto;
  scroll-behavior: smooth;
  overscroll-behavior-inline: contain;
  scrollbar-width: thin;
}
.cp {
  flex-shrink: 0;
  margin-top: 6px;
}
.tools {
  display: grid;
  grid-template-columns: repeat(auto-fill, minmax(min(300px, 100%), 1fr));
  gap: 10px;
  align-items: stretch;
}
.tool {
  display: flex;
  align-items: center;
  gap: 12px;
  height: 100%;
  padding: 13px 14px;
  border: 0.5px solid color-mix(in srgb, var(--border) 76%, transparent);
  border-radius: 16px;
  background: color-mix(in srgb, var(--surface-raised) 86%, var(--accent-soft) 14%);
  box-shadow: inset 0 1px 0 color-mix(in srgb, var(--surface-solid) 28%, transparent);
  transition: opacity 0.2s, border-color 0.2s, transform 0.2s;
}
.tool:hover { border-color: color-mix(in srgb, var(--accent) 36%, var(--border)); transform: translateY(-1px); }
.tool.off .ti {
  color: var(--text-3);
  background: var(--fill-2);
}
.ti {
  display: grid;
  place-items: center;
  width: 34px;
  height: 34px;
  border-radius: 9px;
  flex-shrink: 0;
  color: var(--green);
  background: color-mix(in srgb, var(--green) 14%, transparent);
}
.ti svg {
  width: 17px;
  height: 17px;
}
.tt {
  flex: 1;
  min-width: 0;
}
.tn {
  font-weight: 600;
}
.tn .mono {
  font-weight: 400;
  font-size: 10.5px;
}
.td {
  margin-top: 2px;
  font-size: 11.5px;
  color: var(--text-3);
}
.tool-toggle {
  display: inline-flex;
  align-items: center;
  gap: 8px;
  flex-shrink: 0;
  color: var(--text-3);
  font-size: 10.5px;
}
.tool:not(.off) .tool-toggle { color: var(--green); }
.note {
  margin-top: 10px;
  font-size: 12px;
  color: var(--orange);
}
.state {
  padding: 40px 16px;
  text-align: center;
  color: var(--text-3);
}
.stats {
  border-top: 0.5px solid var(--hairline);
}
.sum {
  display: flex;
  flex-wrap: wrap;
  gap: 8px 26px;
  padding: 12px 14px;
  border-bottom: 0.5px solid var(--hairline);
}
.k {
  font-size: 11px;
  color: var(--text-3);
}
.v {
  font-family: var(--font-display);
  font-size: 17px;
  font-weight: 650;
  font-variant-numeric: tabular-nums;
}
.srow {
  display: flex;
  flex-direction: column;
  gap: 5px;
  width: 100%;
  padding: 10px 14px;
  text-align: left;
  border-bottom: 0.5px solid var(--hairline);
}
.srow:hover {
  background: var(--fill-3);
}
.srow.on {
  background: var(--accent-soft);
}
.s1 {
  display: flex;
  align-items: center;
  gap: 8px;
  font-size: 12.5px;
}
.sn {
  flex: 1;
  font-weight: 550;
}
.si {
  width: 13px;
  height: 13px;
  color: var(--text-3);
  flex-shrink: 0;
}
.s2 {
  display: flex;
  flex-wrap: wrap;
  gap: 2px 12px;
  font-size: 11.5px;
}
.logs {
  container-type: inline-size;
  border-top: 0.5px solid var(--hairline);
}
.lrow {
  display: grid;
  grid-template-columns: 108px 62px 92px minmax(120px, 2fr) 96px minmax(70px, 0.8fr);
  grid-template-areas: 'lt ls ltool lq lm lk';
  align-items: center;
  column-gap: 10px;
  width: 100%;
  min-height: 36px;
  padding: 0 14px;
  text-align: left;
  font-size: 12.5px;
  border-bottom: 0.5px solid var(--hairline);
}
.lrow:hover {
  background: var(--fill-3);
}
.lrow.sel {
  background: var(--accent-soft);
}
.s-success { --tone: var(--green); }
.s-error { --tone: var(--red); }
.s-timeout,
.s-denied { --tone: var(--orange); }
.s-running { --tone: var(--blue); }
.lt { grid-area: lt; font-size: 11.5px; color: var(--text-2); }
.ls { grid-area: ls; display: inline-flex; align-items: center; gap: 5px; font-size: 12px; color: var(--tone); }
.ltool { grid-area: ltool; display: inline-flex; align-items: center; gap: 5px; white-space: nowrap; }
.lq { grid-area: lq; }
.lm { grid-area: lm; text-align: right; font-size: 11.5px; white-space: nowrap; }
.lk { grid-area: lk; text-align: right; font-size: 11.5px; }
.dot {
  width: 7px;
  height: 7px;
  border-radius: 50%;
  background: var(--tone);
}
.dim {
  opacity: 0.55;
}
.pager {
  display: flex;
  align-items: center;
  justify-content: flex-end;
  gap: 8px;
  padding: 8px 14px 10px;
  font-size: 12px;
}
.activity-disclosure {
  margin-top: 2px;
}
.activity-disclosure :deep(.content) {
  padding: 12px;
}
@container (max-width: 640px) {
  .lrow {
    grid-template-columns: minmax(0, 1fr) auto;
    grid-template-areas: 'ltool ls' 'lq lq' 'lt lm' 'lk lk';
    row-gap: 3px;
    padding: 9px 12px;
  }
  .lk {
    text-align: left;
  }
  .lt {
    font-size: 11px;
    color: var(--text-3);
  }
}

/* Rome refinement: semantic accent surfaces and explicit controls. */
.mcp-card {
  border-color: color-mix(in srgb, var(--accent-line) 72%, var(--border));
  background: color-mix(in srgb, var(--rome-glass, var(--surface)) 88%, var(--accent-soft) 12%);
  box-shadow: inset 0 1px 0 color-mix(in srgb, var(--surface-solid) 52%, transparent), 0 18px 42px -26px var(--accent-glow, color-mix(in srgb, var(--accent) 42%, transparent));
}
.status-card .status { padding: 8px 10px; border-radius: 14px; background: color-mix(in srgb, var(--accent-soft) 58%, transparent); }
.status-card .kv { padding: 12px; border: 1px solid color-mix(in srgb, var(--border) 72%, var(--accent)); border-radius: 14px; background: color-mix(in srgb, var(--surface-raised) 76%, transparent); }
.status-card .keys { margin-top: 14px; padding: 14px; border: 1px solid color-mix(in srgb, var(--border) 72%, var(--accent)); border-radius: 14px; background: color-mix(in srgb, var(--surface-raised) 68%, var(--accent-soft) 32%); }
.config-card { background: linear-gradient(145deg, color-mix(in srgb, var(--surface) 88%, var(--accent-soft) 12%), color-mix(in srgb, var(--surface-raised) 90%, var(--accent-soft) 10%)); }
.code { border-color: color-mix(in srgb, var(--accent-line) 72%, var(--border)); background: color-mix(in srgb, var(--surface-sunken) 86%, var(--accent-soft) 14%); box-shadow: inset 0 1px 0 color-mix(in srgb, var(--surface-solid) 70%, transparent), 0 10px 24px -18px var(--accent-glow, color-mix(in srgb, var(--accent) 32%, transparent)); }
.code-caption { color: color-mix(in srgb, var(--accent) 74%, var(--text-2)); font-weight: 650; letter-spacing: .03em; text-transform: uppercase; }
.copy-pill { color: var(--accent); background: var(--accent-soft); border: 1px solid var(--accent-line); transition: transform .18s ease, background .18s ease; }
.copy-pill:hover { background: color-mix(in srgb, var(--accent-soft) 78%, var(--surface)); transform: translateY(-1px); }
.tools-card { margin-top: 2px; }
.tool { position: relative; border-color: color-mix(in srgb, var(--border) 68%, var(--accent) 32%); background: color-mix(in srgb, var(--surface-raised) 82%, var(--accent-soft) 18%); }
.tool:not(.off)::after { content: 'ON'; position: absolute; top: 9px; right: 12px; font: 700 9px/1 var(--font-mono); letter-spacing: .08em; color: var(--green); opacity: .82; }
.tool.off { opacity: .7; background: color-mix(in srgb, var(--surface-sunken) 88%, transparent); }
.tool-toggle { padding: 5px 7px 5px 9px; border: 1px solid color-mix(in srgb, var(--border) 75%, var(--accent)); border-radius: 999px; background: color-mix(in srgb, var(--surface) 70%, transparent); }
.tool:not(.off) .tool-toggle { border-color: color-mix(in srgb, var(--green) 42%, var(--border)); background: color-mix(in srgb, var(--green) 9%, var(--surface)); }
.lrow { border-color: color-mix(in srgb, var(--border) 75%, var(--accent) 25%); background: color-mix(in srgb, var(--surface-raised) 78%, var(--accent-soft) 22%); }
.lrow:hover, .lrow.sel { border-color: color-mix(in srgb, var(--accent) 55%, var(--border)); background: color-mix(in srgb, var(--accent-soft) 70%, var(--surface-raised)); }
.mcp-card { border-radius: 20px; }
.mcp-steps, .mcp-card :deep(.disclosure), .status-card .status, .status-card .kv, .status-card .keys, .code, .tool, .lrow { border-radius: 14px; }
.mcp-steps { display: grid; grid-template-columns: auto minmax(0, 1fr) auto; align-items: center; gap: 12px; padding: 10px 14px; border: 1px solid var(--border); background: color-mix(in srgb, var(--surface-solid) 62%, transparent); color: var(--text-2); }
.mcp-steps ol { display: flex; flex-wrap: wrap; gap: 8px; margin: 0; padding: 0; list-style: none; }
.mcp-steps li { display: inline-flex; align-items: center; gap: 6px; min-height: 28px; padding: 4px 10px; border: 1px solid var(--border); border-radius: 999px; background: color-mix(in srgb, var(--surface-raised) 78%, transparent); font-size: 12px; line-height: 1.3; }
.mcp-steps li::before { display: grid; place-items: center; width: 20px; height: 20px; border-radius: 50%; background: var(--accent-soft); color: var(--accent); content: counter(list-item); font-size: 11px; font-weight: 700; }
.mcp-steps li.done { border-color: color-mix(in srgb, var(--green) 48%, var(--border)); background: color-mix(in srgb, var(--green) 10%, var(--surface-raised)); }
.mcp-steps li.done::before { background: var(--green); color: var(--surface-solid); content: '✓'; }
.mcp-steps li.active { border-color: var(--accent); box-shadow: 0 0 0 2px color-mix(in srgb, var(--accent) 16%, transparent); }
.step-copy { display: inline-flex; flex-direction: column; gap: 1px; }
.step-copy small { color: var(--text-3); font-size: 10.5px; }
@media (max-width: 640px) { .mcp-steps { grid-template-columns: 1fr; align-items: stretch; } }
</style>
