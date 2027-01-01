<script setup lang="ts">
import { computed, onBeforeUnmount, onMounted, ref, watch } from 'vue'
import { useRoute } from 'vue-router'
import { Eraser, Link2Off, Plus, RefreshCw, TriangleAlert, Waypoints } from '@lucide/vue'
import { api, enc, type Schemas } from '@/api/client'
import { runAction } from '@/composables/useResource'
import { openChannel } from '@/links'
import { refreshCatalog } from '@/stores/catalog'
import { confirmAction } from '@/stores/dialogs'
import { inspector, toast } from '@/stores/ui'
import { errorDetail, errorTitle } from '@/utils/errors'
import Btn from '@/components/ui/Btn.vue'
import Empty from '@/components/ui/Empty.vue'
import Page from '@/components/ui/Page.vue'
import SearchField from '@/components/ui/SearchField.vue'
import Segmented from '@/components/ui/Segmented.vue'
import Skeleton from '@/components/ui/Skeleton.vue'
import ChannelCard from './ChannelCard.vue'
import ChannelRow from './ChannelRow.vue'
import ChannelCreateModal from './ChannelCreateModal.vue'
import { useCardDrag } from './useCardDrag'
import { channelBus, notifyChannelsChanged, type Catalog, type Channel, type ChannelListItem } from './meta'

type Filter = 'all' | 'ok' | 'problem' | 'off'
const MAX_CHANNEL_PAGES = 200

const route = useRoute()
const channels = ref<ChannelListItem[]>([])
const order = ref<string[]>([])
const orderRevision = ref('')
const providers = ref<Record<string, string>>({})
const loading = ref(true)
const error = ref('')
const q = ref('')
const filter = ref<Filter>('all')
const createOpen = ref(false)
const savingOrder = ref(false)
const busy = ref('')
let timer: number | undefined

async function loadAll(): Promise<ChannelListItem[]> {
  const all: ChannelListItem[] = []
  let page = 1
  for (;;) {
    const res = await api.get<ChannelListItem[]>('/channels', { page, pageSize: 200 })
    if (!Array.isArray(res.data)) throw new Error('渠道列表第 ' + page + ' 页返回了无效数据')
    all.push(...res.data)
    orderRevision.value = (res.meta as { orderRevision?: string }).orderRevision || ''
    if (!res.meta.hasNext) return all
    if (page >= MAX_CHANNEL_PAGES) throw new Error('渠道列表超过最大分页上限（' + MAX_CHANNEL_PAGES + ' 页）')
    page++
  }
}

const view = ref<'table' | 'cards'>(localStorage.getItem('sparrow.channels.view') === 'cards' ? 'cards' : 'table')
watch(view, (v) => localStorage.setItem('sparrow.channels.view', v))
const toggling = ref('')

async function toggleChannel(c: ChannelListItem, on: boolean): Promise<void> {
  toggling.value = c.id
  try {
    await api.patch(`/channels/${enc(c.id)}`, { enabled: on } satisfies Schemas['ChannelUpdateRequest'], { ifMatch: c.revision })
    toast(on ? '渠道已启用' : '渠道已停用', 'success')
    notifyChannelsChanged()
  } catch (err) {
    toast(errorTitle(err), 'error', errorDetail(err), 7000)
    load(true)
  } finally {
    toggling.value = ''
  }
}

async function load(silent = false): Promise<void> {
  if (!silent) loading.value = true
  try {
    const list = await loadAll()
    channels.value = list
    if (!drag.dragging.value) order.value = list.map((c) => c.id)
    error.value = ''
  } catch (err) {
    if (!silent) error.value = errorTitle(err)
  } finally {
    loading.value = false
  }
}

async function loadProviders(): Promise<void> {
  try {
    const cat = (await api.get<Catalog>('/channel-catalog')).data
    providers.value = Object.fromEntries(cat.providers.map((p) => [p.id, p.name]))
  } catch {
    /* names are cosmetic */
  }
}

function providerName(c: Channel): string {
  if (!c.providerId) return ''
  return providers.value[c.providerId] || c.providerId
}

const byId = computed(() => Object.fromEntries(channels.value.map((c) => [c.id, c])))
const ordered = computed(() => order.value.map((id) => byId.value[id]).filter((c): c is ChannelListItem => Boolean(c)))
const counts = computed(() => {
  const out = { all: channels.value.length, ok: 0, problem: 0, off: 0 }
  for (const c of channels.value) {
    if (!c.enabled) out.off++
    else if (['healthy', 'unknown'].includes(c.health)) out.ok++
    else out.problem++
  }
  return out
})
const filtered = computed(() => Boolean(q.value.trim()) || filter.value !== 'all')
const visible = computed(() => {
  const s = q.value.trim().toLowerCase()
  return ordered.value.filter((c) => {
    if (filter.value === 'off' && c.enabled) return false
    if (filter.value === 'ok' && (!c.enabled || !['healthy', 'unknown'].includes(c.health))) return false
    if (filter.value === 'problem' && (!c.enabled || ['healthy', 'unknown'].includes(c.health))) return false
    if (!s) return true
    return [c.name, c.baseUrl, providerName(c), ...c.models.map((m) => m.alias)].some((v) => v && v.toLowerCase().includes(s))
  })
})
const selectedId = computed(() => (inspector.open && inspector.key.startsWith('channel:') ? inspector.key.slice(8) : ''))
function clearFilters(): void {
  q.value = ''
  filter.value = 'all'
}

async function persistOrder(next: string[], previous: string[]): Promise<void> {
  savingOrder.value = true
  try {
    const res = await api.put<{ revision: string }>('/channels/order', { channelIds: next } satisfies Schemas['ChannelOrderRequest'], { ifMatch: orderRevision.value })
    orderRevision.value = res.data.revision
    order.value = next
    toast('已保存渠道顺序', 'success')
  } catch (err) {
    order.value = previous
    toast(errorTitle(err), 'error', errorDetail(err), 7000)
    if ((err as { code?: string }).code === 'REVISION_CONFLICT') load(true)
  } finally {
    savingOrder.value = false
  }
}

function moveChannel(id: string, delta: -1 | 1): void {
  if (filtered.value || savingOrder.value) return
  const previous = [...order.value]
  const index = previous.indexOf(id)
  const target = index + delta
  if (index < 0 || target < 0 || target >= previous.length) return
  const next = [...previous]
  ;[next[index], next[target]] = [next[target], next[index]]
  order.value = next
  void persistOrder(next, previous)
}

// Drag a card by its handle; the new order is saved as soon as it is dropped.
const drag = useCardDrag(order, async (next, previous) => {
  await persistOrder(next, previous)
})
function startDrag(e: PointerEvent, id: string): void {
  if (savingOrder.value) return
  drag.start(e, id)
}

async function clearAllErrors(): Promise<void> {
  const ok = await confirmAction({
    title: '清除全部渠道的错误？',
    detail: '会清空所有渠道（含 OAuth 账号）的本地运行冷却与失败计数；不会启用已停用的来源，也不代表上游已恢复。',
    confirmText: '全部清除',
    danger: true,
  })
  if (!ok) return
  busy.value = 'errors'
  const res = await runAction(() => api.post<{ affected: number }>('/channels/actions/clear-errors'))
  busy.value = ''
  if (res) toast(`已清除 ${res.affected} 条冷却记录`, 'success')
  load(true)
}
async function clearAllAffinity(): Promise<void> {
  const ok = await confirmAction({
    title: '清除全部亲和绑定？',
    detail: '会清空所有会话与渠道之间的亲和记录（服务端和客户端两类），之后的请求会重新选择渠道，可能导致缓存命中率暂时下降。',
    confirmText: '全部清除',
    danger: true,
  })
  if (!ok) return
  busy.value = 'affinity'
  const res = await runAction(() => api.post<{ affected: number }>('/channels/actions/clear-affinity'))
  busy.value = ''
  if (res) toast(`已清除 ${res.affected} 条亲和记录`, 'success')
  load(true)
}

async function onCreated(c: Channel): Promise<void> {
  await refreshCatalog(true).catch(() => undefined)
  await load(true)
  openChannel(c.id)
}

async function applyDeepLink(): Promise<void> {
  const id = route.query.channel
  if (typeof id !== 'string' || !id) return
  await refreshCatalog().catch(() => undefined)
  openChannel(id)
}

watch(() => channelBus.version, () => load(true))
watch(() => route.query.channel, applyDeepLink)
onMounted(() => {
  load()
  loadProviders()
  applyDeepLink()
  timer = window.setInterval(() => document.visibilityState === 'visible' && !drag.dragging.value && !savingOrder.value && load(true), 30_000)
})
onBeforeUnmount(() => window.clearInterval(timer))
</script>

<template>
  <Page class="channels" title="API 渠道" width="wide">
    <template v-if="channels.length" #actions>
      <Btn variant="primary" size="lg" @click="createOpen = true"><Plus /> 添加渠道</Btn>
    </template>
    <template v-if="channels.length" #toolbar>
      <div class="toolbar-main">
        <SearchField v-model="q" placeholder="搜索名称、地址或模型" />
        <Segmented
          v-model="filter"
          size="sm"
          :options="[
            { value: 'all', label: `全部 ${counts.all}` },
            { value: 'ok', label: `正常 ${counts.ok}` },
            { value: 'problem', label: `需关注 ${counts.problem}` },
            { value: 'off', label: `已停用 ${counts.off}` },
          ]"
        />
      </div>
      <div class="toolbar-side">
        <span v-if="savingOrder" class="saving">正在保存顺序…</span>
        <div class="utility-actions" aria-label="渠道维护操作">
          <Btn icon size="sm" variant="ghost" title="清除全部错误" aria-label="清除全部错误" :loading="busy === 'errors'" @click="clearAllErrors"><Eraser /></Btn>
          <Btn icon size="sm" variant="ghost" title="清除全部亲和绑定" aria-label="清除全部亲和绑定" :loading="busy === 'affinity'" @click="clearAllAffinity"><Link2Off /></Btn>
        </div>
        <Segmented
          v-model="view"
          :options="[
            { value: 'table', label: '表格' },
            { value: 'cards', label: '卡片' },
          ]"
        />
        <Btn icon title="刷新" aria-label="刷新渠道" :loading="loading && !!channels.length" :disabled="loading" @click="load()"><RefreshCw /></Btn>
      </div>
    </template>

    <p v-if="error" class="err"><TriangleAlert /> {{ error }} <Btn size="sm" :loading="loading" :disabled="loading" @click="load()">重试</Btn></p>
    <div v-else-if="loading && !channels.length" class="grid">
      <Skeleton v-for="i in 6" :key="i" h="84px" r="14px" />
    </div>
    <div v-else-if="channels.length" class="channel-content">
      <Empty v-if="!visible.length" title="没有符合条件的渠道" detail="换个关键词或筛选条件试试">
        <Btn @click="clearFilters">清除筛选</Btn>
      </Empty>
      <div v-else-if="view === 'table'" class="ctable">
        <div class="chead">
          <span />
          <span>渠道</span>
          <span>模型数</span>
          <span>健康状态</span>
          <span class="r">启用</span>
        </div>
        <TransitionGroup tag="div" name="reorder" class="clist" data-drag-grid>
          <ChannelRow
            v-for="c in visible"
            :key="c.id"
            :channel="c"
            :provider-name="providerName(c)"
            :selected="selectedId === c.id"
            :dragging="drag.dragging.value === c.id"
            :draggable="!filtered && !savingOrder && channels.length > 1"
            :busy="toggling === c.id"
            @open="openChannel(c.id)"
            @dragstart="startDrag($event, c.id)"
            @reorder="moveChannel(c.id, $event)"
            @toggle="toggleChannel(c, $event)"
          />
        </TransitionGroup>
      </div>
      <TransitionGroup v-else tag="div" name="reorder" class="grid" data-drag-grid>
        <ChannelCard
          v-for="c in visible"
          :key="c.id"
          :channel="c"
          :provider-name="providerName(c)"
          :selected="selectedId === c.id"
          :dragging="drag.dragging.value === c.id"
          :draggable="!filtered && !savingOrder && channels.length > 1"
          :busy="toggling === c.id"
          @open="openChannel(c.id)"
          @dragstart="startDrag($event, c.id)"
          @reorder="moveChannel(c.id, $event)"
          @toggle="toggleChannel(c, $event)"
        />
      </TransitionGroup>
    </div>
    <Empty v-else title="先添加 API 渠道，模型列表才会有可用来源。">
      <template #icon><Waypoints /></template>
      <Btn variant="primary" @click="createOpen = true"><Plus /> 添加渠道</Btn>
    </Empty>

    <ChannelCreateModal :open="createOpen" :existing-names="channels.map((c) => c.name)" @close="createOpen = false" @created="onCreated" />
  </Page>
</template>

<style scoped>
.channels :deep(h2) {
  color: color-mix(in srgb, var(--rome-title) 65%, var(--text));
}
.channels :deep(.toolbar) {
  padding-inline: 8px;
}
.toolbar-main :deep(.seg button::after) { inset-inline: 0; }
.toolbar-side :deep(.btn.icon) { width: 36px; height: 36px; }
.toolbar-main :deep(.sf) { height: 34px; }
.toolbar-main :deep(.seg),
.toolbar-side :deep(.seg) { min-height: 34px; }
.toolbar-main :deep(.seg button),
.toolbar-side :deep(.seg button) { min-height: 30px; }
.toolbar-main :deep(.seg button) { font-variant-numeric: tabular-nums; }
.num { font-variant-numeric: tabular-nums; }
.channels :deep(.empty) { border-radius: 20px; min-height: 208px; }
.channels :deep(.empty .icon svg) { width: 38px; height: 38px; }
.channels :deep(.empty .actions .btn),
.channels :deep(.empty .actions .action-btn) { min-width: 160px; justify-content: center; }

.ctable {
  --cols: 28px minmax(0, 2fr) minmax(80px, 1fr) minmax(100px, 1fr) 48px;
  display: flex;
  flex-direction: column;
  gap: 8px;
  padding: 4px;
  border-radius: var(--radius-lg);
  background: color-mix(in srgb, var(--glass-bg) 42%, transparent);
  box-shadow: inset 0 1px 0 color-mix(in srgb, white 34%, transparent);
}
.chead {
  display: grid;
  grid-template-columns: var(--cols);
  column-gap: 14px;
  padding: 7px 17px 5px 9px;
  font-size: 12px;
  font-weight: 600;
  color: var(--text-2);
  letter-spacing: 0.01em;
  border-bottom: 1px solid color-mix(in srgb, var(--accent) 14%, transparent);
  text-shadow: 0 1px 0 color-mix(in srgb, white 35%, transparent);
}
.chead .r {
  text-align: right;
}
.clist {
  display: flex;
  flex-direction: column;
  gap: 10px;
}
@container (max-width: 560px) {
  .chead { display: none; }
}
.grid {
  display: grid;
  grid-template-columns: repeat(auto-fill, minmax(min(100%, 320px), 1fr));
  align-items: stretch;
  gap: 14px;
  padding: 4px;
}
.reorder-move {
  transition: transform 0.22s var(--ease-out);
}
.reorder-enter-active,
.reorder-leave-active {
  transition: opacity 0.2s var(--ease-out), transform 0.2s var(--ease-out);
}
.reorder-enter-from,
.reorder-leave-to {
  opacity: 0;
  transform: translateY(8px) scale(0.985);
}
.toolbar-main,
.toolbar-side {
  display: flex;
  align-items: center;
  gap: 10px;
  min-width: 0;
}
.toolbar-main {
  flex: 1 1 520px;
  flex-wrap: wrap;
}
.toolbar-side {
  flex-wrap: wrap;
  margin-left: auto;
}
.utility-actions {
  display: inline-flex;
  align-items: center;
  gap: 3px;
  padding-right: 2px;
  border-right: 1px solid var(--hairline);
}
.channel-content {
  display: flex;
  flex-direction: column;
  gap: 12px;
}
.saving {
  display: inline-flex;
  align-items: center;
  min-height: 28px;
  padding: 0 10px;
  border: 1px solid color-mix(in srgb, var(--accent) 28%, transparent);
  border-radius: var(--radius-pill);
  background: color-mix(in srgb, var(--accent-soft) 72%, var(--glass-bg));
  font-size: 12px;
  color: color-mix(in srgb, var(--text) 82%, var(--accent) 18%);
  box-shadow: inset 0 1px 0 color-mix(in srgb, white 58%, transparent);
}
.err {
  display: flex;
  align-items: center;
  gap: 8px;
  padding: 10px 12px;
  border: 1px solid color-mix(in srgb, var(--orange) 28%, transparent);
  border-radius: var(--radius-md);
  background: color-mix(in srgb, var(--orange) 7%, var(--glass-bg));
  color: var(--text-2);
}
.err svg {
  width: 16px;
  height: 16px;
  color: var(--orange);
}
@media (prefers-reduced-motion: reduce) {
  .reorder-move,
  .reorder-enter-active,
  .reorder-leave-active {
    transition: none;
  }
}
@media (max-width: 767px) {
  .toolbar-main,
  .toolbar-side {
    width: 100%;
    margin-left: 0;
  }
  .toolbar-main :deep(.seg) {
    width: 100%;
  }
  .toolbar-main :deep(.seg button) {
    padding-inline: 3px;
    color: var(--text);
  }
  .toolbar-main :deep(.sf) {
    flex: 1 1 220px;
  }
  .toolbar-side {
    justify-content: space-between;
  }
  .utility-actions {
    border-right: 0;
    padding-right: 0;
  }
  .toolbar-side :deep(.btn.icon) { width: 40px; min-width: 40px; height: 40px; min-height: 40px; }
}
@container (max-width: 640px) {
  .grid {
    grid-template-columns: minmax(0, 1fr);
  }
}
</style>
