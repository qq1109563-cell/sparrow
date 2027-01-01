<script setup lang="ts">
import { computed, defineAsyncComponent, onMounted, ref, watch } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { Boxes, Eye, EyeOff, Power, PowerOff, RefreshCw, TriangleAlert, X } from '@lucide/vue'
import { api, ApiError, type Schemas } from '@/api/client'
import { openModel } from '@/links'
import { refreshCatalog } from '@/stores/catalog'
import { confirmAction } from '@/stores/dialogs'
import { inspector, openInspector, toast } from '@/stores/ui'
import { errorDetail, errorTitle } from '@/utils/errors'
import Page from '@/components/ui/Page.vue'
import Btn from '@/components/ui/Btn.vue'
import Segmented from '@/components/ui/Segmented.vue'
import SearchField from '@/components/ui/SearchField.vue'
import Select from '@/components/ui/Select.vue'
import Skeleton from '@/components/ui/Skeleton.vue'
import Modal from '@/components/ui/Modal.vue'
import Empty from '@/components/ui/Empty.vue'
import ModelRow from './ModelRow.vue'
import { runMetadataSync } from './metadataSync'
import { displayStatus, loadModels, modelStore, providerLabel, sourceName, sourceReady, statusRank, statusSortLabel, type ModelData } from './shared'

const ModelDetail = defineAsyncComponent(() => import('./ModelDetail.vue'))
const RegistryPanel = defineAsyncComponent(() => import('./RegistryPanel.vue'))

type Tab = 'list' | 'registry'
type KindFilter = '' | 'chat' | 'image' | 'video'
/** '' = all, 'hidden' = not listed to clients, otherwise a status label exactly as the rows show it. */
type StatusFilter = string

const route = useRoute()
const router = useRouter()
const tab = ref<Tab>('list')
const q = ref('')
const kind = ref<KindFilter>('')
const statusFilter = ref<StatusFilter>('')
const sourceFilter = ref('')
const selected = ref<string[]>([])
const busy = ref('')
const addSourceOpen = ref(false)

const TABS: { value: Tab; label: string }[] = [
  { value: 'list', label: '模型' },
  { value: 'registry', label: '统一命名' },
]

function applyQuery(): void {
  const t = route.query.tab
  if (typeof t === 'string' && TABS.some((x) => x.value === t)) tab.value = t as Tab
  const m = route.query.model
  if (typeof m === 'string' && m) openModel(m)
}
onMounted(() => {
  applyQuery()
  loadModels(true)
  refreshCatalog()
})
watch(() => route.query, applyQuery)
watch(tab, (t) => {
  if ((route.query.tab || 'list') !== t) router.replace({ query: { ...route.query, tab: t === 'list' ? undefined : t, model: undefined } })
})

// ---- filters ----
const sourceOptions = computed(() => {
  const map = new Map<string, string>()
  for (const m of modelStore.models) for (const s of m.sources || []) map.set(`${s.type}|${s.id}`, sourceName(s))
  const opts = [...map.entries()].sort((a, b) => a[1].localeCompare(b[1])).map(([value, label]) => ({ value, label }))
  return [{ value: '', label: '全部来源' }, ...opts]
})
const sourceRef = computed(() => {
  if (!sourceFilter.value) return null
  const [type, ...rest] = sourceFilter.value.split('|')
  return { type: type as 'oauth' | 'api', id: rest.join('|') }
})
const sourceLabel = computed(() => sourceOptions.value.find((o) => o.value === sourceFilter.value)?.label || '')

function inSource(m: ModelData) {
  const r = sourceRef.value
  return r ? (m.sources || []).find((s) => s.type === r.type && s.id === r.id) : undefined
}

function showDetail(id: string): void {
  const source = sourceRef.value
  if (!source) return openModel(id)
  openInspector(
    'model:' + id, id, ModelDetail,
    { id, usageSource: { ...source, label: sourceLabel.value } }, '模型',
  )
}

function byStatusThenName(a: ModelData, b: ModelData): number {
  const sa = inSource(a)
  const sb = inSource(b)
  return (
    statusRank(a, sa) - statusRank(b, sb) ||
    statusSortLabel(a, sa).localeCompare(statusSortLabel(b, sb), 'zh-CN') ||
    a.modelId.localeCompare(b.modelId, 'en', { numeric: true })
  )
}

/** Every filter except the status one, so the status options can count what they would show. */
function matchesOthers(m: ModelData, s: string): boolean {
  if (kind.value && m.identity.type !== kind.value) return false
  if (sourceRef.value && !inSource(m)) return false
  if (!s) return true
  return (
    m.modelId.toLowerCase().includes(s) ||
    (m.aliases || []).some((a) => a.toLowerCase().includes(s)) ||
    (m.sources || []).some((x) => x.outboundModel.toLowerCase().includes(s) || sourceName(x).toLowerCase().includes(s) || providerLabel(x.provider).toLowerCase().includes(s))
  )
}
const base = computed(() => {
  const s = q.value.trim().toLowerCase()
  return modelStore.models.filter((m) => matchesOthers(m, s))
})

const filtered = computed(() =>
  base.value
    .filter((m) => {
      if (!statusFilter.value) return true
      if (statusFilter.value === 'hidden') return m.visible === false
      return displayStatus(m, inSource(m)).label === statusFilter.value
    })
    .sort(byStatusThenName),
)

const counts = computed(() => {
  const c = { all: modelStore.models.length, chat: 0, image: 0, video: 0 }
  for (const m of modelStore.models) c[m.identity.type as 'chat' | 'image' | 'video']++
  return c
})
const kindOptions = computed(() => [
  { value: '' as KindFilter, label: `全部 ${counts.value.all}` },
  { value: 'chat' as KindFilter, label: `对话 ${counts.value.chat}` },
  { value: 'image' as KindFilter, label: `图片 ${counts.value.image}` },
  { value: 'video' as KindFilter, label: `视频 ${counts.value.video}` },
])
/** The statuses the rows actually show, in list order, with how many models each would list. */
const statusOptions = computed(() => {
  const seen = new Map<string, { rank: number; n: number }>()
  for (const m of base.value) {
    const src = inSource(m)
    const label = displayStatus(m, src).label
    const hit = seen.get(label) || { rank: statusRank(m, src), n: 0 }
    hit.n++
    seen.set(label, hit)
  }
  if (statusFilter.value && statusFilter.value !== 'hidden' && !seen.has(statusFilter.value)) seen.set(statusFilter.value, { rank: 9, n: 0 })
  const hidden = base.value.filter((m) => m.visible === false).length
  return [
    { value: '', label: `全部状态 ${base.value.length}` },
    ...[...seen.entries()]
      .sort((a, b) => a[1].rank - b[1].rank || a[0].localeCompare(b[0], 'zh-CN'))
      .map(([label, v]) => ({ value: label, label: `${label} ${v.n}` })),
    ...(hidden || statusFilter.value === 'hidden' ? [{ value: 'hidden', label: `对下游隐藏 ${hidden}` }] : []),
  ]
})
const hasFilter = computed(() => Boolean(q.value || kind.value || statusFilter.value || sourceFilter.value))
function clearFilters(): void {
  q.value = ''
  kind.value = ''
  statusFilter.value = ''
  sourceFilter.value = ''
}

// ---- selection ----
const selectable = (m: ModelData) => m.editable && m.identity.type !== 'video'
const selectedSet = computed(() => new Set(selected.value))
const visibleSelectable = computed(() => filtered.value.filter(selectable))
const selectedVisibleCount = computed(() => filtered.value.filter((m) => selectedSet.value.has(m.modelId)).length)
const selectedInvisibleCount = computed(() => selected.value.length - selectedVisibleCount.value)
const allChecked = computed(() => visibleSelectable.value.length > 0 && visibleSelectable.value.every((m) => selectedSet.value.has(m.modelId)))
const someChecked = computed(() => !allChecked.value && visibleSelectable.value.some((m) => selectedSet.value.has(m.modelId)))

function toggle(id: string): void {
  const next = new Set(selected.value)
  next.has(id) ? next.delete(id) : next.add(id)
  selected.value = [...next]
}
function toggleAll(): void {
  const next = new Set(selected.value)
  if (allChecked.value) visibleSelectable.value.forEach((m) => next.delete(m.modelId))
  else visibleSelectable.value.forEach((m) => next.add(m.modelId))
  selected.value = [...next]
}
watch(
  () => modelStore.models,
  (list) => {
    const ids = new Set(list.map((m) => m.modelId))
    selected.value = selected.value.filter((id) => ids.has(id))
  },
)

async function bulk(target: { enabled?: boolean; visible?: boolean }): Promise<void> {
  const ids = [...selected.value]
  if (!ids.length) return
  const scoped = target.enabled !== undefined && sourceRef.value
  const verb = target.enabled === true ? '启用' : target.enabled === false ? '停用' : target.visible ? '对下游展示' : '对下游隐藏'
  if (target.enabled === false || target.visible === false) {
    const ok = await confirmAction({
      title: `${verb} ${ids.length} 个模型？`,
      detail:
        target.enabled === false
          ? scoped
            ? `只停用这些模型在「${sourceLabel.value}」上的调度，其他来源不受影响。`
            : '停用后所有来源都不再调度这些模型，客户端调用会失败。'
          : '隐藏后它们不再出现在 /v1/models 列表里，但仍可按名称调用。',
      confirmText: verb,
      danger: target.enabled === false,
    })
    if (!ok) return
  }
  busy.value = verb
  let saved = false
  try {
    const scope = scoped ? { type: sourceRef.value!.type, id: sourceRef.value!.id } : { type: 'global' }
    const res = await api.patch<Schemas['ModelStateData']>(
      '/models/actions/state',
      { scope, selection: { mode: 'ids', modelIds: ids }, target },
      { ifMatch: modelStore.revision },
    )
    const updated = res.data.items.filter((x) => x.status === 'updated').length
    toast(`已${verb} ${updated} 个模型`, 'success', updated < ids.length ? `${ids.length - updated} 个原本就是这个状态` : undefined)
    selected.value = []
    saved = true
  } catch (err) {
    if (err instanceof ApiError && err.code === 'REVISION_CONFLICT') toast('模型列表已在别处被修改', 'warning', '已重新载入，请确认选择后再操作。', 7000)
    else toast(errorTitle(err), 'error', errorDetail(err), 7000)
  } finally {
    busy.value = ''
    await loadModels(true)
    if (saved && modelStore.error) toast('操作已保存，但刷新列表失败，请手动刷新', 'warning', '服务器已保存本次操作。', 7000)
  }
}

async function syncSelected(): Promise<void> {
  busy.value = 'sync'
  const ok = await runMetadataSync({ mode: 'selected', targets: selected.value.map((modelId) => ({ modelId })), refreshCatalog: true }, modelStore.metadataRevision)
  busy.value = ''
  if (ok) await refreshModelsAfterWrite()
}
async function syncAll(): Promise<void> {
  busy.value = 'syncAll'
  const ok = await runMetadataSync({ mode: 'full', refreshCatalog: true }, modelStore.metadataRevision)
  busy.value = ''
  if (ok) await refreshModelsAfterWrite()
}

async function refreshModelsAfterWrite(): Promise<void> {
  await loadModels(true)
  if (modelStore.error) toast('操作已保存，但刷新列表失败，请手动刷新', 'warning', '服务器已保存本次操作。', 7000)
}

const unavailableCompression = computed(() => {
  const id = modelStore.compression?.modelId
  if (!id || !modelStore.loaded || modelStore.error) return ''
  const model = modelStore.models.find((m) => m.modelId === id) ?? modelStore.models.find((m) => m.aliases?.includes(id))
  return model?.sources?.some(sourceReady) ? '' : id
})

const showEmpty = computed(() => modelStore.loaded && !modelStore.loading && !filtered.value.length && !(modelStore.error && !modelStore.models.length))
const selectedId = computed(() => (inspector.open && inspector.key.startsWith('model:') ? inspector.key.slice(6) : ''))
</script>

<template>
  <Page class="models-page" title="模型中心" :subtitle="tab === 'list' && modelStore.models.length ? '勾选模型可批量启停，点详情查看用量和来源。' : undefined" width="wide">
    <template #actions>
      <Segmented v-model="tab" :options="TABS" />
    </template>

    <template v-if="tab === 'list' && (modelStore.models.length || hasFilter || modelStore.error)" #toolbar>
      <div class="filter-group">
        <SearchField v-model="q" placeholder="搜索模型、别名、上游名或来源" width="320px" />
        <Select v-model="statusFilter" :options="statusOptions" width="150px" />
        <Select v-model="sourceFilter" :options="sourceOptions" width="180px" />
        <Segmented v-model="kind" size="sm" :options="kindOptions" />
        <Btn v-if="hasFilter && filtered.length" variant="ghost" size="sm" @click="clearFilters"><X /> 清除</Btn>
      </div>
      <div class="toolbar-actions">
        <Btn icon size="sm" variant="ghost" :loading="busy === 'syncAll'" title="同步全部元数据" aria-label="同步全部元数据" @click="syncAll"><RefreshCw /></Btn>
        <Btn icon size="sm" title="刷新模型列表" aria-label="刷新模型列表" :loading="modelStore.loading" @click="loadModels(true)"><RefreshCw /></Btn>
      </div>
    </template>

    <template v-if="tab === 'list'">
      <div v-if="filtered.length && unavailableCompression" class="compression-notice" role="status">
        <TriangleAlert :size="15" />
        <span>压缩模型 <strong>{{ unavailableCompression }}</strong> 暂无可用来源，将尝试用原模型压缩。可在其他可用模型的详情中改选。</span>
      </div>
      <Transition name="bar">
        <div v-if="selected.length" class="bulk">
          <span class="bulk-n">已选 {{ selected.length }} 项（当前筛选可见 {{ selectedVisibleCount }} 项）</span>
          <span v-if="selectedInvisibleCount" class="bulk-warning">有 {{ selectedInvisibleCount }} 项已选但当前筛选不可见，批量操作仍会包含它们。</span>
          <span v-if="sourceRef" class="bulk-scope faint">启停仅对「{{ sourceLabel }}」生效</span>
          <span class="spacer" />
          <Btn size="sm" :loading="busy === '启用'" @click="bulk({ enabled: true })"><Power /> 启用</Btn>
          <Btn size="sm" variant="danger" :loading="busy === '停用'" @click="bulk({ enabled: false })"><PowerOff /> 停用</Btn>
          <Btn size="sm" :loading="busy === '对下游展示'" @click="bulk({ visible: true })"><Eye /> 显示</Btn>
          <Btn size="sm" :loading="busy === '对下游隐藏'" @click="bulk({ visible: false })"><EyeOff /> 隐藏</Btn>
          <Btn size="sm" :loading="busy === 'sync'" @click="syncSelected"><RefreshCw /> 同步元数据</Btn>
          <Btn size="sm" variant="ghost" @click="selected = []">取消选择</Btn>
        </div>
      </Transition>

      <div class="table">
        <div class="rows">
          <div v-if="filtered.length" class="head">
            <span class="c-check">
              <input type="checkbox" :checked="allChecked" :indeterminate="someChecked" aria-label="全选" @change="toggleAll" />
            </span>
            <span class="c-model">模型</span>
            <span class="c-state">可用状态</span>
            <span class="c-src">可用来源</span>
          </div>
          <template v-if="modelStore.loading && !modelStore.models.length">
            <div v-for="i in 10" :key="i" class="sk-row"><Skeleton h="52px" /></div>
          </template>
          <p v-else-if="modelStore.error && !modelStore.models.length" class="err">{{ errorTitle(modelStore.error) }}</p>
          <ModelRow
            v-for="m in filtered"
            :key="m.resourceKey"
            :model="m"
            :source="inSource(m)"
            :search-query="q"
            :compression="modelStore.compression?.modelId === m.modelId"
            :checked="selectedSet.has(m.modelId)"
            :selectable="selectable(m)"
            :selected="selectedId === m.modelId"
            @toggle="toggle(m.modelId)"
            @open="showDetail(m.modelId)"
          />
          <template v-if="showEmpty">
            <div v-if="hasFilter" class="no-results">
              <Btn @click="clearFilters">清除筛选</Btn>
            </div>
            <Empty v-else title="先去添加账号或渠道，模型会自动同步到这里。">
              <template #icon><Boxes /></template>
              <Btn variant="primary" @click="addSourceOpen = true">去添加账号或渠道</Btn>
            </Empty>
          </template>
        </div>
      </div>
      <p v-if="filtered.length" class="foot">
        共 {{ filtered.length }} 个模型<template v-if="filtered.length !== modelStore.models.length">（全部 {{ modelStore.models.length }} 个）</template>
      </p>
      <Modal :open="addSourceOpen" title="选择添加方式" width="sm" @close="addSourceOpen = false">
        <div class="source-options">
          <Btn size="lg" @click="router.push('/oauth')">添加 OAuth 账号</Btn>
          <Btn size="lg" @click="router.push('/channels')">添加 API 渠道</Btn>
        </div>
      </Modal>
    </template>

    <RegistryPanel v-else-if="tab === 'registry'" />

  </Page>
</template>

<style scoped>
.models-page :deep(h2) {
  color: color-mix(in srgb, var(--rome-title) 55%, var(--text));
}
.spacer {
  flex: 1;
}
.models-page :deep(.toolbar) {
  align-items: center;
  justify-content: space-between;
  gap: 14px;
  padding: 7px 12px;
  border: 0.5px solid var(--hairline);
  border-radius: 18px;
  background: color-mix(in srgb, var(--glass-bg) 82%, transparent);
  box-shadow: var(--glass-specular), 0 3px 14px var(--accent-glow, color-mix(in srgb, var(--accent) 10%, transparent));
  backdrop-filter: var(--glass-blur);
  -webkit-backdrop-filter: var(--glass-blur);
}
.filter-group,
.toolbar-actions {
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  gap: 7px;
}
.filter-group {
  flex: 1 1 680px;
  min-width: 0;
}
.filter-group :deep(.sf) {
  flex: 1 1 300px;
  min-width: min(280px, 100%);
}
.toolbar-actions {
  flex: 0 0 auto;
  margin-left: auto;
}
.models-page :deep(.sf) {
  height: 34px;
  border-radius: 999px;
  background: color-mix(in srgb, var(--surface-solid) 76%, var(--fill-3));
  box-shadow: inset 0 0 0 0.5px var(--hairline);
}
.models-page :deep(.sf:focus-within) {
  box-shadow: inset 0 0 0 1px var(--accent), 0 0 0 3px var(--accent-soft);
}
.models-page :deep(.seg) {
  border-radius: 999px;
  padding: 3px;
  background: color-mix(in srgb, var(--fill-2) 72%, transparent);
}
.models-page :deep(.seg .thumb) {
  border-radius: 999px;
  box-shadow: 0 1px 3px var(--accent-glow, color-mix(in srgb, var(--accent) 18%, transparent)), inset 0 0 0 0.5px var(--hairline);
}
.models-page :deep(.seg button) {
  min-height: 27px;
  padding-inline: 12px;
  border-radius: 999px;
  transition: color 0.18s var(--ease-out);
}
.models-page :deep(.trig) {
  height: 34px;
  border-radius: 999px;
  background: color-mix(in srgb, var(--surface-solid) 76%, var(--fill-3));
  box-shadow: inset 0 0 0 0.5px var(--hairline);
}
.models-page :deep(.trig:hover) {
  background: var(--surface-hover);
}
.models-page :deep(.toolbar-actions .btn) {
  width: 34px;
  height: 34px;
  border-radius: 999px;
}
.models-page :deep(.toolbar-actions .btn:first-child) {
  color: var(--text-2);
}
@media (prefers-reduced-motion: reduce) {
  .models-page :deep(.seg button),
  .models-page :deep(.toolbar-actions .btn) {
    transition: none;
  }
}
.compression-notice {
  display: flex;
  align-items: flex-start;
  gap: 7px;
  padding: 10px 12px;
  border-radius: 10px;
  background: color-mix(in srgb, var(--orange) 12%, transparent);
  color: var(--text-2);
  font-size: 12.5px;
  overflow-wrap: anywhere;
}
.compression-notice svg {
  flex: none;
  margin-top: 2px;
  color: var(--orange);
}
.bulk {
  position: sticky;
  top: 30px;
  z-index: 4;
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  gap: 6px;
  padding: 8px 10px 8px 14px;
  border-radius: var(--radius-lg);
  background: color-mix(in srgb, var(--accent) 12%, var(--surface-solid));
  box-shadow: var(--shadow-md), inset 0 0 0 0.5px color-mix(in srgb, var(--accent) 40%, transparent);
}
.bulk-n {
  font-weight: 600;
  font-size: 13px;
}
.bulk-scope {
  font-size: 12px;
  overflow-wrap: anywhere;
}
.bulk-warning {
  flex: 1 1 100%;
  font-size: 12px;
  color: var(--orange);
  overflow-wrap: anywhere;
}
.bar-enter-active,
.bar-leave-active {
  transition: opacity 0.18s, transform 0.18s var(--ease-out);
}
.bar-enter-from,
.bar-leave-to {
  opacity: 0;
  transform: translateY(-4px);
}
@media (prefers-reduced-motion: reduce) {
  .bar-enter-active,
  .bar-leave-active {
    transition: none;
  }
}
.table {
  container-type: inline-size;
  border-radius: 20px;
  background: color-mix(in srgb, var(--glass-bg) 84%, transparent);
  box-shadow: var(--glass-specular), inset 0 0 0 0.5px var(--hairline), 0 10px 32px var(--accent-glow, color-mix(in srgb, var(--accent) 12%, transparent));
  backdrop-filter: var(--glass-blur);
  -webkit-backdrop-filter: var(--glass-blur);
  overflow: hidden;
}
.rows {
  --cols: 22px minmax(0, 1fr) 144px 110px 56px;
  --areas: 'check model state src detail';
  padding-bottom: 7px;
}
.head {
  display: grid;
  grid-template-columns: var(--cols);
  grid-template-areas: var(--areas);
  column-gap: 12px;
  height: 40px;
  align-items: center;
  padding: 0 20px;
  font-size: 11px;
  font-weight: 600;
  border-bottom: 0.5px solid var(--hairline);
  letter-spacing: 0.01em;
  background: color-mix(in srgb, var(--accent) 18%, var(--glass-bg));
  color: color-mix(in srgb, var(--text) 82%, var(--accent));
  box-shadow: inset 0 1px 0 color-mix(in srgb, white 30%, transparent);
}
.head .c-check { grid-area: check; display: flex; }
.head .c-model { grid-area: model; }
.head .c-src { grid-area: src; }
.head .c-state { grid-area: state; }
.c-check input {
  width: 15px;
  height: 15px;
  accent-color: var(--accent);
}
.rows :deep(.row:last-child) {
  border-bottom: 0.5px solid var(--hairline);
}
.sk-row {
  padding: 13px 14px;
  border-bottom: 0.5px solid var(--hairline);
}
.err {
  padding: 20px;
  color: var(--text-2);
}
.foot {
  font-size: 12px;
  color: var(--text-2);
}
.source-options {
  display: grid;
  gap: 10px;
}
.no-results {
  padding: 32px 12px;
  text-align: center;
}
@container (max-width: 600px) {
  .rows {
    --cols: 20px auto minmax(0, 1fr) 46px;
    --areas: 'check model model detail' 'check state src detail';
  }
  .head {
    display: none;
  }
}
@media (max-width: 767px) {
  .models-page :deep(.toolbar) {
    align-items: stretch;
    padding-block: 8px;
    gap: 6px;
  }
  .filter-group {
    display: grid;
    grid-template-columns: repeat(2, minmax(0, 1fr));
    width: 100%;
  }
  .filter-group :deep(.seg),
  .filter-group :deep(.sf) {
    grid-column: 1 / -1;
  }
  .filter-group :deep(.trig) {
    width: 100% !important;
  }
  .filter-group :deep(.seg button) {
    padding-inline: 4px;
  }
  .filter-group :deep(.sf) {
    width: 100% !important;
    min-width: 0;
  }
  .bulk {
    top: 0;
  }
  /* The filter bar wraps to several lines on phones; keep it in the flow instead of sticky. */
  :deep(.toolbar) {
    position: static;
  }
}
</style>
