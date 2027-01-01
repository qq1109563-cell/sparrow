<script setup lang="ts">
import { computed, nextTick, onBeforeUnmount, onMounted, ref, watch } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { onBeforeRouteLeave } from 'vue-router'
import { Brain, Check, Eraser, ListChecks, ListOrdered, RefreshCw, RotateCcw, Scale, Shuffle, TriangleAlert } from '@lucide/vue'
import { api, ApiError, enc, type Schemas } from '@/api/client'
import { openModel } from '@/links'
import { catalog, refreshCatalog } from '@/stores/catalog'
import { confirmAction } from '@/stores/dialogs'
import { toast } from '@/stores/ui'
import { errorDetail, errorTitle } from '@/utils/errors'
import Page from '@/components/ui/Page.vue'
import Card from '@/components/ui/Card.vue'
import Btn from '@/components/ui/Btn.vue'
import Badge from '@/components/ui/Badge.vue'
import SearchField from '@/components/ui/SearchField.vue'
import Segmented from '@/components/ui/Segmented.vue'
import Skeleton from '@/components/ui/Skeleton.vue'
import Empty from '@/components/ui/Empty.vue'
import Disclosure from '@/components/ui/Disclosure.vue'
import { displayStatus, loadModels, modelStore, sourceReady, statusRank, statusSortLabel } from '@/pages/models/shared'
import OrderEditor from './OrderEditor.vue'
import BulkOrderModal from './BulkOrderModal.vue'

type LoadBalancing = Schemas['LoadBalancingData']
type Mode = LoadBalancing['mode']
type OrderData = Schemas['OrderData']
type Affinity = Schemas['AffinityClearData']

const route = useRoute()
const router = useRouter()

const MODES: { value: Mode; title: string; icon: typeof Brain; what: string; help?: string }[] = [
  {
    value: 'smart',
    title: '智能调度',
    icon: Brain,
    what: '推荐：自动挑最快、最稳的渠道',
  },
  {
    value: 'order',
    title: '顺序调度',
    icon: ListOrdered,
    what: '按固定先后尝试，适合主备切换',
    help: '按渠道配置顺序依次尝试，每次都从首选渠道开始，不做轮询。',
  },
  {
    value: 'priority',
    title: '优先级调度',
    icon: ListChecks,
    what: '严格按你排的顺序，适合控制成本或指定账号',
  },
]

// ---- mode ----
const mode = ref<Mode | null>(null)
const lbRev = ref('')
const modeBusy = ref<Mode | ''>('')
const loadError = ref('')

function bump(rev: string | undefined): void {
  if (rev) lbRev.value = rev
}

async function loadMode(): Promise<void> {
  try {
    const res = await api.get<LoadBalancing>('/load-balancing')
    mode.value = res.data.mode
    bump(res.data.revision)
    loadError.value = ''
  } catch (err) {
    loadError.value = errorTitle(err)
  }
}

async function setMode(m: Mode): Promise<void> {
  if (m === mode.value || modeBusy.value) return
  if (!(await confirmGlobalDraft())) return
  modeBusy.value = m
  try {
    const res = await api.patch<LoadBalancing>('/load-balancing', { mode: m }, { ifMatch: lbRev.value })
    mode.value = res.data.mode
    bump(res.data.revision)
    toast(`已切换到${MODES.find((x) => x.value === m)?.title}`, 'success')
  } catch (err) {
    if (err instanceof ApiError && err.code === 'REVISION_CONFLICT') {
      toast('负载均衡配置已在别处被修改', 'warning', '已载入最新设置，请重新选择。', 7000)
      loadMode()
    } else toast(errorTitle(err), 'error', errorDetail(err), 7000)
  } finally {
    modeBusy.value = ''
  }
}

// ---- global order ----
const globalOrder = ref<OrderData | null>(null)
const globalSaving = ref(false)

async function loadGlobal(): Promise<void> {
  try {
    const res = await api.get<OrderData>('/load-balancing/channel-order')
    globalOrder.value = res.data
    bump(res.data.revision)
  } catch (err) {
    loadError.value = errorTitle(err)
  }
}

async function saveGlobal(order: string[]): Promise<void> {
  if (orderLocked.value) return
  globalSaving.value = true
  try {
    const res = await api.put<OrderData>('/load-balancing/channel-order', { order }, { ifMatch: lbRev.value })
    globalOrder.value = res.data
    bump(res.data.revision)
    toast('已保存统一渠道顺序', 'success')
    if (selectedModel.value) loadModelOrder(selectedModel.value, true)
  } catch (err) {
    if (err instanceof ApiError && err.code === 'REVISION_CONFLICT') {
      toast('渠道顺序已在别处被修改', 'warning', '已载入最新顺序，请重新调整。', 7000)
      loadGlobal()
    } else toast(errorTitle(err), 'error', errorDetail(err), 7000)
  } finally {
    globalSaving.value = false
  }
}

// ---- per-model ----
const modelQ = ref('')
const modelFilter = ref<'all' | 'custom'>('all')
const selectedModel = ref('')
const modelOrder = ref<OrderData | null>(null)
const modelOrderError = ref('')
const modelSaving = ref(false)
const modelDeleting = ref(false)
const sourceOf = ref<Record<string, string>>({})
const bulkOpen = ref(false)
const modelCard = ref<HTMLElement | null>(null)
const mscroll = ref<HTMLElement | null>(null)
const channelOrderOpen = ref(false)
const modelOrderOpen = ref(false)
const globalEditor = ref<InstanceType<typeof OrderEditor> | null>(null)

/** Every chat model in the Model Center's order (status, then name); off ones stay listed but muted. */
const chatModels = computed(() =>
  modelStore.models
    .filter((m) => m.identity.type === 'chat')
    .map((m) => ({ id: m.modelId, aliases: m.aliases || [], status: displayStatus(m), rank: statusRank(m), sortLabel: statusSortLabel(m), sources: (m.sources || []).length, ready: m.sources?.some(sourceReady) }))
    .sort((a, b) => a.rank - b.rank || a.sortLabel.localeCompare(b.sortLabel, 'zh-CN') || a.id.localeCompare(b.id, 'en', { numeric: true })),
)
const routingModels = computed(() => chatModels.value.filter((m) => m.sources).map((m) => m.id))
const visibleModels = computed(() => {
  const s = modelQ.value.trim().toLowerCase()
  return chatModels.value.filter((m) => (!s || m.id.toLowerCase().includes(s) || m.aliases.some((alias) => alias.toLowerCase().includes(s))) && (modelFilter.value === 'all' || sourceOf.value[m.id] === 'modelOverride'))
})
const customCount = computed(() => Object.values(sourceOf.value).filter((s) => s === 'modelOverride').length)
function modelAliasHit(model: (typeof chatModels.value)[number]): string {
  const query = modelQ.value.trim().toLowerCase()
  return query ? model.aliases.find((alias) => alias.toLowerCase().includes(query)) || '' : ''
}

/** Order source of every model in one call (listModelChannelOrders), to mark custom orders. */
async function loadOrderSources(): Promise<void> {
  try {
    const res = await api.get<Schemas['BulkOrderData']>('/load-balancing/model-orders')
    const out: Record<string, string> = {}
    for (const o of res.data.orders) if (o.modelId) out[o.modelId] = o.source
    sourceOf.value = out
    bump(res.data.revision)
  } catch {
    /* badges are optional; the editor still loads each model's own order */
  }
}

async function loadModelOrder(id: string, preserveOnError = false): Promise<void> {
  modelOrderError.value = ''
  try {
    const res = await api.get<OrderData>(`/load-balancing/model-orders/${enc(id)}`)
    if (selectedModel.value !== id) return
    modelOrder.value = res.data
    bump(res.data.revision)
    sourceOf.value = { ...sourceOf.value, [id]: res.data.source }
  } catch (err) {
    if (selectedModel.value !== id) return
    if (!preserveOnError && !modelEditor.value?.dirty) modelOrder.value = null
    modelOrderError.value = err instanceof ApiError && err.code === 'RESOURCE_NOT_FOUND' ? '这个模型目前没有可调度的渠道。' : errorTitle(err)
  }
}

async function selectModel(id: string, scroll = false, syncQuery = true): Promise<void> {
  if (id === selectedModel.value || modelSaving.value || modelDeleting.value) return
  if (!(await confirmGlobalDraft())) return
  const editor = modelEditor.value
  if (editor?.dirty) {
    const ok = await confirmAction({ title: '放弃未保存的顺序？', detail: '当前模型的渠道顺序调整还没有保存。', confirmText: '放弃', danger: true })
    if (!ok) return
    editor.reset()
  }
  selectedModel.value = id
  modelOrder.value = null
  if (syncQuery && (route.query.model || '') !== id) router.replace({ query: { ...route.query, model: id } })
  loadModelOrder(id)
  if (scroll) {
    await nextTick()
    modelCard.value?.scrollIntoView({ behavior: 'smooth', block: 'start' })
    const box = mscroll.value
    const item = box?.querySelector<HTMLElement>('.mitem.on')
    if (box && item) box.scrollTop = item.offsetTop - box.clientHeight / 2 + item.clientHeight / 2
  }
}
const modelEditor = ref<InstanceType<typeof OrderEditor> | null>(null)
const globalDraftDirty = computed(() => Boolean(globalEditor.value?.dirty))
const hasUnsavedOrder = computed(() => Boolean(globalEditor.value?.dirty || modelEditor.value?.dirty))
async function confirmGlobalDraft(): Promise<boolean> {
  if (!globalDraftDirty.value) return true
  const ok = await confirmAction({ title: '放弃统一顺序草稿？', detail: '统一渠道顺序还没有保存，继续操作会丢失这份草稿。', confirmText: '放弃并继续', danger: true })
  if (ok) globalEditor.value?.reset()
  return ok
}
async function confirmUnsavedOrder(): Promise<boolean> {
  if (!hasUnsavedOrder.value) return true
  return confirmAction({ title: '放弃未保存的顺序？', detail: '渠道顺序调整还没有保存，继续操作会丢失草稿。', confirmText: '放弃并继续', danger: true })
}
async function openBulkOrder(): Promise<void> {
  if (!(await confirmGlobalDraft())) return
  bulkOpen.value = true
}

async function saveModel(order: string[]): Promise<void> {
  const id = selectedModel.value
  if (orderLocked.value || !id) return
  modelSaving.value = true
  try {
    const res = await api.put<OrderData>(`/load-balancing/model-orders/${enc(id)}`, { order }, { ifMatch: lbRev.value })
    modelOrder.value = res.data
    bump(res.data.revision)
    sourceOf.value = { ...sourceOf.value, [id]: res.data.source }
    toast(`已保存 ${id} 的专属顺序`, 'success')
  } catch (err) {
    if (err instanceof ApiError && err.code === 'REVISION_CONFLICT') {
      toast('渠道顺序已在别处被修改', 'warning', '已载入最新顺序，请重新调整。', 7000)
      loadModelOrder(id)
    } else toast(errorTitle(err), 'error', errorDetail(err), 7000)
  } finally {
    modelSaving.value = false
  }
}

async function deleteModel(): Promise<void> {
  if (orderLocked.value) return
  const id = selectedModel.value
  const ok = await confirmAction({
    title: `恢复 ${id} 的默认顺序？`,
    detail: '会删除这个模型的专属顺序，之后按统一渠道顺序调度。',
    confirmText: '恢复默认',
    danger: true,
  })
  if (!ok || orderLocked.value || selectedModel.value !== id) return
  modelDeleting.value = true
  try {
    await api.del(`/load-balancing/model-orders/${enc(id)}`, { ifMatch: lbRev.value })
    toast('已恢复统一渠道默认', 'success', id)
    await loadModelOrder(id)
  } catch (err) {
    toast(errorTitle(err), 'error', errorDetail(err), 7000)
  } finally {
    modelDeleting.value = false
  }
}

async function onBulkSaved(rev: string): Promise<void> {
  bulkOpen.value = false
  bump(rev)
  loadOrderSources()
  if (selectedModel.value) loadModelOrder(selectedModel.value)
}

// ---- affinity ----
const affinityBusy = ref('')
const FAMILY: Record<string, string> = { anthropic: 'Claude 协议', openai: 'OpenAI 协议' }

async function clearAffinity(family?: 'anthropic' | 'openai'): Promise<void> {
  const summary = catalog.status?.affinitySummary as { server?: number; client?: number } | undefined
  const ok = await confirmAction({
    title: family ? `清除${FAMILY[family]}的会话亲和？` : '清除全部会话亲和？',
    detail:
      (family ? `只清除${FAMILY[family]}家族渠道上的绑定。` : '会同时清除会话指纹亲和与客户端软亲和。') +
      (summary && !family ? `当前约有 ${summary.server ?? 0} 条会话绑定、${summary.client ?? 0} 条客户端绑定。` : '') +
      '清除后，正在进行的对话下一次请求可能换到别的渠道，缓存命中率会暂时下降。',
    confirmText: '确认清除',
    danger: true,
  })
  if (!ok) return
  affinityBusy.value = family || 'all'
  try {
    const res = await api.post<Affinity>(family ? `/affinity/families/${family}/actions/clear` : '/affinity/actions/clear')
    toast('已清除会话亲和', 'success', `会话指纹 ${res.data.fingerprintCount} 条，客户端 ${res.data.clientCount} 条`)
    refreshCatalog(true)
  } catch (err) {
    toast(errorTitle(err), 'error', errorDetail(err), 7000)
  } finally {
    affinityBusy.value = ''
  }
}
const affinity = computed(() => catalog.status?.affinitySummary as { server?: number; client?: number } | undefined)

// ---- lifecycle ----
async function refreshAll(): Promise<void> {
  if (!(await confirmUnsavedOrder())) return
  globalEditor.value?.reset()
  modelEditor.value?.reset()
  refreshCatalog(true)
  await Promise.all([loadMode(), loadGlobal(), loadModels(true)])
  loadOrderSources()
  if (routingModels.value.includes(selectedModel.value)) loadModelOrder(selectedModel.value)
  else if (routingModels.value.length) selectModel(routingModels.value[0], false, false)
  else if (!modelStore.error) selectedModel.value = ''
}

function applyQuery(): void {
  const m = route.query.model
  if (typeof m === 'string' && m && routingModels.value.includes(m)) {
    modelOrderOpen.value = true
    if (m !== selectedModel.value) selectModel(m, true)
  }
}

onMounted(async () => {
  refreshCatalog()
  await Promise.all([loadMode(), loadGlobal(), loadModels()])
  applyQuery()
  if (!selectedModel.value && routingModels.value.length) selectModel(routingModels.value[0], false, false)
  loadOrderSources()
})
watch(() => route.query.model, applyQuery)
function beforeUnload(event: BeforeUnloadEvent): void {
  if (!hasUnsavedOrder.value) return
  event.preventDefault()
  event.returnValue = ''
}
onBeforeRouteLeave(() => confirmUnsavedOrder())
onMounted(() => window.addEventListener('beforeunload', beforeUnload))
onBeforeUnmount(() => window.removeEventListener('beforeunload', beforeUnload))
watch(
  mode,
  (value) => {
    if (value !== null) channelOrderOpen.value = value === 'priority'
  },
  { immediate: true },
)

const saving = computed(() => Boolean(modeBusy.value) || globalSaving.value || modelSaving.value || modelDeleting.value)
const orderLocked = computed(() => mode.value !== 'priority' || saving.value)
const noModels = computed(() => modelStore.loaded && !modelStore.error && !chatModels.value.some((m) => m.ready) && !hasUnsavedOrder.value)
const notPriority = computed(() => mode.value !== null && mode.value !== 'priority')
</script>

<template>
  <Page class="routing-page" title="负载均衡" subtitle="多个账号或渠道都能用时，决定先用哪个。" width="normal">
    <template #actions>
      <Btn icon title="刷新" :disabled="saving" @click="refreshAll"><RefreshCw /></Btn>
    </template>

    <p v-if="loadError" class="err"><TriangleAlert /> {{ loadError }}</p>

    <section class="modes bento-grid">
      <template v-if="mode === null && !loadError">
        <Skeleton v-for="i in 3" :key="i" h="150px" r="14px" />
      </template>
      <button
        v-for="m in MODES"
        v-else
        :key="m.value"
        type="button"
        class="mode"
        :class="{ on: mode === m.value }"
        :aria-pressed="mode === m.value"
        :title="m.help"
        :disabled="saving"
        @click="setMode(m.value)"
      >
        <span class="mode-head">
          <span class="mode-ic"><component :is="m.icon" /></span>
          <span class="mode-t">{{ m.title }}</span>
          <span v-if="mode === m.value" class="mode-ck"><Check /> 当前</span>
          <span v-else-if="modeBusy === m.value" class="faint small">切换中…</span>
        </span>
        <span class="mode-what">{{ m.what }}</span>
      </button>
    </section>

    <p v-if="modelStore.error && !routingModels.length && !hasUnsavedOrder" class="err"><TriangleAlert /> {{ errorTitle(modelStore.error) }}</p>
    <Empty v-else-if="noModels" title="先添加账号或渠道，再配置渠道顺序。">
      <Btn variant="primary" @click="router.push('/models')">去模型中心</Btn>
    </Empty>
    <template v-else-if="routingModels.length || hasUnsavedOrder">
      <p v-if="notPriority" class="hint"><TriangleAlert /> 当前排序不会生效。切换到「优先级调度」后才能编辑并使用手动顺序。</p>

      <Disclosure v-model:open="channelOrderOpen" title="渠道顺序" :summary="mode === 'priority' ? '越靠前越优先' : '切换到优先级调度后生效'">
        <Card class="glass-card" title="统一渠道顺序" subtitle="没有专属顺序的模型都按这里的顺序尝试。">
          <template #icon><Scale /></template>
          <OrderEditor v-if="globalOrder" ref="globalEditor" :order="globalOrder.order" :saving="globalSaving" :disabled="orderLocked" @save="saveGlobal" />
          <div v-else class="sk"><Skeleton v-for="i in 5" :key="i" h="36px" r="8px" /></div>
        </Card>
      </Disclosure>

      <Disclosure v-model:open="modelOrderOpen" title="模型专属顺序 · 高级设置" summary="留空即继承统一顺序" :count="customCount">
        <div ref="modelCard" class="anchor">
          <Card class="glass-card" title="模型专属顺序" subtitle="留空即继承统一顺序。保存后只对所选模型生效。">
            <template #icon><Shuffle /></template>
            <template #actions>
              <Btn size="sm" :disabled="orderLocked" @click="openBulkOrder"><ListChecks /> 批量设置</Btn>
            </template>
            <div class="per">
              <aside class="mlist">
                <SearchField v-model="modelQ" width="100%" placeholder="搜索模型名或别名" />
                <Segmented
                  v-model="modelFilter"
                  size="sm"
                  :options="[
                    { value: 'all', label: `全部 ${chatModels.length}` },
                    { value: 'custom', label: `已自定义 ${customCount}` },
                  ]"
                />
                <div ref="mscroll" class="mscroll">
                  <template v-if="modelStore.loading && !chatModels.length">
                    <Skeleton v-for="i in 6" :key="i" h="30px" r="7px" />
                  </template>
                  <button
                    v-for="m in visibleModels"
                    :key="m.id"
                    type="button"
                    class="mitem"
                    :class="{ on: m.id === selectedModel, off: m.status.tone === 'neutral' }"
                    :title="m.status.title || (m.status.tone === 'neutral' ? `${m.status.label}：当前不参与调度` : undefined)"
                    @click="selectModel(m.id)"
                  >
                    <span class="model-main">
                      <span class="mono truncate">{{ m.id }}</span>
                      <span v-if="modelAliasHit(m)" class="alias-hit truncate">别名 · {{ modelAliasHit(m) }}</span>
                    </span>
                    <span class="source-count">{{ m.sources }} 个渠道</span>
                    <Badge v-if="sourceOf[m.id] === 'modelOverride'" tone="blue">专属</Badge>
                    <Badge :tone="m.status.tone" dot>{{ m.status.label }}</Badge>
                  </button>
                  <p v-if="!modelStore.loading && !visibleModels.length" class="faint small pad">没有匹配的模型</p>
                </div>
              </aside>
              <div class="medit">
                <template v-if="selectedModel">
                  <div class="mhead">
                    <button class="mono mname" @click="openModel(selectedModel)">{{ selectedModel }}</button>
                    <Badge v-if="modelOrder" :tone="modelOrder.source === 'modelOverride' ? 'blue' : 'neutral'">
                      {{ modelOrder.source === 'modelOverride' ? '使用专属顺序' : '继承统一顺序' }}
                    </Badge>
                    <span class="spacer" />
                    <Btn v-if="modelOrder?.source === 'modelOverride'" size="sm" variant="ghost" :loading="modelDeleting" :disabled="orderLocked" @click="deleteModel"><RotateCcw /> 恢复默认</Btn>
                  </div>
                  <p class="faint small">这里只列出能提供这个模型的账号和渠道。</p>
                  <p v-if="modelOrderError" class="err small">{{ modelOrderError }}</p>
                  <OrderEditor v-if="modelOrder" :disabled="orderLocked" ref="modelEditor" :model="selectedModel" :order="modelOrder.order" :saving="modelSaving" empty-text="这个模型目前没有可调度的渠道。" @save="saveModel" />
                  <div v-else-if="!modelOrderError" class="sk"><Skeleton v-for="i in 4" :key="i" h="36px" r="8px" /></div>
                </template>
              </div>
            </div>
          </Card>
        </div>
      </Disclosure>
    </template>

    <Disclosure title="会话亲和清理" summary="仅在调整顺序或渠道异常时使用">
      <Card class="glass-card" title="会话亲和" subtitle="同一段对话尽量留在同一个渠道上，以提高缓存命中、保持上下文一致">
        <template #icon><Eraser /></template>
        <div class="aff">
          <p class="small">
            调整顺序或渠道出问题后，如果希望正在进行的对话立刻按新顺序分配，可以清除亲和绑定。
            <template v-if="affinity">当前约有 <b class="mono">{{ affinity.server ?? 0 }}</b> 条会话绑定、<b class="mono">{{ affinity.client ?? 0 }}</b> 条客户端绑定。</template>
          </p>
          <div class="aff-acts">
            <Btn variant="danger" :loading="affinityBusy === 'all'" @click="clearAffinity()"><Eraser /> 清除全部亲和</Btn>
            <Btn :loading="affinityBusy === 'anthropic'" @click="clearAffinity('anthropic')">仅清除 Claude 协议</Btn>
            <Btn :loading="affinityBusy === 'openai'" @click="clearAffinity('openai')">仅清除 OpenAI 协议</Btn>
          </div>
        </div>
      </Card>
    </Disclosure>

    <BulkOrderModal
      :open="bulkOpen && !orderLocked"
      :models="routingModels.map((id) => ({ value: id, hint: sourceOf[id] === 'modelOverride' ? '已有专属顺序' : undefined }))"
      :global-order="globalOrder?.order || []"
      :revision="lbRev"
      :initial="selectedModel ? [selectedModel] : []"
      @close="bulkOpen = false"
      @saved="onBulkSaved"
    />
  </Page>
</template>

<style scoped>
.routing-page :deep(h2) {
  color: color-mix(in srgb, var(--rome-title) 55%, var(--text));
}
.routing-page :deep(.pi.k-glyph) {
  background: var(--rome-primary-solid);
  color: var(--rome-primary-contrast);
}
.err {
  overflow-wrap: anywhere;
  display: flex;
  align-items: center;
  gap: 8px;
  color: var(--text-2);
}
.err svg,
.hint svg {
  width: 15px;
  height: 15px;
  color: var(--orange);
  flex-shrink: 0;
}
.modes {
  display: grid;
  grid-template-columns: repeat(3, minmax(0, 1fr));
  align-items: stretch;
  gap: 14px;
  margin-bottom: 2px;
}
.mode {
  display: flex;
  flex-direction: column;
  gap: 8px;
  height: 100%;
  min-height: 136px;
  padding: 18px 18px 20px;
  border-radius: 20px;
  text-align: left;
  background: color-mix(in srgb, var(--surface-raised) 78%, transparent);
  border: 1px solid color-mix(in srgb, var(--border) 82%, transparent);
  box-shadow: inset 0 1px 0 var(--rome-glass-highlight), var(--shadow-sm);
  backdrop-filter: blur(18px);
  transition: background 0.2s, border-color 0.2s, box-shadow 0.2s;
  position: relative;
  overflow: hidden;
}
.mode:focus-visible {
  outline: 2px solid var(--accent);
  outline-offset: 3px;
}
.mode::after {
  content: '';
  position: absolute;
  right: 0;
  bottom: 0;
  width: 86px;
  height: 68px;
  border-radius: 50%;
  background: color-mix(in srgb, var(--accent) 11%, transparent);
  filter: blur(14px);
  pointer-events: none;
}
.mode:hover:not(:disabled) {
  background: color-mix(in srgb, var(--accent) 6%, var(--surface-raised));
  border-color: var(--border-strong);
  transform: translateY(-2px);
  box-shadow: inset 0 1px 0 var(--rome-glass-highlight), var(--shadow-md);
}
.mode.on {
  border-color: var(--accent);
  box-shadow: inset 0 0 0 1px var(--accent), 0 8px 20px color-mix(in srgb, var(--accent) 14%, transparent);
  background: color-mix(in srgb, var(--accent) 7%, var(--surface));
}
.mode-head {
  display: flex;
  width: 100%;
  flex-wrap: wrap;
  align-items: center;
  gap: 8px;
}
.mode-ic {
  width: 28px;
  height: 28px;
  display: grid;
  place-items: center;
  border-radius: 11px;
  color: var(--accent);
  background: var(--accent-soft);
}
.mode-ic svg {
  width: 16px;
  height: 16px;
}
.mode-t {
  flex: 1;
  font-size: 14px;
  font-weight: 650;
}
.mode-ck {
  display: inline-flex;
  align-items: center;
  gap: 3px;
  font-size: 12px;
  font-weight: 600;
  color: color-mix(in srgb, var(--accent) 55%, var(--text));
}
.mode-ck svg {
  width: 13px;
  height: 13px;
}
.mode-what {
  min-height: 42px;
  font-size: 13px;
  font-weight: 550;
  line-height: 1.45;
}
.routing-page :deep(.summary),
.routing-page :deep(.card-sub),
.routing-page :deep(.faint),
.routing-page :deep(.count) {
  color: var(--text-2);
}
.routing-page :deep(.badge) {
  color: color-mix(in srgb, var(--tone) 32%, var(--text));
}
.hint {
  display: flex;
  align-items: flex-start;
  gap: 8px;
  padding: 10px 12px;
  border-radius: 10px;
  font-size: 12.5px;
  color: var(--text-2);
  background: color-mix(in srgb, var(--orange) 11%, transparent);
}
.hint svg {
  margin-top: 1px;
}
.sk {
  display: flex;
  flex-direction: column;
  gap: 6px;
}
.anchor {
  scroll-margin-top: 16px;
}
.per {
  display: grid;
  grid-template-columns: 300px minmax(0, 1fr);
  gap: 20px;
  min-height: 380px;
}
.mlist {
  display: flex;
  flex-direction: column;
  gap: 10px;
  padding: 12px;
  border: 0.5px solid var(--hairline);
  border-radius: 18px;
  background: color-mix(in srgb, var(--fill-3) 58%, transparent);
  min-width: 0;
}
.mscroll {
  position: relative;
  display: flex;
  flex-direction: column;
  gap: 1px;
  max-height: 460px;
  overflow-y: auto;
  padding-right: 2px;
}
.mitem {
  display: flex;
  align-items: center;
  gap: 6px;
  min-height: 38px;
  padding: 0 10px;
  border: 1px solid transparent;
  border-radius: 11px;
  font-size: 12.5px;
  text-align: left;
}
.mitem .mono {
  flex: 1;
  min-width: 0;
}
.model-main {
  display: flex;
  flex: 1;
  min-width: 0;
  flex-direction: column;
  gap: 1px;
}
.alias-hit {
  color: var(--accent);
  font-size: 10.5px;
}
.source-count {
  flex-shrink: 0;
  color: var(--text-2);
  font-size: 10.5px;
  font-variant-numeric: tabular-nums;
  white-space: nowrap;
}
.mitem:hover {
  background: color-mix(in srgb, var(--accent) 5%, var(--fill-3));
}
.mitem.on {
  background: var(--accent-soft);
  border-color: var(--accent);
  box-shadow: inset 3px 0 0 var(--accent);
  color: var(--text);
}
.mitem.off .mono {
  color: var(--text-2);
  font-style: italic;
}
.medit {
  display: flex;
  flex-direction: column;
  gap: 12px;
  padding: 14px 16px;
  border: 0.5px solid var(--hairline);
  border-radius: 18px;
  background: color-mix(in srgb, var(--surface) 62%, transparent);
  min-width: 0;
}
.mhead {
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  gap: 8px;
}
.mname {
  font-size: 14px;
  font-weight: 650;
  text-align: left;
  min-width: 0;
  max-width: min(100%, 46ch);
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
}
.mname:hover {
  color: var(--accent);
  text-decoration: underline;
}
.spacer {
  flex: 1;
}
.aff {
  display: flex;
  flex-direction: column;
  gap: 16px;
  padding: 2px 0;
}
.glass-card {
  border-color: color-mix(in srgb, var(--border) 80%, transparent);
  background: color-mix(in srgb, var(--surface-raised) 80%, transparent);
  box-shadow: inset 0 1px 0 var(--rome-glass-highlight), var(--shadow-md);
  backdrop-filter: blur(18px);
  position: relative;
  overflow: hidden;
}
.glass-card::before {
  content: '';
  position: absolute;
  inset: 0 18% auto 0;
  height: 1px;
  background: linear-gradient(90deg, color-mix(in srgb, var(--accent) 34%, transparent), transparent);
  pointer-events: none;
}
.aff-acts {
  display: flex;
  flex-wrap: wrap;
  gap: 8px;
}
.small {
  font-size: 12px;
  line-height: 1.6;
}
.pad {
  padding: 8px;
}
@container (max-width: 760px) {
  .modes {
    grid-template-columns: minmax(0, 1fr);
  }
  .mode {
    min-height: 0;
    padding: 13px 16px;
    gap: 5px;
  }
  .per {
    gap: 12px;
    grid-template-columns: minmax(0, 1fr);
  }
  .mscroll {
    max-height: 220px;
  }
  .mname {
    max-width: 100%;
  }
}
@media (prefers-reduced-transparency: reduce) {
  .mode,
  .mlist,
  .medit,
  .glass-card {
    background: var(--surface-raised);
    backdrop-filter: none;
  }
}
</style>
