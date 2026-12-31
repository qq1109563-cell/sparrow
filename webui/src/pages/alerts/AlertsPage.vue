<script setup lang="ts">
import { computed, onMounted, ref, watch } from 'vue'
import { BellOff, BellRing, ExternalLink, RefreshCw, TriangleAlert } from '@lucide/vue'
import { api, enc, type Schemas } from '@/api/client'
import type { Operation } from '@/api/operations'
import { runAction, useResource } from '@/composables/useResource'
import { toast } from '@/stores/ui'
import { errorTitle } from '@/utils/errors'
import { dateTime, humanSeconds, relative } from '@/utils/format'
import Page from '@/components/ui/Page.vue'
import Card from '@/components/ui/Card.vue'
import SettingsSection from '@/components/ui/SettingsSection.vue'
import Disclosure from '@/components/ui/Disclosure.vue'
import Field from '@/components/ui/Field.vue'
import Switch from '@/components/ui/Switch.vue'
import NumberInput from '@/components/ui/NumberInput.vue'
import Select from '@/components/ui/Select.vue'
import Segmented from '@/components/ui/Segmented.vue'
import Badge from '@/components/ui/Badge.vue'
import Btn from '@/components/ui/Btn.vue'
import Empty from '@/components/ui/Empty.vue'
import Skeleton from '@/components/ui/Skeleton.vue'
import Pager from '@/components/ui/Pager.vue'
import OpProgress from '@/components/ui/OpProgress.vue'
import { useOperation } from '@/composables/useOperation'
import { IMPACT, MIN_IMPACT_OPTIONS, PROVIDERS, providerLabel, statusLabel, type Provider } from './labels'

type Settings = Schemas['StatusAlertSettingsData']
type Incident = Schemas['StatusIncidentData']
type IncidentList = Schemas['StatusIncidentListData']
type View = 'active' | 'history' | 'muted'

// ── settings ──
const res = useResource<Settings>('/status-alerts/settings')
const { draft, dirty, saving, loading, error } = res

function hasTarget(p: Provider): boolean {
  return Boolean(draft.value?.targets.includes(p))
}
function setTarget(p: Provider, on: boolean): void {
  if (!draft.value) return
  const set = new Set(draft.value.targets)
  if (on) set.add(p)
  else set.delete(p)
  draft.value.targets = PROVIDERS.map((x) => x.value).filter((v) => set.has(v))
}

// ── incidents ──
const view = ref<View>('active')
const provider = ref<'' | Provider>('')
const items = ref<Incident[]>([])
const total = ref<number | null>(null)
const page = ref(1)
const pageSize = 20
const listLoading = ref(true)
const listError = ref('')
const busy = ref('')

const VIEWS: { value: View; label: string }[] = [
  { value: 'active', label: '当前事件' },
  { value: 'history', label: '历史事件' },
  { value: 'muted', label: '已静音' },
]
const providerOptions = computed(() => [{ value: '' as '' | Provider, label: '全部服务' }, ...PROVIDERS.map((p) => ({ value: p.value as '' | Provider, label: p.label }))])

let seq = 0
async function loadList(p = page.value): Promise<void> {
  const mine = ++seq
  listLoading.value = true
  total.value = null
  listError.value = ''
  try {
    const r = await api.get<IncidentList>('/status-alerts/incidents', {
      view: view.value,
      provider: provider.value || undefined,
      page: p,
      pageSize,
    })
    if (mine !== seq) return
    items.value = r.data.items
    total.value = r.meta.total ?? r.data.items.length
    page.value = p
    listError.value = ''
  } catch (err) {
    if (mine !== seq) return
    listError.value = errorTitle(err)
    items.value = []
    total.value = null
  } finally {
    if (mine === seq) listLoading.value = false
  }
}
watch([view, provider], () => loadList(1))
onMounted(() => loadList(1))

const refresher = useOperation()
async function refresh(): Promise<void> {
  const op = await refresher.run(() => api.post<Operation>('/status-alerts/actions/refresh'))
  if (op?.status === 'succeeded') {
    const list = ((op.result as { refreshedProviders?: string[] } | null)?.refreshedProviders || []).map(providerLabel)
    toast(list.length ? `已刷新：${list.join('、')}` : '没有需要刷新的服务', list.length ? 'success' : 'warning', list.length ? undefined : '请先在订阅设置里选择监控目标。')
    loadList(1)
  }
}

async function mute(i: Incident): Promise<void> {
  busy.value = i.id
  const r = await runAction(() => api.post<Incident>(`/status-alerts/incidents/${enc(i.id)}/actions/mute`, undefined, { ifMatch: i.revision }), '已静音，此事件后续更新不再推送')
  busy.value = ''
  if (r) loadList()
}
async function unmute(i: Incident): Promise<void> {
  busy.value = i.id
  const r = await runAction(() => api.del(`/status-alerts/incidents/${enc(i.id)}/mute`, { ifMatch: i.revision }), '已取消静音')
  busy.value = ''
  if (r) {
    const nextPage = view.value === 'muted' && items.value.length <= 1 && page.value > 1 ? page.value - 1 : page.value
    await loadList(nextPage)
  }
}

const emptyText = computed(() =>
  view.value === 'active'
    ? { title: '所有服务运行正常', detail: '已订阅的服务当前没有进行中的故障事件。' }
    : view.value === 'muted'
      ? { title: '没有静音的事件', detail: '在事件上点击「静音」后，它的后续更新不会再推送通知。' }
      : { title: '没有历史事件', detail: '' },
)

const targetCount = computed(() => draft.value?.targets.length || 0)
const monitorState = computed(() => {
  if (!draft.value) return { label: '加载中', detail: '正在读取监控配置', tone: 'muted' }
  if (!draft.value.enabled) return { label: '已暂停', detail: '不会读取状态页或发送通知', tone: 'muted' }
  if (!targetCount.value) return { label: '待选择服务', detail: '至少选择一个官方状态页', tone: 'warning' }
  return { label: '监控中', detail: `每 ${humanSeconds(draft.value.intervalSeconds)} 检查一次`, tone: 'good' }
})
const incidentSummary = computed(() => {
  if (listError.value) return '加载失败'
  if (total.value === null) return '正在读取…'
  if (view.value === 'active') return total.value ? `${total.value} 个进行中` : '当前无进行中事件'
  if (view.value === 'muted') return total.value ? `${total.value} 个已静音` : '当前无静音事件'
  return total.value ? `${total.value} 个历史事件` : '暂时没有历史事件'
})
const advancedSummary = computed(() => {
  if (!draft.value) return '加载中'
  return `${humanSeconds(draft.value.intervalSeconds)} 检查 · ${MIN_IMPACT_OPTIONS.find((x) => x.value === draft.value?.minImpact)?.label || '默认阈值'}`
})
</script>

<template>
  <Page title="状态告警" subtitle="订阅 Claude、OpenAI、Cloudflare 官方状态页，发生故障时发送通知。" width="normal">
    <p class="expert-notice" role="note">专家工具：内置默认规则已生效，非排障场景无需修改。修改后会立即影响新请求。</p>
    <div class="overview" aria-label="状态告警概览">
      <div class="overview-item">
        <span class="overview-label">监控状态</span>
        <strong class="overview-value" :class="`state-${monitorState.tone}`">{{ monitorState.label }}</strong>
        <span class="overview-detail">{{ monitorState.detail }}</span>
      </div>
      <div class="overview-item">
        <span class="overview-label">监控服务</span>
        <strong class="overview-value">{{ targetCount }}/{{ PROVIDERS.length }}</strong>
        <span class="overview-detail">已选择官方状态页</span>
      </div>
      <div class="overview-item">
        <span class="overview-label">事件概况</span>
         <strong class="overview-value">{{ total ?? '—' }}</strong>
        <span class="overview-detail">{{ incidentSummary }}</span>
      </div>
    </div>

    <SettingsSection
      title="订阅设置"
      description="先打开监控并选择服务，进阶阈值按需调整。"
      :dirty="dirty"
      :saving="saving"
      :loading="loading && !draft"
      :error="error ? errorTitle(error) : ''"
      @save="res.save()"
      @reset="res.reset()"
    >
      <template v-if="draft">
        <Field label="启用状态告警" hint="关闭后不再读取官方状态页，也不会推送故障通知。" inline>
          <Switch v-model="draft.enabled" label="启用状态告警" />
        </Field>
        <Field label="监控目标" hint="要订阅哪些服务的官方状态页，可多选。" inline>
          <div class="targets">
            <button
              v-for="p in PROVIDERS"
              :key="p.value"
              type="button"
              class="target"
              :class="{ on: hasTarget(p.value) }"
              :aria-pressed="hasTarget(p.value)"
              @click="setTarget(p.value, !hasTarget(p.value))"
            >
              {{ p.label }}
            </button>
          </div>
        </Field>
        <Disclosure title="告警阈值与高级配置" :summary="advancedSummary" :default-open="false">
          <Field label="检查间隔" :hint="`多久读取一次官方状态页（10–86400 秒），建议 30–300 秒。当前约 ${humanSeconds(draft.intervalSeconds)}。`" inline>
            <NumberInput :model-value="draft.intervalSeconds" :min="10" :max="86400" integer unit="秒" @update:model-value="$event !== null && (draft!.intervalSeconds = $event)" />
          </Field>
          <Field label="最小影响级别" hint="低于该级别的事件不主动推送，但仍会记录并显示在下方列表中。" inline>
            <Select v-model="draft.minImpact" :options="[...MIN_IMPACT_OPTIONS]" width="190px" />
          </Field>
        </Disclosure>
      </template>
    </SettingsSection>

    <Card title="事件">
      <template #icon><BellRing /></template>
      <template #actions>
        <Btn size="sm" variant="primary" :loading="refresher.running.value" @click="refresh"><RefreshCw /> 立即刷新</Btn>
      </template>
      <div class="bar">
        <div class="view-filter">
          <span class="filter-label">事件范围</span>
          <Segmented v-model="view" :options="VIEWS" />
        </div>
        <label class="provider-filter">
          <span class="filter-label">服务</span>
          <Select v-model="provider" :options="providerOptions" width="140px" />
        </label>
      </div>
      <OpProgress v-if="refresher.op.value && refresher.running.value" :op="refresher.op.value" title="正在读取官方状态页" :steps="{ STATUS_PROVIDER_REFRESHED: '读取服务状态' }" class="gap" />

      <p v-if="listError" class="err" role="alert"><TriangleAlert /> <span><strong>事件加载失败</strong>{{ listError }}</span> <Btn size="sm" @click="loadList()">重试</Btn></p>
      <div v-else-if="listLoading && !items.length" class="sk"><Skeleton v-for="i in 3" :key="i" h="56px" /></div>
      <div v-else-if="!items.length" class="empty-wrap" role="status">
        <Empty :title="emptyText.title" :detail="emptyText.detail" />
        <p class="empty-scope">当前筛选：{{ VIEWS.find((x) => x.value === view)?.label }} · {{ provider ? providerLabel(provider) : '全部服务' }}</p>
      </div>
      <template v-else>
        <ul class="list" :class="{ dim: listLoading }">
          <li v-for="i in items" :key="i.provider + i.id" class="inc">
            <span class="imp" :class="`t-${IMPACT[i.impact]?.tone || 'neutral'}`" />
            <div class="main">
              <p class="t">
                <Badge>{{ providerLabel(i.provider) }}</Badge>
                <span class="name">{{ i.name || '未命名事件' }}</span>
              </p>
              <p class="meta">
                <Badge :tone="IMPACT[i.impact]?.tone || 'neutral'">{{ IMPACT[i.impact]?.label || '影响未知' }}</Badge>
                <span :class="{ 'c-green': i.status === 'resolved' || i.status === 'completed' }">{{ statusLabel(i.status) }}</span>
                <span :title="dateTime(i.createdAt)">开始 {{ relative(i.createdAt) }}</span>
                <span v-if="i.updatedAt" :title="dateTime(i.updatedAt)">更新 {{ relative(i.updatedAt) }}</span>
                <span v-if="i.muted" class="muted-tag"><BellOff /> 已静音{{ i.mutedAt ? ` · ${relative(i.mutedAt)}` : '' }}</span>
              </p>
            </div>
            <div class="acts">
              <a v-if="i.shortlink" class="ext" :href="i.shortlink" target="_blank" rel="noopener noreferrer" title="打开官方状态页"><ExternalLink /></a>
              <Btn v-if="i.muted" size="sm" :loading="busy === i.id" @click="unmute(i)">取消静音</Btn>
              <Btn v-else size="sm" variant="ghost" :loading="busy === i.id" @click="mute(i)"><BellOff /> 静音</Btn>
            </div>
          </li>
        </ul>
         <Pager :page="page" :page-size="pageSize" :total="total ?? 0" :disabled="listLoading" @update:page="loadList" />
      </template>
    </Card>
  </Page>
</template>

<style scoped>
.overview {
  display: grid;
  grid-template-columns: repeat(3, minmax(0, 1fr));
  gap: 10px;
}
.overview-item {
  display: grid;
  min-width: 0;
  gap: 3px;
  padding: 13px 15px;
  border: 1px solid var(--rome-glass-border);
  border-radius: var(--radius-md, 16px);
  background: var(--rome-glass);
  box-shadow: inset 0 1px 0 var(--rome-glass-highlight), var(--shadow-sm);
  -webkit-backdrop-filter: blur(10px) saturate(1.3);
  backdrop-filter: blur(10px) saturate(1.3);
}
.overview-label {
  color: var(--text-3);
  font-size: 11px;
  font-weight: 650;
  letter-spacing: 0.04em;
}
.overview-value {
  color: var(--text);
  font-size: 18px;
  font-variant-numeric: tabular-nums;
  line-height: 1.2;
}
.overview-value.state-good {
  color: var(--green);
}
.overview-value.state-warning {
  color: var(--orange);
}
.overview-value.state-muted {
  color: var(--text-2);
}
.overview-detail {
  overflow: hidden;
  color: var(--text-3);
  font-size: 11.5px;
  text-overflow: ellipsis;
  white-space: nowrap;
}
.targets {
  display: flex;
  flex-wrap: wrap;
  gap: 6px;
  justify-content: flex-end;
  padding: 4px;
  border: 0.5px solid var(--hairline);
  border-radius: var(--radius-md);
  background: color-mix(in srgb, var(--surface-raised) 58%, transparent);
  box-shadow: inset 0 1px 0 color-mix(in srgb, var(--surface-solid) 25%, transparent);
}
.target {
  height: 30px;
  padding: 0 12px;
  border-radius: 999px;
  font-size: 12.5px;
  color: var(--text-2);
  background: color-mix(in srgb, var(--surface) 72%, var(--accent-soft));
  box-shadow: inset 0 0 0 0.5px var(--glass-border);
  transition: background 0.15s, color 0.15s;
}
.target.on {
  color: var(--rome-primary-contrast);
  background: var(--rome-primary-solid);
  box-shadow: none;
}
.target:focus-visible,
.ext:focus-visible {
  outline: 2px solid var(--accent);
  outline-offset: 2px;
}

.bar {
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  justify-content: space-between;
  gap: 8px;
  margin-bottom: 10px;
  padding: 6px;
  border: 0.5px solid var(--hairline);
  border-radius: var(--radius-md);
  background: color-mix(in srgb, var(--surface-raised) 60%, transparent);
  box-shadow: inset 0 1px 0 color-mix(in srgb, var(--surface-solid) 22%, transparent);
}
.view-filter,
.provider-filter {
  display: flex;
  align-items: center;
  gap: 8px;
}
.provider-filter {
  padding: 2px 2px 2px 10px;
  border-radius: var(--radius-sm);
  background: color-mix(in srgb, var(--surface) 56%, transparent);
}
.filter-label {
  color: var(--text-3);
  font-size: 11px;
  font-weight: 600;
  letter-spacing: 0.02em;
  white-space: nowrap;
}
.gap {
  margin-bottom: 10px;
}
.list {
  position: relative;
  list-style: none;
  margin: 2px 0 0;
  padding: 4px 0 4px 18px;
  transition: opacity 0.2s;
}
.list::before {
  position: absolute;
  top: 16px;
  bottom: 16px;
  left: 5px;
  width: 1px;
  content: '';
  background: color-mix(in srgb, var(--accent) 20%, var(--hairline));
}
.list.dim {
  opacity: 0.6;
}
.inc {
  position: relative;
  display: flex;
  align-items: center;
  gap: 14px;
  min-height: 72px;
  margin: 8px 0;
  padding: 13px 14px 13px 16px;
  border: 0.5px solid var(--glass-border);
  border-radius: var(--radius-md);
  background: color-mix(in srgb, var(--rome-glass) 78%, transparent);
  box-shadow: var(--glass-specular), 0 4px 14px color-mix(in srgb, var(--text) 5%, transparent);
  backdrop-filter: blur(18px) saturate(150%);
  -webkit-backdrop-filter: blur(18px) saturate(150%);
  transition: transform 0.18s var(--ease-out), box-shadow 0.18s var(--ease-out), border-color 0.18s;
}
.inc::after {
  position: absolute;
  inset: 0;
  pointer-events: none;
  border-radius: inherit;
  content: '';
  box-shadow: inset 0 1px 0 color-mix(in srgb, var(--surface-solid) 22%, transparent);
}
.inc:hover {
  transform: translateY(-1px);
  border-color: color-mix(in srgb, var(--accent) 28%, var(--glass-border));
  box-shadow: var(--glass-specular), var(--shadow-md);
}
.imp {
  position: relative;
  z-index: 1;
  width: 10px;
  height: 10px;
  border-radius: 2px;
  flex-shrink: 0;
  border-radius: 50%;
  background: var(--text-3);
  box-shadow: 0 0 0 4px color-mix(in srgb, var(--text-3) 13%, transparent);
}
.imp.t-orange {
  background: var(--orange);
  box-shadow: 0 0 0 4px color-mix(in srgb, var(--orange) 15%, transparent);
}
.imp.t-red {
  background: var(--red);
  box-shadow: 0 0 0 4px color-mix(in srgb, var(--red) 15%, transparent);
}
.imp.t-purple {
  background: var(--purple);
  box-shadow: 0 0 0 4px color-mix(in srgb, var(--purple) 15%, transparent);
}
.imp.t-blue {
  background: var(--blue);
  box-shadow: 0 0 0 4px color-mix(in srgb, var(--blue) 15%, transparent);
}
.main {
  flex: 1;
  min-width: 0;
}
.t {
  display: flex;
  align-items: center;
  gap: 8px;
  min-width: 0;
}
.name {
  font-size: 13px;
  font-weight: 500;
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
}
.meta {
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  gap: 4px 12px;
  margin-top: 5px;
  font-size: 12px;
  color: var(--text-2);
}
.meta :deep(.badge) {
  border-radius: var(--radius-pill);
  box-shadow: inset 0 0 0 0.5px color-mix(in srgb, var(--accent) 12%, transparent);
}
.muted-tag {
  display: inline-flex;
  align-items: center;
  gap: 3px;
  color: var(--text-3);
}
.muted-tag svg {
  width: 12px;
  height: 12px;
}
.acts {
  display: flex;
  align-items: center;
  gap: 6px;
  flex-shrink: 0;
}
.ext {
  display: grid;
  place-items: center;
  width: 32px;
  height: 32px;
  border-radius: var(--radius-sm);
  color: var(--text-2);
}
.ext:hover {
  color: var(--accent);
  background: var(--fill-2);
}
.ext svg {
  width: 15px;
  height: 15px;
}
.err {
  display: flex;
  align-items: center;
  gap: 8px;
  font-size: 12.5px;
  color: var(--text-2);
}
.err span {
  display: inline-flex;
  flex-wrap: wrap;
  gap: 4px;
}
.err strong {
  color: var(--text);
}
.empty-wrap {
  padding: 4px 0 8px;
  text-align: center;
}
.empty-scope {
  margin: -8px 0 0;
  color: var(--text-3);
  font-size: 11px;
}
.err svg {
  width: 15px;
  height: 15px;
  color: var(--orange);
}
.sk {
  display: flex;
  flex-direction: column;
  gap: 8px;
}
@container (max-width: 640px) {
  .overview {
    grid-template-columns: 1fr;
  }
  .overview-item {
    grid-template-columns: minmax(90px, 0.7fr) minmax(0, 1fr);
    align-items: baseline;
    column-gap: 10px;
  }
  .overview-label {
    grid-row: span 2;
  }
  .bar {
    align-items: stretch;
  }
  .view-filter,
  .provider-filter {
    justify-content: space-between;
  }
  .view-filter {
    flex-wrap: wrap;
  }
  .provider-filter {
    padding-left: 8px;
  }
  .list {
    padding-left: 0;
  }
  .list::before {
    display: none;
  }
  .inc {
    flex-wrap: wrap;
    gap: 10px;
    padding: 12px;
  }
  .name {
    white-space: normal;
  }
  .acts {
    width: 100%;
    justify-content: flex-end;
  }
}
@media (prefers-reduced-transparency: reduce) {
  .overview-item {
    background: var(--surface-raised);
    backdrop-filter: none;
  }
  .targets,
  .bar,
  .provider-filter,
  .inc {
    background: var(--surface-raised);
    backdrop-filter: none;
    -webkit-backdrop-filter: none;
  }
  .inc::after {
    display: none;
  }
}
.expert-notice {
  box-sizing: border-box;
  width: 100%;
  margin: 0 0 16px;
  padding: 10px 14px;
  border: 1px solid var(--border);
  border-radius: 14px;
  background: color-mix(in srgb, var(--surface-solid) 62%, transparent);
  color: var(--text-2);
  font-size: 13px;
  line-height: 1.5;
  overflow-wrap: anywhere;
}
</style>
