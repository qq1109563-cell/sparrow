<script setup lang="ts">
import { computed, nextTick, onBeforeUnmount, onMounted, reactive, ref, watch } from 'vue'
import { useRoute } from 'vue-router'
import { Ban, CircleAlert, Eraser, FileUp, Gauge, Plus, RefreshCw, Settings2, ShieldCheck, Snowflake, Trash2, TriangleAlert, Users, X } from '@lucide/vue'
import { api, ApiError } from '@/api/client'
import { onEvent } from '@/api/events'
import { openAccount } from '@/links'
import { confirmAction } from '@/stores/dialogs'
import { inspector, toast, ui } from '@/stores/ui'
import Page from '@/components/ui/Page.vue'
import Btn from '@/components/ui/Btn.vue'
import Disclosure from '@/components/ui/Disclosure.vue'
import Empty from '@/components/ui/Empty.vue'
import SearchField from '@/components/ui/SearchField.vue'
import Segmented from '@/components/ui/Segmented.vue'
import Skeleton from '@/components/ui/Skeleton.vue'
import AccountCard from './AccountCard.vue'
import AccountRow from './AccountRow.vue'
import StatTile from '@/components/ui/StatTile.vue'
import ProviderIcon from '@/components/ProviderIcon.vue'
import AddAccountModal from './AddAccountModal.vue'
import ImportModal from './ImportModal.vue'
import InvalidCleanupModal from './InvalidCleanupModal.vue'
import SettingsModal from './SettingsModal.vue'
import { accountPath, errorToast, fetchAllPages, notifyChanged, oauthBus, runOperation } from './oauthApi'
import { accountRestrictions } from '@/utils/oauthPause'
import { accountState, PROVIDER_ORDER, providerMeta, STATE_FILTERS, STATE_KEYS, type AccountSummary, type StateKey } from './meta'
import { errorTitle } from '@/utils/errors'
import { loadOutcomeTimeline, type OutcomeTimeline } from '@/utils/outcomes'
import type { Schemas } from '@/api/client'

type OrderData = Schemas['OrderData']

const route = useRoute()

const accounts = ref<AccountSummary[]>([])
const listRevision = ref('')
const loading = ref(true)
const error = ref('')
const now = ref(Date.now())

const q = ref('')
const providerFilter = ref<string>('')
const stateFilter = ref<'' | StateKey>('')

const addOpen = ref(false)
const importOpen = ref(false)
const invalidOpen = ref(false)
const settingsOpen = ref(false)
const relogin = ref<{ accountId: string; provider: AccountSummary['provider'] } | null>(null)
const refreshingAll = ref(false)
const refreshNote = ref('')
const refreshFailures = ref<{ accountId: string; name: string; reason: string }[]>([])
const clearingAll = ref(false)

let loadSeq = 0
let loadInFlight = false
let deferredLoad = false
let unmounted = false
let statsRetry: number | undefined
/**
 * One request renders every card: each list item carries the server-built `card` (plan line, usage,
 * local period stats, window stats, projection, cooldown summary). No per-account detail calls.
 */
const outcomes = ref<OutcomeTimeline | null>(null)
const view = ref<'table' | 'cards'>(localStorage.getItem('sparrow.oauth.view') === 'cards' ? 'cards' : 'table')
watch(view, (v) => localStorage.setItem('sparrow.oauth.view', v))
// The table needs desktop width; phones always get the cards.
const effView = computed(() => (ui.width < 900 ? 'cards' : view.value))

function preserveLoadingStats(prev: AccountSummary[], next: AccountSummary[]): AccountSummary[] {
  if (!prev.length) return next
  const byId = new Map(prev.map((a) => [a.accountId, a]))
  return next.map((item) => {
    const oldCard = byId.get(item.accountId)?.card
    const card = item.card
    if (!oldCard || !card) return item
    const anyWindowLoading = Object.values(card.windowStats || {}).some((w) => w.statsLoading)
    if (!card.localPeriod.statsLoading && !anyWindowLoading) return item
    const localPeriod =
      card.localPeriod.statsLoading && !card.localPeriod.stats && oldCard.localPeriod.stats
        ? { ...card.localPeriod, stats: oldCard.localPeriod.stats }
        : card.localPeriod
    const weeklyProjection = !card.weeklyProjection && anyWindowLoading ? oldCard.weeklyProjection : card.weeklyProjection
    const oldSecMap = new Map((oldCard.usageSections || []).map((s) => [s.id, s]))
    const usageSections = anyWindowLoading
      ? (card.usageSections || []).map((s) => {
          const oldSec = oldSecMap.get(s.id)
          if (!oldSec) return s
          const oldItems = new Map(oldSec.items.map((i) => [i.label, i]))
          return {
            ...s,
            items: s.items.map((it) => (!it.local && oldItems.get(it.label)?.local ? { ...it, local: oldItems.get(it.label)?.local } : it)),
          }
        })
      : card.usageSections
    return { ...item, card: { ...card, localPeriod, weeklyProjection, usageSections } }
  })
}

async function load(): Promise<void> {
  if (unmounted) return
  if (drag.id || savingOrder.value || priorityEditing.value) {
    deferredLoad = true
    return
  }
  const seq = ++loadSeq
  loadInFlight = true
  if (!accounts.value.length) loading.value = true
  try {
    const [res, recent] = await Promise.all([
      fetchAllPages<AccountSummary>('/oauth/accounts'),
      loadOutcomeTimeline('channel'),
    ])
    if (unmounted || seq !== loadSeq) return
    if (drag.id || savingOrder.value || priorityEditing.value) {
      deferredLoad = true
      return
    }
    if (recent) outcomes.value = recent
    accounts.value = preserveLoadingStats(accounts.value, res.items)
    listRevision.value = res.revision
    error.value = ''
    // Cold start: stats are computed in the background, so ask again shortly.
    window.clearTimeout(statsRetry)
    if (!unmounted && res.items.some((a) => a.card?.localPeriod.statsLoading || Object.values(a.card?.windowStats || {}).some((w) => w.statsLoading))) {
      statsRetry = window.setTimeout(() => { if (!unmounted) void load() }, 2500)
    }
  } catch (err) {
    if (seq === loadSeq) error.value = errorTitle(err)
  } finally {
    if (!unmounted && seq === loadSeq) {
      loading.value = false
      loadInFlight = false
    }
  }
}
function deferPendingLoad(): void {
  if (!loadInFlight) return
  loadSeq++
  loadInFlight = false
  deferredLoad = true
}
function flushDeferredLoad(): void {
  if (!deferredLoad || drag.id || savingOrder.value || priorityEditing.value) return
  deferredLoad = false
  void load()
}

watch(
  () => oauthBus.version,
  () => load(),
)

// Monthly usage changes with traffic: refresh the affected card a few seconds after a request ends.
const pending = new Set<string>()
let liveTimer: number | undefined
const offFinished = onEvent('request.finished', ({ log }) => {
  const ch = log.channelId
  if (!ch || !ch.startsWith('oauth:')) return
  pending.add(ch.slice(6))
  window.clearTimeout(liveTimer)
  liveTimer = window.setTimeout(() => {
    pending.clear()
    if (unmounted) return
    if (drag.active || savingOrder.value || priorityEditing.value) {
      deferredLoad = true
      return
    }
    void load()
  }, 4000)
})
let ticker: number | undefined
function onFocus(): void {
  if (Date.now() - now.value > 60_000) load()
  now.value = Date.now()
}
onMounted(() => {
  load()
  ticker = window.setInterval(() => (now.value = Date.now()), 30_000)
  window.addEventListener('focus', onFocus)
})
onBeforeUnmount(() => {
  unmounted = true
  loadSeq++
  endDrag()
  offFinished()
  window.clearTimeout(liveTimer)
  window.clearTimeout(statsRetry)
  window.clearTimeout(clickTimer)
  window.clearInterval(ticker)
  window.removeEventListener('focus', onFocus)
})

// ---- deep links: ?status=available|quota|invalid|disabled and ?account=ID ----
let lastAccountQuery = ''
watch(
  () => [route.query.status, route.query.account] as const,
  async ([status, account]) => {
    if (route.path !== '/oauth') return
    const s = typeof status === 'string' ? status : ''
    stateFilter.value = (STATE_KEYS as string[]).includes(s) ? (s as StateKey) : ''
    const id = typeof account === 'string' ? account : ''
    if (id && id !== lastAccountQuery) {
      // router.afterEach closes the inspector after every navigation; open once it has run.
      await nextTick()
      const name = accounts.value.find((a) => a.accountId === id)?.displayName
      openAccount(id, name)
    }
    lastAccountQuery = id
  },
  { immediate: true },
)

// ---- filtering ----
const providers = computed(() => {
  const counts = new Map<string, number>()
  for (const a of accounts.value) counts.set(a.provider, (counts.get(a.provider) || 0) + 1)
  return PROVIDER_ORDER.filter((p) => counts.has(p)).map((p) => ({ value: p, count: counts.get(p) || 0 }))
})

const byProvider = computed(() => accounts.value.filter((a) => !providerFilter.value || a.provider === providerFilter.value))
function countStates(accounts: AccountSummary[]) {
  const c: Record<string, number> = { '': 0, available: 0, quota: 0, invalid: 0, disabled: 0, paused: 0 }
  for (const a of accounts) {
    c['']++
    c[accountState(a).key]++
  }
  return c
}
const stateCounts = computed(() => countStates(byProvider.value))
const stateOptions = computed(() =>
  STATE_FILTERS.map((f) => ({ value: f.value, label: stateCounts.value[f.value] ? `${f.label} ${stateCounts.value[f.value]}` : f.label })),
)
const visible = computed(() => {
  const s = q.value.trim().toLowerCase()
  return byProvider.value.filter((a) => {
    if (stateFilter.value && accountState(a).key !== stateFilter.value) return false
    if (!s) return true
    return [a.displayName, a.identity, a.accountId, providerMeta(a.provider).label].some((v) => v.toLowerCase().includes(s))
  })
})
const filtered = computed(() => Boolean(q.value.trim() || providerFilter.value || stateFilter.value))
const invalidCount = computed(() => accounts.value.filter((a) => a.invalid).length)
const selectedId = computed(() => (inspector.open && inspector.key.startsWith('account:') ? inspector.key.slice(8) : ''))

function clearFilters(): void {
  q.value = ''
  providerFilter.value = ''
  stateFilter.value = ''
}

function open(a: AccountSummary): void {
  openAccount(a.accountId, a.displayName)
}

// Account headlines use the same predicates as the clickable filters; model
// counts are account × model pairs, not unique names across the whole pool.
const summary = computed(() => {
  let models = 0
  let permanent = 0
  for (const a of accounts.value) for (const f of accountRestrictions(a)) {
    if (f.scope === 'account') continue
    const n = Number(f.modelCount)
    const modelCount = Number.isFinite(n) && n > 0 ? Math.floor(n) : 0
    models += modelCount
    if (f.kind === 'frozen') permanent += modelCount
  }
  return { models, permanent }
})

// ---- drag to reorder (desktop mouse only). Touch surfaces keep native scrolling. ----
const drag = reactive({ id: '', active: false, x: 0, y: 0, pointerId: -1, before: [] as string[] })
let clickTimer: number | undefined
let suppressClick = false
let dragList: HTMLElement | null = null
let previousSelection: { userSelect: string; webkitUserSelect: string } | null = null
const savingOrder = ref(false)
let orderSaveChain: Promise<void> = Promise.resolve()
const lbOrder = ref<OrderData | null>(null)
const lbRevision = ref('')
let lbSyncDisabled = false
async function syncPriorityChannelOrder(accountIds: string[]): Promise<boolean> {
  if (lbSyncDisabled) return false
  for (let attempt = 0; attempt < 2; attempt++) {
    try {
      const current = lbOrder.value || (await api.get<OrderData>('/load-balancing/channel-order')).data
      const currentOauth = current.order.filter((key) => key.startsWith('oauth:'))
      const currentOauthSet = new Set(currentOauth)
      const wantedOauth = accountIds.map((id) => `oauth:${id}`).filter((key) => currentOauthSet.has(key))
      const wantedSet = new Set(wantedOauth)
      const replacement = [...wantedOauth, ...currentOauth.filter((key) => !wantedSet.has(key))]
      let cursor = 0
      const order: string[] = []
      for (const key of current.order) {
        if (key.startsWith('oauth:')) {
          if (cursor < replacement.length) order.push(replacement[cursor++])
        } else {
          order.push(key)
        }
      }
      if (order.join('\n') === current.order.join('\n')) {
        lbOrder.value = current
        lbRevision.value = current.revision
        return true
      }
      const res = await api.put<OrderData>('/load-balancing/channel-order', { order }, { ifMatch: lbRevision.value || current.revision })
      lbOrder.value = res.data
      lbRevision.value = res.data.revision
      return true
    } catch (err) {
      if (err instanceof ApiError && err.code === 'REVISION_CONFLICT') {
        lbOrder.value = null
        lbRevision.value = ''
        continue
      }
      lbSyncDisabled = true
      return false
    }
  }
  return false
}

function onListPointerDownCapture(): void {
  if (drag.id || priorityEditing.value) return
  suppressClick = false
  window.clearTimeout(clickTimer)
}
function onCardPointerDown(e: PointerEvent, id: string): void {
  if (e.pointerType !== 'mouse' || e.button !== 0 || savingOrder.value || priorityEditing.value || drag.id) return
  if ((e.target as HTMLElement).closest('button, a, input, select, textarea')) return
  dragList = (e.currentTarget as HTMLElement).parentElement
  if (!dragList) return
  deferPendingLoad()
  Object.assign(drag, { id, active: false, x: e.clientX, y: e.clientY, pointerId: e.pointerId })
  window.addEventListener('pointermove', onPointerMove, { passive: false })
  window.addEventListener('pointerup', onPointerUp)
  window.addEventListener('pointercancel', onPointerCancel)
}
function startDrag(): void {
  if (!drag.id || drag.active) return
  drag.active = true
  suppressClick = true
  drag.before = accounts.value.map((a) => a.accountId)
  const style = document.body.style
  previousSelection = { userSelect: style.userSelect, webkitUserSelect: style.webkitUserSelect }
  style.userSelect = 'none'
  style.webkitUserSelect = 'none'
  window.getSelection()?.removeAllRanges()
}
function onPointerMove(e: PointerEvent): void {
  if (!drag.id || e.pointerId !== drag.pointerId) return
  const dist = Math.hypot(e.clientX - drag.x, e.clientY - drag.y)
  if (!drag.active) {
    if (dist < 6) return
    startDrag()
  }
  e.preventDefault()
  const overId = dropTarget(e.clientX, e.clientY)
  if (overId) moveBefore(drag.id, overId)
  autoScroll(e.clientY)
}
function dropTarget(clientX: number, clientY: number): string | undefined {
  if (!dragList) return
  const rect = dragList.getBoundingClientRect()
  const x = clientX - rect.left + dragList.scrollLeft
  const y = clientY - rect.top + dragList.scrollTop
  const ids = new Set(visible.value.map((a) => a.accountId))
  const rows = [...dragList.querySelectorAll<HTMLElement>(':scope > [data-account-id]')]
    .filter((row) => ids.has(row.dataset.accountId || ''))
  const current = rows.find((row) => row.dataset.accountId === drag.id)
  const over = rows.find((row) => x >= row.offsetLeft && x <= row.offsetLeft + row.offsetWidth
    && y >= row.offsetTop && y <= row.offsetTop + row.offsetHeight)
  if (!current || !over || over === current) return
  const from = accounts.value.findIndex((a) => a.accountId === drag.id)
  const to = accounts.value.findIndex((a) => a.accountId === over.dataset.accountId)
  if (from < 0 || to < 0) return
  const horizontal = dragList.classList.contains('grid') && current.offsetTop === over.offsetTop
  const position = horizontal ? x : y
  const middle = horizontal ? over.offsetLeft + over.offsetWidth / 2 : over.offsetTop + over.offsetHeight / 2
  if ((from < to && position < middle) || (from > to && position > middle)) return
  return over.dataset.accountId
}
function moveBefore(id: string, overId: string): void {
  const list = [...accounts.value]
  const from = list.findIndex((a) => a.accountId === id)
  const to = list.findIndex((a) => a.accountId === overId)
  if (from < 0 || to < 0) return
  const [item] = list.splice(from, 1)
  list.splice(to, 0, item)
  accounts.value = list
}
function autoScroll(y: number): void {
  const scroller = (document.querySelector('.content') as HTMLElement | null) || document.scrollingElement
  if (!scroller) return
  const edge = 70
  if (y < edge) scroller.scrollTop -= 14
  else if (y > window.innerHeight - edge) scroller.scrollTop += 14
}
function onPointerUp(e: PointerEvent): void {
  if (e.pointerId !== drag.pointerId) return
  const wasActive = drag.active
  const before = drag.before
  endDrag()
  if (wasActive) void queueOrderSave(before)
  else flushDeferredLoad()
}
function onPointerCancel(e: PointerEvent): void {
  if (e.pointerId !== drag.pointerId) return
  if (drag.active) accounts.value = orderBy(drag.before)
  endDrag()
  flushDeferredLoad()
}
function endDrag(): void {
  window.removeEventListener('pointermove', onPointerMove)
  window.removeEventListener('pointerup', onPointerUp)
  window.removeEventListener('pointercancel', onPointerCancel)
  if (previousSelection) {
    document.body.style.userSelect = previousSelection.userSelect
    document.body.style.webkitUserSelect = previousSelection.webkitUserSelect
    previousSelection = null
  }
  if (drag.active) clickTimer = window.setTimeout(() => (suppressClick = false), 700)
  dragList = null
  Object.assign(drag, { id: '', active: false, pointerId: -1 })
}
function onListClickCapture(e: MouseEvent): void {
  if (!suppressClick || e.detail === 0) return
  e.preventDefault()
  e.stopPropagation()
  suppressClick = false
  window.clearTimeout(clickTimer)
}
function orderBy(ids: string[]): AccountSummary[] {
  const map = new Map(accounts.value.map((a) => [a.accountId, a]))
  return ids.map((id) => map.get(id)).filter((a): a is AccountSummary => Boolean(a))
}
/** Touch / keyboard: move one step relative to the neighbour that is visible under the current filter. */
function moveStep(id: string, delta: number): void {
  if (savingOrder.value || priorityEditing.value) return
  const list = visible.value
  const i = list.findIndex((a) => a.accountId === id)
  const neighbour = list[i + delta]
  if (!neighbour) return
  const before = accounts.value.map((a) => a.accountId)
  const full = accounts.value.map((a) => a.accountId)
  const from = full.indexOf(id)
  full.splice(from, 1)
  const at = full.indexOf(neighbour.accountId) + (delta > 0 ? 1 : 0)
  full.splice(at, 0, id)
  accounts.value = orderBy(full)
  queueOrderSave(before)
}
function queueOrderSave(before: string[]): void {
  const ids = accounts.value.map((a) => a.accountId)
  if (ids.join('\n') === before.join('\n')) {
    flushDeferredLoad()
    return
  }
  savingOrder.value = true
  orderSaveChain = orderSaveChain.then(() => saveOrder(before)).catch(() => undefined)
}
async function saveOrder(before: string[]): Promise<void> {
  const ids = accounts.value.map((a) => a.accountId)
  if (ids.join('\n') === before.join('\n')) {
    savingOrder.value = false
    flushDeferredLoad()
    return
  }
  deferPendingLoad()
  try {
    const res = await api.put<{ revision: string }>('/oauth/account-order', { accountIds: ids }, { ifMatch: listRevision.value })
    listRevision.value = res.data.revision
    const synced = await syncPriorityChannelOrder(ids)
    toast('已保存调度顺序', synced ? 'success' : 'warning', synced ? undefined : '账户列表已保存，但优先级调度顺序同步失败，请到负载均衡页检查。')
  } catch (err) {
    accounts.value = orderBy(before)
    toast('顺序没有保存', err instanceof ApiError && (err.code === 'REVISION_CONFLICT' || err.code === 'RESOURCE_CONFLICT') ? 'warning' : 'error', errorTitle(err), 7000)
    void load()
  } finally {
    savingOrder.value = false
    flushDeferredLoad()
  }
}
function onCardClick(a: AccountSummary): void {
  if (suppressClick) return
  open(a)
}
function onCardKey(e: KeyboardEvent, a: AccountSummary): void {
  const target = e.target as HTMLElement | null
  if (target && target !== e.currentTarget && target.closest('button, a, input, select, textarea, [role="switch"]')) return
  if (e.key === 'Enter' || e.key === ' ') {
    e.preventDefault()
    open(a)
  } else if (e.altKey && (e.key === 'ArrowUp' || e.key === 'ArrowLeft')) (e.preventDefault(), moveStep(a.accountId, -1))
  else if (e.altKey && (e.key === 'ArrowDown' || e.key === 'ArrowRight')) (e.preventDefault(), moveStep(a.accountId, 1))
}
// ---- bulk actions ----
async function refreshAll(): Promise<void> {
  refreshingAll.value = true
  refreshFailures.value = []
  const started = Date.now()
  refreshNote.value = '正在刷新全部账号的用量…'
  const done = await runOperation(() => api.post('/oauth/actions/refresh-usage'), {
    failure: '刷新全部用量失败',
    onProgress: (op) => {
      const sec = Math.round((Date.now() - started) / 1000)
      refreshNote.value = op.progress
        ? `正在刷新用量… ${op.progress.current}/${op.progress.total}`
        : `${op.status === 'queued' ? '排队中' : '正在刷新全部账号的用量'}… 已用 ${sec} 秒`
    },
  })
  refreshingAll.value = false
  refreshNote.value = ''
  if (done?.status === 'succeeded') {
    const rows = ((done.result as { accounts?: { accountId?: unknown; status?: unknown; reason?: unknown; error?: unknown; message?: unknown; code?: unknown }[] } | null)?.accounts || [])
    const names = new Map(accounts.value.map((a) => [a.accountId, a.displayName]))
    refreshFailures.value = rows
      .filter((r) => r.status === 'failed' || r.status === 'timeout')
      .map((r, index) => {
        const accountId = typeof r.accountId === 'string' ? r.accountId : `failed-${index}`
        const rawReason = [r.reason, r.error, r.message, r.code].find((v) => typeof v === 'string' && v.trim())
        const reason = r.status === 'timeout'
          ? '刷新超时，保留旧数据'
          : rawReason ? String(rawReason) : '刷新失败，保留旧数据'
        return { accountId, name: names.get(accountId) || accountId, reason }
      })
    const bad = refreshFailures.value.length
    const ok = rows.length - bad
    toast('用量刷新完成', bad ? 'warning' : 'success', `成功 ${ok} 个，失败 ${bad} 个${bad ? '（失败的账号保留上次数据）' : ''}`, 7000)
  }
  load()
}

async function clearAllErrors(): Promise<void> {
  const ok = await confirmAction({
    title: '清除全部账号的错误？',
    detail: '会清除所有 OAuth 账号的本地运行退避（账号暂停、模型冷却及模型额度退避）。\n不会解除账号额度限制、认证问题或配置停用，也不代表上游恢复。',
    confirmText: '全部清除',
    danger: true,
  })
  if (!ok) return
  clearingAll.value = true
  try {
    const res = await api.post<{ cleared: number }>('/oauth/actions/clear-errors')
    toast(res.data.cleared ? `已清除 ${res.data.cleared} 个 OAuth 账号的本地运行限制` : '没有需要清除的错误', 'success')
    load()
  } catch (err) {
    errorToast(err)
  } finally {
    clearingAll.value = false
  }
}

// ---- per-row actions ----
const rowBusy = reactive<Record<string, string>>({})
async function toggleAccount(a: AccountSummary, on: boolean): Promise<void> {
  rowBusy[a.accountId] = 'toggle'
  try {
    await api.patch(accountPath(a.accountId), { enabled: on }, { ifMatch: a.revision })
    toast(on ? '账号已启用' : '账号已停用', 'success')
    notifyChanged(a.accountId)
  } catch (err) {
    if (err instanceof ApiError && err.code === 'REVISION_CONFLICT') {
      toast('账号已在别处被修改', 'warning', '已载入最新数据，请再试一次。')
      load()
    } else errorToast(err)
  } finally {
    delete rowBusy[a.accountId]
  }
}
const priorityOf = computed(() => new Map(accounts.value.map((a, i) => [a.accountId, i + 1])))
const priorityMap = computed(() => new Map(accounts.value.map((a, i) => [a.accountId, i + 1])))
const priorityEditing = ref(false)
function setPriorityEditing(editing: boolean): void {
  priorityEditing.value = editing
  if (editing) deferPendingLoad()
  else flushDeferredLoad()
}
function setAccountPriority(id: string, targetRank: number): void {
  if (savingOrder.value || accounts.value.length <= 1) return
  const target = Math.min(accounts.value.length, Math.max(1, Math.trunc(targetRank)))
  const from = accounts.value.findIndex((a) => a.accountId === id)
  if (from < 0 || from === target - 1) return
  const before = accounts.value.map((a) => a.accountId)
  const list = [...accounts.value]
  const [item] = list.splice(from, 1)
  list.splice(target - 1, 0, item)
  accounts.value = list
  void queueOrderSave(before)
}

// Supply the shared inspector with facts that only the ordered list knows.
watch([selectedId, priorityOf, outcomes], ([id, priorities, recent]) => {
  if (!id) return
  Object.assign(inspector.props, {
    priority: priorities.get(id),
    outcome: recent?.items['oauth:' + id],
    outcomeFrom: recent?.from,
  })
}, { immediate: true })

const kpis = computed(() => {
  const counts = countStates(accounts.value)
  return { total: accounts.value.length, ok: counts.available, attention: counts.invalid,
    quota: counts.quota, disabled: counts.disabled, models: summary.value.models }
})
const kpiSummary = computed(() => {
  const parts = [`共 ${kpis.value.total} 个`, `可用 ${kpis.value.ok}`]
  if (kpis.value.attention) parts.push(`需处理 ${kpis.value.attention}`)
  if (kpis.value.quota) parts.push(`额度受限 ${kpis.value.quota}`)
  if (kpis.value.disabled) parts.push(`已停用 ${kpis.value.disabled}`)
  if (kpis.value.models) parts.push(`受限模型 ${kpis.value.models}`)
  return parts.join(' · ')
})
const toolsSummary = computed(() =>
  invalidCount.value
    ? `有 ${invalidCount.value} 个失效账号待清理 · 批量导入 · 清除错误 · 全局设置`
    : '批量导入 · 清除错误 · 失效清理 · 全局设置',
)

function showState(key: StateKey): void {
  clearFilters()
  stateFilter.value = key
}

function onCreated(id: string | null): void {
  relogin.value = null
  load()
  if (id) openAccount(id)
}
function startRelogin(a: AccountSummary): void {
  relogin.value = { accountId: a.accountId, provider: a.provider }
}
</script>

<template>
  <Page title="OAuth 账户" width="wide">
    <template v-if="accounts.length" #actions>
      <Btn class="add-account" variant="primary" size="lg" @click="addOpen = true"><Plus /> 新增账号</Btn>
      <Btn class="tool-btn" :loading="refreshingAll" title="刷新全部用量" @click="refreshAll"><RefreshCw /><span class="lbl">刷新用量</span></Btn>
    </template>

    <template v-if="accounts.length" #toolbar>
      <div class="ptabs">
        <button :class="{ on: !providerFilter }" :aria-pressed="!providerFilter" @click="providerFilter = ''">全部 <i v-if="accounts.length" class="num">{{ accounts.length }}</i></button>
        <button v-for="p in providers" :key="p.value" :class="{ on: providerFilter === p.value }" :aria-pressed="providerFilter === p.value" @click="providerFilter = p.value">
          <ProviderIcon :provider="p.value" :size="20" />{{ providerMeta(p.value).label }} <i class="num">{{ p.count }}</i>
        </button>
      </div>
      <div class="frow">
        <SearchField v-model="q" placeholder="搜索名称、邮箱、账号 ID" class="search" />
        <div class="seg-scroll"><Segmented v-model="stateFilter" :options="stateOptions" /></div>
        <span class="grow" />
        <Segmented
          v-if="ui.width >= 900"
          v-model="view"
          :options="[
            { value: 'table', label: '表格' },
            { value: 'cards', label: '卡片' },
          ]"
        />
      </div>
    </template>

    <p v-if="refreshNote" class="progress"><span class="spin" /> {{ refreshNote }}</p>
    <div v-if="refreshFailures.length" class="refresh-failures" role="status">
      <TriangleAlert />
      <div class="refresh-failure-copy">
        <strong>部分账号刷新失败，已保留旧数据</strong>
        <ul>
          <li v-for="failure in refreshFailures" :key="failure.accountId"><b>{{ failure.name }}</b>：{{ failure.reason }}</li>
        </ul>
      </div>
      <button type="button" class="dismiss" aria-label="关闭刷新失败摘要" title="关闭" @click="refreshFailures = []"><X /></button>
    </div>

    <div v-if="accounts.length" class="pool-extras">
      <Disclosure title="账号池状态概览" :summary="kpiSummary" :count="kpis.attention + kpis.quota || undefined">
        <section class="kpis">
          <StatTile dense label="账号总数" :icon="Users" tone="blue" :value="accounts.length ? kpis.total : null" :loading="!accounts.length" sub="已登录的订阅账号" />
          <StatTile dense label="正常可用" :icon="ShieldCheck" tone="green" :value="accounts.length ? kpis.ok : null" :loading="!accounts.length" value-tone="green" sub="无已知暂停" @click="showState('available')" />
          <StatTile dense label="需要处理" :icon="CircleAlert" tone="red" :value="accounts.length ? kpis.attention : null" :loading="!accounts.length" :value-tone="kpis.attention ? 'red' : ''" sub="认证失效、平台限制" @click="showState('invalid')" />
          <StatTile dense label="额度受限" :icon="Gauge" tone="orange" :value="accounts.length ? kpis.quota : null" :loading="!accounts.length" :value-tone="kpis.quota ? 'orange' : ''" sub="账号或模型额度受限" @click="showState('quota')" />
          <StatTile dense label="已停用" :icon="Ban" tone="indigo" :value="accounts.length ? kpis.disabled : null" :loading="!accounts.length" sub="账号配置或规则停用" @click="showState('disabled')" />
          <StatTile dense label="受限来源模型" :icon="Snowflake" tone="cyan" :value="accounts.length ? kpis.models : null" :loading="!accounts.length" :sub="summary.permanent ? `永久冻结 ${summary.permanent}` : '按账号统计 · 冷却或额度暂停'" />
        </section>
      </Disclosure>
      <Disclosure title="账号池维护工具" :summary="toolsSummary" :count="invalidCount || undefined">
        <div class="action-tools" role="group" aria-label="账户维护">
          <Btn class="tool-btn" title="导入账号文件" @click="importOpen = true"><FileUp /><span class="lbl">批量导入</span></Btn>
          <Btn class="tool-btn" :loading="clearingAll" title="清除全部错误" @click="clearAllErrors"><Eraser /><span class="lbl">清除错误</span></Btn>
          <Btn class="tool-btn" title="失效账号清理" @click="invalidOpen = true">
            <Trash2 /><span class="lbl">失效清理</span><span v-if="invalidCount" class="count num">{{ invalidCount }}</span>
          </Btn>
          <Btn class="tool-btn" title="全局设置" @click="settingsOpen = true"><Settings2 /><span class="lbl">全局设置</span></Btn>
        </div>
      </Disclosure>
    </div>
    <p v-if="accounts.length" class="hint">{{ savingOrder ? '正在保存顺序…' : '点击 #序号 输入数字、或桌面端拖动调整优先级，数字越小越优先' }}</p>

      <div v-if="error" class="err">
        <TriangleAlert /> 账号列表加载失败：{{ error }}
        <Btn size="sm" :loading="loading" :disabled="loading" @click="load">重试</Btn>
      </div>
      <div v-else-if="loading" :class="effView === 'table' ? 'sk-rows' : 'grid'">
        <Skeleton v-for="i in 6" :key="i" :h="effView === 'table' ? '92px' : '168px'" r="14px" />
      </div>
      <Empty v-else-if="!accounts.length" title="先登录一个订阅账号，再将它用于转发请求。">
        <Btn variant="primary" @click="addOpen = true"><Plus /> 登录第一个账号</Btn>
      </Empty>
      <Empty v-else-if="!visible.length" title="没有符合条件的账号" detail="换个筛选条件试试">
        <template #icon><ShieldCheck /></template>
        <Btn v-if="filtered" @click="clearFilters">清除筛选</Btn>
      </Empty>
      <div v-else-if="effView === 'table'" class="atable">
        <div class="ahead">
          <span>账号</span>
          <span>主额度</span>
          <span class="r">操作</span>
        </div>
        <TransitionGroup tag="div" name="reorder" class="alist" :class="{ sorting: drag.active }" @pointerdown.capture="onListPointerDownCapture" @click.capture="onListClickCapture">
          <AccountRow
            v-for="a in visible"
            :key="a.accountId"
            :data-account-id="a.accountId"
            :account="a"
            :selected="a.accountId === selectedId"
            :dragging="drag.active && drag.id === a.accountId"
            :busy="rowBusy[a.accountId]"
            :priority="priorityMap.get(a.accountId)"
            :total="accounts.length"
            :priority-busy="savingOrder"
            @pointerdown="onCardPointerDown($event, a.accountId)"
            @open="onCardClick(a)"
            @relogin="startRelogin(a)"
            @keydown="onCardKey($event, a)"
            @toggle="toggleAccount(a, $event)"
            @set-priority="setAccountPriority(a.accountId, $event)"
            @priority-editing="setPriorityEditing"
          />
        </TransitionGroup>
      </div>
      <TransitionGroup v-else tag="div" name="reorder" class="grid" :class="{ sorting: drag.active }" @pointerdown.capture="onListPointerDownCapture" @click.capture="onListClickCapture">
        <AccountCard
          v-for="a in visible"
          :key="a.accountId"
          :data-account-id="a.accountId"
          :account="a"
          :selected="a.accountId === selectedId"
          :dragging="drag.active && drag.id === a.accountId"
          :busy="rowBusy[a.accountId]"
          :priority="priorityMap.get(a.accountId)"
          :total="accounts.length"
          :priority-busy="savingOrder"
          @toggle="toggleAccount(a, $event)"
          @pointerdown="onCardPointerDown($event, a.accountId)"
          @open="onCardClick(a)"
          @relogin="startRelogin(a)"
          @keydown="onCardKey($event, a)"
          @set-priority="setAccountPriority(a.accountId, $event)"
          @priority-editing="setPriorityEditing"
        />
      </TransitionGroup>

    <AddAccountModal :open="addOpen" @close="addOpen = false" @created="onCreated" @import="(addOpen = false), (importOpen = true)" />
    <ImportModal :open="importOpen" @close="importOpen = false" @done="load" />
    <InvalidCleanupModal :open="invalidOpen" @close="invalidOpen = false" @done="load" />
    <SettingsModal :open="settingsOpen" @close="settingsOpen = false" />
    <AddAccountModal :open="Boolean(relogin)" :relogin="relogin" @close="relogin = null" @created="onCreated" />
  </Page>
</template>

<style scoped>
.ptabs {
  display: flex;
  flex-wrap: wrap;
  gap: 6px;
  width: 100%;
  padding: 5px;
  border-radius: 18px;
  background: color-mix(in srgb, var(--fill-3) 72%, transparent);
  box-shadow: inset 0 1px 0 color-mix(in srgb, white 36%, transparent);
}
.action-tools {
  display: flex;
  align-items: center;
  gap: 4px;
  padding: 4px;
  border: 1px solid var(--glass-border);
  border-radius: 999px;
  background: color-mix(in srgb, var(--rome-glass) 68%, transparent);
  box-shadow: var(--glass-specular);
}
.action-tools .tool-btn {
  min-width: 0;
}
.action-tools .count {
  margin-left: -2px;
}
.ptabs button {
  display: inline-flex;
  align-items: center;
  gap: 6px;
  height: 32px;
  padding: 0 12px;
  border-radius: 13px;
  font-size: 13px;
  font-weight: 500;
  color: var(--text-2);
  border: 1px solid transparent;
}
.ptabs button:hover {
  background: var(--surface-hover);
}
.ptabs button.on {
  color: var(--accent);
  font-weight: 600;
  background: var(--accent-soft);
  border-color: var(--accent-line);
}
.ptabs i {
  min-width: 20px;
  padding: 0 6px;
  border-radius: 999px;
  font-style: normal;
  font-size: 11.5px;
  line-height: 18px;
  text-align: center;
  color: var(--text-2);
  background: var(--fill-2);
}
.num {
  font-variant-numeric: tabular-nums;
  font-feature-settings: 'tnum' 1;
}
.ptabs button.on i {
  color: var(--accent);
  background: color-mix(in srgb, var(--accent) 14%, transparent);
}
.frow {
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  gap: 10px;
  width: 100%;
}
.frow .search {
  width: 280px;
}
.grow {
  flex: 1;
}
.kpis {
  display: grid;
  grid-template-columns: repeat(6, minmax(0, 1fr));
  gap: 12px;
  padding: 2px;
}
.kpis > :not(:first-child) {
  cursor: pointer;
}
.hint {
  margin-top: -6px;
  font-size: 12px;
  color: var(--text-3);
}
.atable {
  --cols: minmax(0, 1fr) minmax(0, 1.25fr) 120px;
  display: flex;
  flex-direction: column;
  gap: 8px;
}
.ahead {
  display: grid;
  grid-template-columns: var(--cols);
  column-gap: 12px;
  padding: 0 17px 0 9px;
  font-size: 12px;
  font-weight: 600;
  color: var(--text-3);
}
.ahead .r {
  text-align: right;
}
.alist {
  position: relative;
  display: flex;
  flex-direction: column;
  gap: 8px;
}
.alist.sorting {
  cursor: grabbing;
}
@media (max-width: 1279px) {
  .kpis {
    grid-template-columns: repeat(3, minmax(0, 1fr));
  }
}
@media (max-width: 767px) {
  .action-tools {
    max-width: 100%;
    overflow-x: auto;
    scrollbar-width: none;
  }
  .action-tools::-webkit-scrollbar {
    display: none;
  }
  .add-account {
    flex: 0 0 auto;
  }
  .kpis {
    display: flex;
    overflow-x: auto;
    margin: 0 -10px;
    padding: 0 10px;
  }
  .kpis > * {
    flex: 0 0 140px;
  }
  .frow .search {
    width: 100%;
  }
}
.sk-rows {
  display: flex;
  flex-direction: column;
  gap: 8px;
}
.grid {
  position: relative;
  display: grid;
  grid-template-columns: repeat(auto-fill, minmax(320px, 1fr));
  align-items: stretch;
  gap: 14px;
  padding: 2px;
}
.grid.sorting {
  cursor: grabbing;
}
.grid.sorting :deep(.ac) {
  cursor: grabbing;
}
.reorder-move {
  transition: transform 0.22s var(--ease-out);
}
.summary {
  display: flex;
  flex-wrap: wrap;
  align-items: baseline;
  gap: 4px 14px;
  font-size: 12px;
  color: var(--text-2);
}
.summary b {
  font-size: 13px;
  font-weight: 650;
}
.summary .hint {
  margin-left: auto;
  font-size: 11.5px;
  color: var(--text-3);
}
.seg-scroll {
  max-width: 100%;
  overflow-x: auto;
  scrollbar-width: none;
}
.seg-scroll::-webkit-scrollbar {
  display: none;
}
.count {
  min-width: 16px;
  height: 16px;
  padding: 0 4px;
  border-radius: 8px;
  font-size: 10.5px;
  line-height: 16px;
  text-align: center;
  color: var(--text-inverse);
  background: var(--red);
}
.progress {
  display: flex;
  align-items: center;
  gap: 8px;
  padding: 9px 12px;
  border-radius: var(--radius-md);
  font-size: 12.5px;
  color: var(--text-2);
  background: var(--accent-soft);
}
.spin {
  width: 13px;
  height: 13px;
  border-radius: 50%;
  border: 2px solid var(--accent);
  border-right-color: transparent;
  animation: spin 0.8s linear infinite;
}
.err {
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  gap: 8px;
  color: var(--text-2);
}
.err svg {
  width: 16px;
  height: 16px;
  color: var(--orange);
}
.refresh-failures {
  display: flex;
  align-items: flex-start;
  gap: 10px;
  padding: 10px 12px;
  border: 1px solid color-mix(in srgb, var(--orange) 28%, transparent);
  border-radius: var(--radius-md);
  color: var(--text-2);
  background: color-mix(in srgb, var(--orange-soft, var(--accent-soft)) 72%, var(--rome-glass));
}
.refresh-failures > svg {
  flex: 0 0 auto;
  width: 17px;
  height: 17px;
  margin-top: 1px;
  color: var(--orange);
}
.refresh-failure-copy {
  min-width: 0;
  flex: 1;
  font-size: 12.5px;
}
.refresh-failure-copy strong { color: var(--text); }
.refresh-failure-copy ul { margin: 4px 0 0; padding-left: 18px; }
.refresh-failure-copy li + li { margin-top: 2px; }
.dismiss {
  display: inline-flex;
  flex: 0 0 auto;
  align-items: center;
  justify-content: center;
  width: 28px;
  height: 28px;
  border-radius: 8px;
  color: var(--text-2);
}
.dismiss:hover { color: var(--text); background: var(--surface-hover); }
.dismiss svg { width: 15px; height: 15px; }
@container (max-width: 700px) {
  .grid {
    grid-template-columns: minmax(0, 1fr);
  }
}
@media (max-width: 767px) {
  .ptabs {
    flex-wrap: nowrap;
    margin-inline: -2px;
    padding-inline: 6px;
  }
  .lbl {
    display: none;
  }
  .search,
  .prov {
    flex: 1 1 140px;
    width: auto !important;
  }
  .ptabs button {
    min-height: 40px;
  }
  .frow :deep(.seg) {
    min-height: 40px;
    height: auto;
  }
  .frow :deep(.seg button) {
    min-height: 40px;
  }
}

/* Rome OAuth workspace uses an accent-tinted control surface in both skies. */
.ptabs {
  background: color-mix(in srgb, var(--rome-glass) 82%, var(--accent-soft));
  border: 1px solid var(--glass-border);
  box-shadow: var(--glass-specular), var(--shadow-sm);
  -webkit-backdrop-filter: var(--glass-blur);
  backdrop-filter: var(--glass-blur);
}
.ptabs {
  overflow-x: auto;
  scrollbar-width: thin;
  overscroll-behavior-inline: contain;
}
.ptabs button {
  flex: 0 0 auto;
}
.ptabs button {
  border-radius: 999px;
  transition: background .2s var(--ease-out), color .2s var(--ease-out), transform .2s var(--ease-out);
}
.ptabs button:hover {
  transform: translateY(-1px);
  color: var(--accent);
}
.ptabs button.on {
  color: var(--text);
  background: var(--accent-soft);
  border-color: color-mix(in srgb, var(--accent) 35%, transparent);
  box-shadow: inset 0 1px 0 var(--rome-glass-highlight), 0 5px 14px color-mix(in srgb, var(--accent) 12%, transparent);
}
.frow {
  padding: 10px 12px;
  border-radius: var(--radius-lg);
  background: color-mix(in srgb, var(--rome-glass) 72%, transparent);
  border: 1px solid var(--glass-border);
  box-shadow: var(--glass-specular);
  -webkit-backdrop-filter: var(--glass-blur);
  backdrop-filter: var(--glass-blur);
}
.frow:focus-within {
  border-color: color-mix(in srgb, var(--accent) 42%, var(--glass-border));
  box-shadow: var(--glass-specular), 0 0 0 3px color-mix(in srgb, var(--accent) 12%, transparent);
}
.pool-extras {
  display: flex;
  flex-direction: column;
  gap: 8px;
}
.kpis {
  padding: 4px;
}
.kpis > :deep(*) {
  border-color: var(--glass-border);
  box-shadow: var(--glass-specular), var(--shadow-sm);
}
.atable,
.grid {
  padding: 4px;
  border-radius: var(--radius-xl);
  background: color-mix(in srgb, var(--rome-glass) 42%, transparent);
}
.ahead {
  padding-inline: 17px;
  color: var(--text-2);
}
.hint,
.summary .hint {
  color: var(--text-2);
}
.progress {
  border: 1px solid color-mix(in srgb, var(--accent) 24%, transparent);
  background: color-mix(in srgb, var(--accent-soft) 74%, var(--rome-glass));
  box-shadow: inset 0 1px 0 var(--rome-glass-highlight);
}
.count {
  color: var(--rome-primary-contrast);
  background: var(--rome-primary-solid);
  box-shadow: 0 2px 8px color-mix(in srgb, var(--accent) 22%, transparent);
}
@media (prefers-reduced-transparency: reduce) {
  .ptabs,
  .frow,
  .atable,
  .grid,
  .progress {
    -webkit-backdrop-filter: none;
    backdrop-filter: none;
    background: var(--surface-raised);
  }
  .kpis > :deep(*),
  .ptabs,
  .frow {
    box-shadow: var(--shadow-sm);
  }
}

/* OAuth and API channel workspaces share the same compact control rhythm. */
.frow :deep(.sf) { height: 34px; }
.frow :deep(.seg) { min-height: 34px; }
.frow :deep(.seg button) { min-height: 30px; }
:deep(.empty) { border-radius: 20px; min-height: 208px; }
:deep(.empty .icon svg) { width: 38px; height: 38px; }
:deep(.empty .actions .btn),
:deep(.empty .actions .action-btn) { min-width: 160px; justify-content: center; }
@media (prefers-reduced-motion: reduce) {
  .reorder-move,
  .ptabs button {
    transition: none;
  }
  .ptabs button:hover {
    transform: none;
  }
}
</style>
