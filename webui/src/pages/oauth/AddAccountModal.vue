<script setup lang="ts">
import { computed, onBeforeUnmount, ref, watch } from 'vue'
import { ArrowLeft, CircleCheck, ExternalLink, FileUp, KeyRound, LogIn, RefreshCw, TriangleAlert } from '@lucide/vue'
import { api, ApiError, enc, type Schemas } from '@/api/client'
import { confirmAction } from '@/stores/dialogs'
import { toast } from '@/stores/ui'
import Btn from '@/components/ui/Btn.vue'
import LiquidGlassLayer from '@/liquid-glass/LiquidGlassLayer.vue'
import CopyText from '@/components/ui/CopyText.vue'
import Disclosure from '@/components/ui/Disclosure.vue'
import Field from '@/components/ui/Field.vue'
import Modal from '@/components/ui/Modal.vue'
import Segmented from '@/components/ui/Segmented.vue'
import Select from '@/components/ui/Select.vue'
import TextArea from '@/components/ui/TextArea.vue'
import TextInput from '@/components/ui/TextInput.vue'
import ProviderIcon from '@/components/ProviderIcon.vue'
import { romeFaceUrl } from '@/utils/providers'
import { goPage } from '@/links'
import { IdentityConflict, errorLine, errorToast, notifyChanged, postKeepingConflict } from './oauthApi'
import { pick, PROVIDER_ORDER, providerMeta, type LoginFlow, type LoginPoll, type Provider } from './meta'

type Mutation = Schemas['OAuthMutationData']
type Method = 'login' | 'json' | 'refreshToken' | 'manual'

const props = defineProps<{
  open: boolean
  /**
   * Re-authorise an existing account (every platform; the account keeps its routing, stats and
   * settings). Zhipu needs its site; WorkBuddy/Qoder realms are restored by the server.
   */
  relogin?: { accountId: string; provider: Provider; realm?: string | null; site?: string | null } | null
}>()
const emit = defineEmits<{ close: []; created: [accountId: string | null]; import: [] }>()

const step = ref<'pick' | 'options' | 'flow' | 'manual' | 'done'>('pick')
const provider = ref<Provider>('claude')
const method = ref<Method>('login')
const realm = ref<'cn' | 'global'>('cn')
const site = ref<'bigmodel' | 'zai'>('bigmodel')
const workspace = ref('')
const qoderMethod = ref<'device' | 'pat'>('device')
const proxyTarget = ref<string>('')
const proxies = ref<string[]>([])
const proxyGroups = ref<{ name: string; members: string[] }[]>([])
const proxiesLoaded = ref(false)
const antigravityOAuthEnabled = ref<boolean | null>(null)
const antigravitySwitchLoading = ref(false)

const flow = ref<LoginFlow | null>(null)
const poll = ref<LoginPoll | null>(null)
const pasted = ref('')
const pat = ref('')
const platform = ref<string>('')
const busy = ref(false)
const flowError = ref('')
const result = ref<{ accountId: string; status: string } | null>(null)
const now = ref(Date.now())

const hasPendingChanges = computed(() => {
  if (result.value) return false
  if (busy.value || flow.value || step.value === 'flow') return true
  if (step.value !== 'pick' && step.value !== 'options') return true
  if (step.value === 'options') {
    if (proxyTarget.value.trim()) return true
    if (provider.value === 'workbuddy' && realm.value !== 'cn') return true
    if (provider.value === 'zhipu' && site.value !== 'bigmodel') return true
    if (provider.value === 'qoder' && (realm.value !== 'global' || qoderMethod.value !== 'device')) return true
  }
  return Boolean(
    workspace.value.trim() ||
      json.value.trim() ||
      refreshToken.value.trim() ||
      emailHint.value.trim() ||
      pat.value.trim() ||
      pasted.value.trim() ||
      manual.value.email.trim() ||
      manual.value.accessToken.trim() ||
      manual.value.refreshToken.trim() ||
      manual.value.displayName.trim(),
  )
})

// manual credential form
const json = ref('')
const refreshToken = ref('')
const emailHint = ref('')
const manual = ref({ email: '', accessToken: '', refreshToken: '', displayName: '' })

let pollTimer: number | undefined
let tick: number | undefined
let epoch = 0
let pollEpoch = 0
let unmounted = false
let startFlowController: AbortController | null = null

function abortPendingStartFlow(): void {
  if (!startFlowController) return
  startFlowController.abort()
  startFlowController = null
  busy.value = false
}

function methodsFor(p: Provider): { value: Method; label: string }[] {
  if (p === 'workbuddy' || p === 'qoder') return [{ value: 'login', label: '网页授权' }]
  if (p === 'zhipu') return [
    { value: 'login', label: '网页授权' },
    { value: 'json', label: '粘贴 JSON' },
  ]
  if (p === 'opendesign') return [
    { value: 'login', label: '网页授权' },
    { value: 'json', label: '粘贴 JSON / Key' },
  ]
  return [
    { value: 'login', label: '网页授权' },
    { value: 'refreshToken', label: 'Refresh Token' },
    { value: 'json', label: '粘贴 JSON' },
    { value: 'manual', label: '手动填写' },
  ]
}

function reset(): void {
  stopPolling()
  step.value = 'pick'
  method.value = 'login'
  flow.value = null
  poll.value = null
  pasted.value = ''
  pat.value = ''
  workspace.value = ''
  proxyTarget.value = ''
  site.value = 'bigmodel'
  platform.value = ''
  flowError.value = ''
  busy.value = false
  result.value = null
  antigravityOAuthEnabled.value = null
  antigravitySwitchLoading.value = false
  json.value = ''
  refreshToken.value = ''
  emailHint.value = ''
  manual.value = { email: '', accessToken: '', refreshToken: '', displayName: '' }
}

let switchEpoch = 0

watch(
  () => props.open,
  (o) => {
    const current = ++epoch
    const currentSwitch = ++switchEpoch
    if (!o) {
      stopPolling()
      abortPendingStartFlow()
      window.clearInterval(tick)
      return
    }
    reset()
    tick = window.setInterval(() => (now.value = Date.now()), 1000)
    antigravitySwitchLoading.value = true
    const switchReq = api
      .get<Schemas['ChannelSwitchSettingsData']>('/settings/channel-switches')
      .then((r) => {
        const enabled = Boolean(r.data.antigravityOAuthEnabled)
        if (currentSwitch === switchEpoch && props.open) antigravityOAuthEnabled.value = enabled
        return enabled
      })
      .catch(() => {
        if (currentSwitch === switchEpoch && props.open) antigravityOAuthEnabled.value = null
        return null
      })
      .finally(() => {
        if (currentSwitch === switchEpoch && props.open) antigravitySwitchLoading.value = false
      })
    if (props.relogin) {
      const reloginTarget = props.relogin
      provider.value = reloginTarget.provider
      realm.value = reloginTarget.realm === 'cn' ? 'cn' : reloginTarget.realm === 'global' ? 'global' : reloginTarget.provider === 'qoder' ? 'global' : 'cn'
      site.value = reloginTarget.site === 'zai' ? 'zai' : 'bigmodel'
      if (reloginTarget.provider === 'antigravity') {
        void switchReq.then((enabled) => {
          if (current !== epoch || !props.open) return
          if (enabled === false) {
            toast('需要先开启 Antigravity 授权', 'error')
            close()
            goPage('/settings', { section: 'channel-switches' })
            return
          }
          startFlow()
        })
      } else {
        startFlow()
      }
    }
  },
  { immediate: true },
)
onBeforeUnmount(() => {
  unmounted = true
  epoch++
  switchEpoch++
  abortPendingStartFlow()
  stopPolling()
  window.clearInterval(tick)
})

function choose(p: Provider): void {
  if (p === 'antigravity' && antigravitySwitchLoading.value) return
  epoch++
  abortPendingStartFlow()
  if (p === 'antigravity' && antigravityOAuthEnabled.value === false) {
    toast('需要先开启 Antigravity 授权', 'error')
    close()
    goPage('/settings', { section: 'channel-switches' })
    return
  }
  provider.value = p
  method.value = 'login'
  realm.value = p === 'qoder' ? 'global' : 'cn'
  qoderMethod.value = 'device'
  step.value = 'options'
  loadProxies()
  // Providers without a required region or login-method choice go straight to the browser flow.
  // Editing login options retires the current link through back().
  if (['claude', 'openai', 'xai', 'antigravity'].includes(p)) void startFlow()
}

/** Proxy choices for a new account, including proxy groups supplied by the server. */
function loadProxies(): void {
  if (proxiesLoaded.value) return
  proxiesLoaded.value = true
  api
    .get<{ name: string }[]>('/proxies')
    .then((r) => (proxies.value = r.data.map((x) => x.name)))
    .catch(() => (proxies.value = []))
  api
    .get<{ name: string; members?: string[] }[]>('/proxy-groups')
    .then((r) => (proxyGroups.value = r.data.map((g) => ({ name: g.name, members: g.members || [] }))))
    .catch(() => (proxyGroups.value = []))
}
const proxyOptions = computed(() => [
  { value: '', label: '继承现有规则' },
  { value: 'direct', label: '直连' },
  ...proxyGroups.value.map((g) => ({ value: g.name, label: `代理组 · ${g.name}${g.members.length ? `（${g.members.join('、')}）` : ''}` })),
  ...proxies.value.filter((p) => p !== 'direct').map((p) => ({ value: p, label: `代理 · ${p}` })),
])
const methodOptions = computed(() => methodsFor(provider.value))
const showMethodTabs = computed(
  () => !props.relogin && step.value !== 'pick' && step.value !== 'done' && methodOptions.value.length > 1,
)
const needsRegionStep = computed(() => ['workbuddy', 'zhipu', 'qoder', 'opendesign'].includes(provider.value))
const hasAdvancedOptions = computed(() => provider.value === 'qoder' || provider.value === 'openai')

const isDeviceFlow = computed(() => Boolean(flow.value && /^(wbflow|zhflow|qdflow|odflow)_/.test(flow.value.flowId)))
/** Claude / OpenAI / Grok / Cursor / Antigravity browser flows (oflow_*): pollable and cancellable. */
const isBrowserFlow = computed(() => Boolean(flow.value && !isDeviceFlow.value))
const preview = computed(() => (flow.value?.devicePreview || null) as Record<string, unknown> | null)
const phase = computed(() => String(pick(preview.value, 'phase') || ''))
const qoderPreparing = computed(() => provider.value === 'qoder' && flow.value && phase.value === 'preparing')
const choices = computed(() => {
  const list = pick<Record<string, unknown>[]>(poll.value?.accountPreview, 'choices')
  return Array.isArray(list) ? list : []
})
const expiresIn = computed(() => {
  if (!flow.value) return ''
  const s = Math.round((new Date(flow.value.expiresAt).getTime() - now.value) / 1000)
  if (s <= 0) return '已过期'
  return `${Math.floor(s / 60)}:${String(s % 60).padStart(2, '0')} 后过期`
})

/** Where the browser lands after login decides what the user has to paste back. */
const redirect = computed(() => {
  try {
    const u = new URL(flow.value?.authUrl || '')
    return u.searchParams.get('redirect_uri') || ''
  } catch {
    return ''
  }
})
const pasteMode = computed<'url' | 'code' | 'none'>(() => {
  const p = provider.value
  if (!['claude', 'openai', 'xai', 'antigravity'].includes(p)) return 'none'
  if (p === 'claude') return 'code'
  if (p === 'antigravity' && /code/i.test(flow.value?.instruction || '')) return 'code'
  return 'url'
})

const POLL_TEXT: Record<string, string> = {
  preparing: '等待确认设备档案',
  confirmed: '设备档案已确认，等待浏览器授权…',
  pending: '等待浏览器授权，正在自动检查…',
  identity_pending: '已取得授权，正在确认账户身份…',
  select_project: '请选择要使用的组织 / 项目',
  ready: '已完成授权，正在自动保存',
  completed: '账号已保存',
  cancelled: '登录已取消',
  expired: '登录链接已过期，请重新开始',
  failed: '登录失败，请重新开始',
}
/** Status of a browser (oflow_) flow, polled while the dialog is open. */
const BROWSER_END: Record<string, string> = {
  failed: '授权页未返回有效结果。',
  cancelled: '授权已取消。',
  expired: '授权链接已过期。',
}

async function startFlow(): Promise<void> {
  if (busy.value || !props.open) return
  const current = epoch
  const startedProvider = provider.value
  const controller = new AbortController()
  startFlowController = controller
  busy.value = true
  flowError.value = ''
  poll.value = null
  pasted.value = ''
  try {
    // Regenerating: retire the previous one-shot flow on the server first.
    if (flow.value && !result.value) await cancelFlow()
    if (current !== epoch || !props.open) return
    const p = provider.value
    const body: Record<string, unknown> = { provider: p }
    if (p === 'workbuddy') body.realm = realm.value
    if (p === 'zhipu') body.site = site.value
    if (p === 'opendesign' && workspace.value.trim()) body.workspace = workspace.value.trim()
    if (p === 'qoder') {
      body.realm = qoderMethod.value === 'pat' && !props.relogin ? 'global' : realm.value
      if (!props.relogin) body.loginMethod = qoderMethod.value
    }
    // A relogin keeps the account's routing; proxy selection only applies to new accounts.
    if (props.relogin) body.reloginAccountId = props.relogin.accountId
    else if (proxyTarget.value) body.proxyTarget = proxyTarget.value
    const res = await api.post<LoginFlow>('/oauth/login-flows', body, { signal: controller.signal })
    if (current !== epoch || provider.value !== startedProvider || !props.open) {
      await cancelLoginFlow(res.data)
      return
    }
    flow.value = res.data
    platform.value = String(pick(res.data.devicePreview, 'platformId') || '')
    step.value = 'flow'
    if (isDeviceFlow.value && !qoderPreparing.value) schedulePoll(1500)
    else if (isBrowserFlow.value) schedulePoll(3000)
  } catch (err) {
    if (current !== epoch || provider.value !== startedProvider || !props.open) return
    step.value = 'flow'
    flowError.value = errorLine(err)
  } finally {
    if (startFlowController === controller) startFlowController = null
    if (current === epoch && provider.value === startedProvider) busy.value = false
  }
}

function stopPolling(): void {
  pollEpoch++
  window.clearTimeout(pollTimer)
  pollTimer = undefined
}
function schedulePoll(ms = 3000): void {
  stopPolling()
  if (unmounted || !props.open) return
  pollTimer = window.setTimeout(doPoll, ms)
}

async function doPoll(): Promise<void> {
  const f = flow.value
  const myPollEpoch = pollEpoch
  const myEpoch = epoch
  if (!f || !props.open || unmounted) return
  try {
    const res = await api.post<LoginPoll>(`/oauth/login-flows/${enc(f.flowId)}/poll`, { flowSecret: f.flowSecret })
    if (unmounted || myPollEpoch !== pollEpoch || myEpoch !== epoch || !props.open || flow.value?.flowId !== f.flowId || result.value) return
    poll.value = res.data
    const s = res.data.status
    if (isBrowserFlow.value) {
      // Browser flows complete through the pasted code / 「我已登录」; polling reports progress.
      if (s === 'completed' && res.data.accountId) {
        finish({ accountId: res.data.accountId, revision: res.data.revision || '', status: res.data.saveStatus || 'created' })
        return
      }
      if (BROWSER_END[s]) {
        // Keep the reason of a failed submission; just add that this login is over.
        flowError.value = flowError.value ? `${flowError.value} 本次链接已失效。` : BROWSER_END[s]
        return
      }
      schedulePoll(3000)
      return
    }
    if (s === 'ready' || s === 'completed') {
      await complete({ completed: true })
      return
    }
    if (['cancelled', 'expired', 'failed'].includes(s)) {
      flowError.value = POLL_TEXT[s]
      return
    }
    if (s === 'select_project') return
    schedulePoll(provider.value === 'workbuddy' ? 5000 : 3000)
  } catch (err) {
    if (unmounted || myPollEpoch !== pollEpoch || myEpoch !== epoch || !props.open || flow.value?.flowId !== f.flowId) return
    flowError.value = errorLine(err)
  }
}

async function complete(extra: Record<string, unknown>, replacePlanToken?: string): Promise<void> {
  const f = flow.value
  if (!f) return
  busy.value = true
  try {
    const body: Record<string, unknown> = { flowSecret: f.flowSecret, ...extra }
    if (replacePlanToken) body.replacePlanToken = replacePlanToken
    const data = await postKeepingConflict<Mutation>(`/oauth/login-flows/${enc(f.flowId)}/complete`, body)
    finish(data)
  } catch (err) {
    const identityMismatch = props.relogin && (err instanceof IdentityConflict || (err instanceof ApiError && err.code === 'IDENTITY_CONFLICT'))
    if (identityMismatch) {
      flowError.value = '登录的不是原来那个账号（身份不一致），原账号没有被修改。请用原账号重新登录。'
    } else if (err instanceof IdentityConflict) {
      const ok = await confirmOverwrite(err.accountId)
      if (ok) {
        busy.value = false
        await complete(extra, err.replacePlanToken)
        return
      }
      flowError.value = '已取消覆盖，现有账号未作任何修改。'
    } else if (isBrowserFlow.value && provider.value !== 'cursor' && err instanceof ApiError && err.code === 'STATE_CONFLICT') {
      // The server's state check: the pasted callback / code belongs to another login.
      flowError.value = '请使用本次链接重新登录'
    } else {
      flowError.value = errorLine(err)
    }
    // A failed submission may end the one-shot flow; refresh its status right away.
    if (isBrowserFlow.value && !result.value) schedulePoll(300)
  } finally {
    busy.value = false
  }
}

function confirmOverwrite(accountId: string): Promise<boolean> {
  return confirmAction({
    title: '已存在相同身份的账号',
    detail: `账号 ${accountId} 已经在账号池里。\n是否用本次登录的凭据覆盖它？账号的统计、调度顺序和设置都会保留。\n取消则不修改现有账号。`,
    confirmText: '覆盖',
  })
}

function finish(data: Mutation): void {
  if (result.value) return
  stopPolling()
  result.value = { accountId: data.accountId, status: data.status }
  step.value = 'done'
  notifyChanged()
  toast(props.relogin ? '账号已重新登录' : data.status === 'replaced' ? '账号已覆盖更新' : '账号已添加', 'success')
}

function submitPasted(): void {
  const v = pasted.value.trim()
  if (!v) return
  complete(/^https?:\/\//i.test(v) ? { callbackUrl: v } : { code: v })
}

async function cancelLoginFlow(f: LoginFlow): Promise<void> {
  try {
    await api.post(`/oauth/login-flows/${enc(f.flowId)}/cancel`, { flowSecret: f.flowSecret })
  } catch {
    /* completed meanwhile (400) — nothing to undo */
  }
}

async function cancelFlow(): Promise<void> {
  const f = flow.value
  stopPolling()
  const s = poll.value?.flowId === f?.flowId ? poll.value?.status || '' : ''
  if (f && !result.value && !['completed', 'cancelled', 'expired', 'failed'].includes(s)) {
    await cancelLoginFlow(f)
  }
}

async function backToPick(): Promise<void> {
  const current = ++epoch
  abortPendingStartFlow()
  await cancelFlow()
  if (current !== epoch || !props.open) return
  flow.value = null
  poll.value = null
  flowError.value = ''
  method.value = 'login'
  step.value = 'pick'
}

async function switchMethod(nextMethod: Method): Promise<void> {
  if (props.relogin) return
  if (
    method.value === nextMethod &&
    ((nextMethod === 'login' && (step.value === 'flow' || step.value === 'options')) ||
      (nextMethod !== 'login' && step.value === 'manual'))
  ) {
    return
  }
  const current = ++epoch
  abortPendingStartFlow()
  await cancelFlow()
  if (current !== epoch || !props.open) return
  flow.value = null
  poll.value = null
  flowError.value = ''
  method.value = nextMethod
  if (nextMethod !== 'login') {
    step.value = 'manual'
    return
  }
  if (['claude', 'openai', 'xai', 'antigravity'].includes(provider.value)) {
    void startFlow()
  } else {
    step.value = 'options'
  }
}

async function back(): Promise<void> {
  const current = ++epoch
  abortPendingStartFlow()
  await cancelFlow()
  if (current !== epoch || !props.open) return
  flow.value = null
  poll.value = null
  flowError.value = ''
  step.value = 'options'
}

async function close(): Promise<void> {
  if (hasPendingChanges.value) {
    // The lifecycle test harness does not mount the global dialog host. In the real app
    // confirmAction is always available, while the fallback keeps cancellation safe there.
    const confirmed = typeof confirmAction === 'function'
      ? await confirmAction({
          title: '确定关闭添加账号？',
          detail: flow.value || busy.value ? '当前授权尚未完成，关闭后本次授权链接会失效。' : '已填写的内容尚未提交，关闭后这些内容会丢失。',
          confirmText: '关闭',
          cancelText: '继续填写',
        })
      : true
    if (!confirmed) return
  }
  const current = ++epoch
  abortPendingStartFlow()
  await cancelFlow()
  if (current !== epoch) return
  if (result.value) emit('created', result.value.accountId)
  emit('close')
}

async function openResult(): Promise<void> {
  const id = result.value?.accountId || null
  result.value = null
  emit('created', id)
  emit('close')
}

// ---- Qoder device profile ----
const platformOptions = computed(() => {
  const list = pick<{ id: string; label: string; supported?: boolean }[]>(preview.value, 'platformChoices') || []
  return list.map((c) => ({ value: c.id, label: c.label, disabled: c.supported === false }))
})
const hardware = computed(() => (pick<Record<string, unknown>>(preview.value, 'hardware') || {}) as Record<string, unknown>)
function gb(v: unknown): string {
  return typeof v === 'number' ? `${Math.round(v / 1024 ** 3)} GB` : '—'
}
async function regenerate(): Promise<void> {
  const f = flow.value
  if (!f) return
  busy.value = true
  try {
    const res = await api.post<LoginFlow>(`/oauth/login-flows/${enc(f.flowId)}/qoder-device/regenerate`, {
      flowSecret: f.flowSecret,
      revision: String(pick(preview.value, 'revision') || ''),
      platform: platform.value || null,
    })
    flow.value = res.data
  } catch (err) {
    errorToast(err)
  } finally {
    busy.value = false
  }
}
async function confirmDevice(): Promise<void> {
  const f = flow.value
  if (!f) return
  busy.value = true
  flowError.value = ''
  try {
    const body: Record<string, unknown> = { flowSecret: f.flowSecret, revision: String(pick(preview.value, 'revision') || '') }
    if (qoderMethod.value === 'pat' && !props.relogin) body.pat = pat.value.trim()
    const res = await api.post<LoginFlow>(`/oauth/login-flows/${enc(f.flowId)}/qoder-device/confirm`, body)
    flow.value = res.data
    schedulePoll(800)
  } catch (err) {
    flowError.value = errorLine(err)
  } finally {
    busy.value = false
  }
}

// ---- Zhipu project selection ----
async function selectProject(c: Record<string, unknown>): Promise<void> {
  const f = flow.value
  if (!f) return
  busy.value = true
  try {
    const data = await postKeepingConflict<Mutation>(`/oauth/login-flows/${enc(f.flowId)}/zhipu/project`, {
      flowSecret: f.flowSecret,
      organizationId: String(pick(c, 'organizationId')),
      projectId: String(pick(c, 'projectId')),
    })
    finish(data)
  } catch (err) {
    flowError.value = errorLine(err)
  } finally {
    busy.value = false
  }
}

// ---- direct credentials ----
const openDesignJsonError = computed(() => {
  if (provider.value !== 'opendesign' || method.value !== 'json') return ''
  const raw = json.value.trim()
  const isValidRuntimeKey = (value: unknown): boolean => {
    if (typeof value !== 'string') return false
    const trimmed = value.trim()
    return /^sk-amr-\S+$/.test(trimmed) && !/[\x00-\x1f\x7f\s]/.test(trimmed)
  }
  if (!raw || isValidRuntimeKey(raw)) return ''
  let data: unknown
  try {
    data = JSON.parse(raw)
  } catch {
    return '请输入完整的 sk-amr- 运行密钥或格式正确的 JSON 对象。'
  }
  if (!data || typeof data !== 'object' || Array.isArray(data)) return '请输入包含运行密钥的 JSON 对象。'
  const root = data as Record<string, unknown>
  const auth = root.auth && typeof root.auth === 'object' && !Array.isArray(root.auth)
    ? (root.auth as Record<string, unknown>)
    : root
  const fields = ['access_token', 'runtime_key', 'runtimeKey', 'api_key', 'apiKey', 'access', 'key']
  const valid = fields.some((field) => isValidRuntimeKey(auth[field]))
  return valid ? '' : 'JSON 中需包含有效的 sk-amr- 运行密钥字段（支持顶层或 auth 对象内）：' + fields.join('、') + '。'
})

const manualValid = computed(() => {
  if (method.value === 'json') return json.value.trim().length >= 2 && !openDesignJsonError.value
  if (method.value === 'refreshToken') return refreshToken.value.trim().length >= 20
  if (method.value === 'manual') return Boolean(manual.value.email.trim() && manual.value.accessToken.trim() && manual.value.refreshToken.trim())
  return false
})

function credentialBody(): Record<string, unknown> {
  const p = provider.value
  if (method.value === 'json') return { kind: 'json', provider: p, payload: json.value.trim() }
  if (method.value === 'refreshToken') return { kind: 'refreshToken', provider: p, refreshToken: refreshToken.value.trim(), emailHint: emailHint.value.trim() || null }
  const m = manual.value
  return {
    kind: 'manual',
    provider: p,
    email: m.email.trim(),
    accessToken: m.accessToken.trim(),
    refreshToken: m.refreshToken.trim(),
    displayName: m.displayName.trim() || null,
  }
}

async function createDirect(replacePlanToken?: string): Promise<void> {
  busy.value = true
  try {
    const body: Record<string, unknown> = { credential: credentialBody() }
    if (replacePlanToken) body.replacePlanToken = replacePlanToken
    const data = await postKeepingConflict<Mutation>('/oauth/accounts', body)
    finish(data)
  } catch (err) {
    if (err instanceof IdentityConflict) {
      const ok = await confirmOverwrite(err.accountId)
      busy.value = false
      if (ok) await createDirect(err.replacePlanToken)
      return
    }
    errorToast(err)
  } finally {
    busy.value = false
  }
}

function next(): void {
  if (method.value === 'login') startFlow()
  else step.value = 'manual'
}

function onFlowProxyChange(value: string): void {
  if (props.relogin || busy.value) return
  proxyTarget.value = value
  void startFlow()
}

const saving = computed(() => poll.value?.status === 'ready' || (isBrowserFlow.value && poll.value?.status === 'confirmed'))
const title = computed(() => {
  if (props.relogin) return `${providerMeta(provider.value).label} 重新登录`
  if (step.value === 'pick') return '新增账号'
  return `新增 ${providerMeta(provider.value).label} 账号`
})
const JSON_HINT: Record<string, string> = {
  zhipu: '必填 site=bigmodel|zai、credential_mode=api_key|oauth；API Key 模式填 model_key；OAuth 模式填 subject / access_token / zcode_token。团队账号另填 plan_scope=team、organization_id、project_id。',
  opendesign: '支持直接粘贴 sk-amr-… 运行密钥，或粘贴 JSON（含 access_token / runtimeKey，可选 control_key、workspace_id、email）。',
}
</script>

<template>
  <Modal :open="open" :title="title" :subtitle="relogin ? '请使用原账号授权，现有设置和统计会保留。' : ''" width="md" :dismissible="!busy" @close="close">
    <nav v-if="!relogin" class="flow-steps" :class="{ compact: step !== 'pick' }" aria-label="添加账号步骤">
      <span class="step" :class="{ active: step === 'pick', complete: step !== 'pick' }"><b>1</b>选择平台</span>
      <span class="step" :class="{ active: step !== 'pick' }"><b>2</b>{{ step === 'done' ? '已保存' : '完成授权' }}</span>
    </nav>
    <div
      v-if="showMethodTabs"
      class="method-tabs"
      role="tablist"
      aria-label="添加方式"
      :style="{ '--tab-cols': methodOptions.length }"
    >
      <button
        v-for="opt in methodOptions"
        :key="opt.value"
        type="button"
        role="tab"
        class="method-tab"
        :class="{ active: method === opt.value }"
        :aria-selected="method === opt.value"
        :disabled="busy && step === 'manual'"
        @click="switchMethod(opt.value)"
      >
        {{ opt.label }}
      </button>
    </div>
    <p v-if="relogin && step === 'pick'" class="waiting" role="status"><span class="spin" /> 正在准备授权链接…</p>
    <!-- 1. platform -->
    <div v-else-if="step === 'pick'" class="providers">
      <button
        v-for="p in PROVIDER_ORDER.filter((x) => Boolean(romeFaceUrl(x)) || x === 'opendesign')"
        :key="p"
        type="button"
        class="prov"
        :class="{ 'prov-disabled': p === 'antigravity' && (antigravitySwitchLoading || antigravityOAuthEnabled === false) }"
        :disabled="p === 'antigravity' && antigravitySwitchLoading"
        @click="choose(p)"
      >
        <ProviderIcon :provider="p" :size="40" :state="p === 'antigravity' && (antigravitySwitchLoading || antigravityOAuthEnabled === false) ? 'disabled' : 'idle'" />
        <span class="pl">{{ p === 'antigravity' && antigravityOAuthEnabled === false ? '需要先开启 Antigravity 授权' : providerMeta(p).label }}</span>
        <span class="ph">
          {{
            p === 'antigravity' && antigravitySwitchLoading
              ? '正在读取渠道开关…'
              : p === 'antigravity' && antigravityOAuthEnabled === false
                ? '打开渠道开关设置'
              : providerMeta(p).hint
          }}
        </span>
      </button>
    </div>

    <!-- 2. options -->
    <div v-else-if="step === 'options'" class="form">
      <p v-if="busy" class="waiting" role="status"><span class="spin" /> 正在准备授权链接…</p>
      <template v-else>
      <template v-if="method === 'login'">
        <Field v-if="provider === 'workbuddy'" label="账号区域" hint="中国区使用国内账号；国际区使用 Google / GitHub 登录。">
          <Segmented
            v-model="realm"
            :options="[
              { value: 'cn', label: '中国区' },
              { value: 'global', label: '国际区' },
            ]"
            size="sm"
          />
        </Field>
        <Field v-if="provider === 'zhipu'" label="站点">
          <Segmented
            v-model="site"
            :options="[
              { value: 'bigmodel', label: 'BigModel 中国站' },
              { value: 'zai', label: 'Z.ai 国际站' },
            ]"
            size="sm"
          />
        </Field>
        <Field v-if="provider === 'opendesign'" label="工作区（可选）" hint="留空使用默认工作区；如需固定到指定团队或个人工作区，填写工作区 ID 或名称。">
          <TextInput v-model="workspace" placeholder="留空则使用默认工作区" />
        </Field>
        <template v-if="provider === 'qoder'">
          <Field v-if="qoderMethod === 'device'" label="账号区域">
            <Segmented
              v-model="realm"
              :options="[
                { value: 'global', label: '国际区' },
                { value: 'cn', label: '中国区' },
              ]"
              size="sm"
            />
          </Field>
        </template>
      </template>
      <Field v-if="method === 'login'" label="本次新增使用的代理" hint="仅影响服务端请求。授权成功后会保存为账号代理。">
        <Select v-model="proxyTarget" :options="proxyOptions" @click="loadProxies" />
      </Field>
      <Disclosure v-if="hasAdvancedOptions" title="高级选项（更多方式）">
        <div class="form">
          <Field v-if="provider === 'qoder'" label="登录方式" hint="国际区（qoder.com）支持 Google / GitHub / 邮箱，可用浏览器授权或 PAT；中国区（qoder.cn）仅支持浏览器授权。">
            <Segmented
              v-model="qoderMethod"
              :options="[
                { value: 'device', label: '浏览器授权' },
                { value: 'pat', label: 'PAT（仅国际区）' },
              ]"
              size="sm"
            />
          </Field>
          <button v-if="provider === 'openai'" type="button" class="link" @click="emit('import')"><FileUp /> 批量导入账号文件</button>
        </div>
      </Disclosure>
      </template>
    </div>

    <!-- 2b. direct credentials -->
    <div v-else-if="step === 'manual'" class="form">
      <template v-if="method === 'json'">
        <Field label="账号 JSON" :hint="JSON_HINT[provider]" :error="openDesignJsonError">
          <TextArea v-model="json" :rows="7" mono placeholder='{"email": "...", "access_token": "...", "refresh_token": "..."}' />
        </Field>
      </template>
      <template v-else-if="method === 'refreshToken'">
        <Field label="Refresh Token" required>
          <TextArea v-model="refreshToken" :rows="3" mono placeholder="粘贴 refresh token" />
        </Field>
        <Field label="邮箱（可选）" hint="帮助识别账号；不填会从令牌里自动解析。">
          <TextInput v-model="emailHint" type="email" placeholder="name@example.com" />
        </Field>
      </template>
      <template v-else>
        <Field label="邮箱" required><TextInput v-model="manual.email" type="email" placeholder="name@example.com" /></Field>
        <Field label="Access Token" required><TextInput v-model="manual.accessToken" type="password" mono /></Field>
        <Field label="Refresh Token" required><TextInput v-model="manual.refreshToken" type="password" mono /></Field>
        <Field label="显示名称（可选）"><TextInput v-model="manual.displayName" placeholder="默认使用邮箱" /></Field>
      </template>
      <button v-if="provider === 'openai'" type="button" class="link import-link" @click="emit('import')"><FileUp /> 批量导入账号文件（CPA / Sub2API / auth.json）</button>
    </div>

    <!-- Browser or device authorization -->
    <div v-else-if="step === 'flow'" class="form">
      <div v-if="flowError" class="alert" role="alert">
        <TriangleAlert /><div><strong>这次没有完成授权</strong><p>{{ flowError }}</p></div>
      </div>
      <p v-else-if="saving" class="waiting" role="status"><span class="spin" /> 已完成授权，正在自动保存</p>

      <!-- Qoder device profile draft -->
      <Disclosure v-else-if="flow && qoderPreparing" title="高级选项（代理与网络）" :summary="qoderMethod === 'pat' && !relogin ? '请填写 PAT 并确认设备' : '可查看或更换设备档案'">
        <div class="box">
          <p class="bt">设备档案草稿</p>
          <p class="small faint">仅在本地生成，尚未登录。保存账号后会长期绑定这个设备档案，重新授权时沿用。</p>
          <dl class="kv">
            <dt>档案 ID</dt><dd class="mono">{{ pick(preview, 'profileId') || '—' }}</dd>
            <dt>平台</dt><dd>{{ pick(preview, 'platformLabel') || '—' }}</dd>
            <dt>型号</dt><dd>{{ hardware.manufacturer || '' }} {{ hardware.model || '' }}</dd>
            <dt>系统</dt><dd>{{ hardware.system || '—' }}</dd>
            <dt>内存 / 磁盘</dt><dd>{{ gb(pick(hardware, 'memoryBytes')) }} / {{ gb(pick(hardware, 'storageBytes')) }}</dd>
            <dt>代理</dt><dd>{{ pick(preview, 'proxy') === 'direct' ? '直连' : pick(preview, 'proxy') || '继承现有规则' }}</dd>
          </dl>
          <p v-if="pick(preview, 'migration')" class="small c-orange">旧档案需要修正；确认并重新授权成功后保存，机器 ID 与身份字段保持不变。</p>
          <div v-if="pick(preview, 'canRegenerate')" class="row">
            <Select v-model="platform" :options="platformOptions" width="220px" />
            <Btn size="sm" :loading="busy" @click="regenerate"><RefreshCw /> 重新生成</Btn>
          </div>
        </div>
        <Field v-if="qoderMethod === 'pat' && !relogin" label="PAT" hint="以 pt- 开头，在 qoder.com/account/integrations 创建。" required>
          <TextInput v-model="pat" type="password" mono placeholder="pt-..." />
        </Field>
        <p class="note">{{ flow.instruction }}</p>
      </Disclosure>

      <template v-else-if="flow">
        <div v-if="flow && flow.authUrl && !choices.length" class="auth-card">
          <div class="auth-actions">
            <a :href="flow.authUrl" target="_blank" rel="noopener noreferrer" class="open" data-glass-host>
              <LiquidGlassLayer material="tinted" :pull="true" />
              <ExternalLink /> <span>去授权</span>
            </a>
            <div class="auth-meta">
              <span class="exp">{{ expiresIn }}</span>
              <button
                v-if="!isDeviceFlow"
                type="button"
                class="regen-btn"
                :data-glass-host="!busy ? '' : undefined"
                :disabled="busy"
                @click="startFlow"
              >
                <LiquidGlassLayer v-if="!busy" material="clear" surface="hybrid" :pull="false" :disabled="busy" />
                <RefreshCw /> <span>重新生成</span>
              </button>
            </div>
          </div>
          <div v-if="pick(preview, 'userCode')" class="copy-link">
            <CopyText :text="String(pick(preview, 'userCode'))" :display="`授权码：${String(pick(preview, 'userCode'))}`" mono />
          </div>
          <div class="copy-link">
            <span class="copy-label">授权链接（可复制后在其他浏览器打开）</span>
            <div class="url"><CopyText :text="flow.authUrl" /></div>
          </div>
        </div>
        <div v-if="pasteMode === 'code'" class="paste-field">
          <Field label="粘贴授权码或回调网址" hint="授权后复制页面显示的授权码，或跳转后的完整网址。">
            <TextArea v-model="pasted" :rows="2" mono placeholder="粘贴授权码或完整回调网址" />
          </Field>
        </div>
        <!-- Loopback callbacks cannot reach a remote gateway. Keep manual completion directly visible. -->
        <div v-else-if="pasteMode === 'url'" class="paste-field">
          <Field label="粘贴浏览器返回的回调网址" hint="手机端或远程访问授权后，复制地址栏完整网址贴到这里（页面打不开也能继续）。">
            <TextArea v-model="pasted" :rows="2" mono aria-label="完整回调网址" :placeholder="redirect ? redirect + '?code=…&state=…' : 'http://localhost/...'" />
          </Field>
        </div>
        <Field v-if="flow && flow.authUrl && !choices.length && !relogin && !qoderPreparing" label="本次新增使用的代理" hint="切换后会重新生成绑定该代理的授权链接。">
          <Select
            v-model="proxyTarget"
            aria-label="本次新增使用的代理"
            :options="proxyOptions"
            :disabled="busy"
            @click="loadProxies"
            @update:model-value="onFlowProxyChange"
          />
        </Field>

        <!-- device flows -->
        <template v-if="isDeviceFlow">
          <div v-if="choices.length" class="box">
            <p class="bt">选择组织 / 项目</p>
            <p class="small faint">席位和订阅状态会在选择后单独核验。</p>
            <button v-for="c in choices" :key="String(pick(c, 'projectId'))" type="button" class="choice" :disabled="busy" @click="selectProject(c)">
              <span class="truncate">{{ pick(c, 'organizationName') || pick(c, 'organizationId') }} · {{ pick(c, 'projectName') || pick(c, 'projectId') }}</span>
              <span class="faint small">{{ pick(c, 'planScope') === 'team' ? '团队' : '个人' }}</span>
            </button>
          </div>
          <p v-else-if="!flowError" class="waiting">
            <span class="spin" /> {{ POLL_TEXT[poll?.status || 'pending'] }}
          </p>
        </template>
      </template>
      <p v-else-if="busy" class="waiting"><span class="spin" /> 正在准备授权链接…</p>
    </div>

    <!-- Saved -->
    <div v-else-if="step === 'done' && result" class="done">
      <CircleCheck class="ok" />
      <p class="dt">{{ relogin ? '账号已重新登录' : result.status === 'replaced' ? '账号已覆盖更新' : '账号已添加' }}</p>
      <p class="mono small faint">{{ result.accountId }}</p>
      <p class="small faint">{{ relogin || result.status === 'replaced' ? '凭据已更新，统计、顺序和设置保留；模型目录和额度会在后台同步。' : '模型目录和额度会在后台同步。新账号排在调度顺序的末尾。' }}</p>
    </div>

    <template #footer>
      <template v-if="step === 'pick'">
        <Btn variant="ghost" @click="close">取消</Btn>
      </template>
      <template v-else-if="step === 'options'">
        <Btn variant="ghost" @click="backToPick"><ArrowLeft /> 上一步</Btn>
        <Btn variant="primary" :loading="busy" @click="next">
          <template v-if="method === 'login'"><LogIn /> 去授权</template>
          <template v-else>下一步</template>
        </Btn>
      </template>
      <template v-else-if="step === 'manual'">
        <Btn variant="ghost" :disabled="busy" @click="backToPick"><ArrowLeft /> 换平台</Btn>
        <Btn variant="primary" class="primary-action" :loading="busy" :disabled="!manualValid" @click="createDirect()"><KeyRound /> 保存账号</Btn>
      </template>
      <template v-else-if="step === 'flow'">
        <Btn v-if="!relogin && needsRegionStep" variant="ghost" :disabled="busy" @click="back"><ArrowLeft /> 返回设置</Btn>
        <Btn v-else-if="!relogin" variant="ghost" :disabled="busy" @click="backToPick"><ArrowLeft /> 换平台</Btn>
        <Btn v-else variant="ghost" :disabled="busy" @click="close">取消</Btn>
        <Btn v-if="flowError" variant="primary" class="primary-action" :loading="busy" @click="startFlow"><RefreshCw /> 重新生成授权链接</Btn>
        <Btn v-else-if="qoderPreparing" variant="primary" class="primary-action" :loading="busy" :disabled="qoderMethod === 'pat' && !relogin && pat.trim().length < 4" @click="confirmDevice">去授权</Btn>
        <Btn v-else-if="!saving && pasteMode !== 'none' && flow" variant="primary" class="primary-action" :loading="busy" :disabled="!pasted.trim()" @click="submitPasted">完成授权</Btn>
        <Btn v-else-if="provider === 'cursor' && flow" variant="primary" class="primary-action" :loading="busy" @click="complete({ completed: true })">我已登录</Btn>
      </template>
      <template v-else>
        <Btn @click="close">关闭</Btn>
        <Btn variant="primary" @click="openResult">查看账号</Btn>
      </template>
    </template>
  </Modal>
</template>

<style scoped>
.providers {
  display: grid;
  grid-template-columns: repeat(2, minmax(0, 1fr));
  gap: 10px;
  padding: 4px 0;
}
.prov {
  display: grid;
  grid-template-columns: 40px minmax(0, 1fr);
  grid-template-rows: auto auto;
  column-gap: 12px;
  align-items: center;
  padding: 12px;
  border-radius: var(--radius-md);
  background: var(--glass-bg);
  border: 1px solid var(--glass-border);
  box-shadow: var(--glass-specular), var(--shadow-sm);
  backdrop-filter: var(--glass-blur);
  -webkit-backdrop-filter: var(--glass-blur);
  text-align: left;
  min-height: 68px;
  transition: transform 180ms var(--ease-spring), background 180ms var(--ease-out), border-color 180ms var(--ease-out);
}
.prov:hover {
  background: var(--surface-hover);
  border-color: var(--accent-line);
  transform: translateY(-1px);
}
.prov:focus-visible,
.choice:focus-visible,
.link:focus-visible {
  outline: 2px solid var(--accent);
  outline-offset: 2px;
}
.prov:active { transform: scale(.985); }
.prov-disabled .ph { color: var(--text); text-decoration: underline; }
.prov > :first-child {
  grid-row: 1 / 3;
}
.pl {
  font-size: 13px;
  font-weight: 600;
}
.ph {
  font-size: 11px;
  color: var(--text-3);
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
}
.form {
  display: flex;
  flex-direction: column;
  gap: 14px;
  min-width: 0;
}
.form > :deep(.disclosure) { margin-top: 2px; }
.form :deep(.disclosure .trigger) { min-height: 48px; padding: 10px 12px; }
.form :deep(.disclosure .content) { padding: 12px 14px 14px; }
.bt { margin: 0; font-size: 13px; line-height: 1.3; font-weight: 650; }
.flow-steps,
.sheet-steps {
  display: flex;
  align-items: center;
  gap: 6px;
  margin: 0 0 14px;
  padding: 8px 10px;
  max-width: 100%;
  overflow-x: auto;
  scrollbar-width: none;
  border: 1px solid var(--glass-border);
  border-radius: var(--radius-md);
  background: var(--glass-bg);
  box-shadow: var(--glass-specular);
}
.flow-steps::-webkit-scrollbar,
.sheet-steps::-webkit-scrollbar {
  display: none;
}
.step {
  display: inline-flex;
  align-items: center;
  gap: 5px;
  min-width: 0;
  color: var(--text-3);
  font-size: 11px;
  white-space: nowrap;
}
.step:not(:last-child)::after {
  content: '';
  width: 14px;
  height: 1px;
  margin-left: 2px;
  background: var(--hairline);
}
.step b {
  display: grid;
  place-items: center;
  width: 20px;
  height: 20px;
  border-radius: 50%;
  background: var(--fill-2);
  font-size: 10px;
  font-weight: 650;
}
.step.active { color: var(--accent); font-weight: 600; }
.step.active b { color: var(--rome-primary-contrast); background: var(--rome-primary-solid); box-shadow: 0 0 0 4px var(--accent-soft); }
.step.complete b { color: var(--text-green); background: color-mix(in srgb, var(--green) 16%, transparent); }
.note {
  font-size: 12px;
  line-height: 1.6;
  color: var(--text-2);
  padding: 9px 11px;
  border-radius: var(--radius-md);
  background: var(--fill-3);
}
.link {
  display: inline-flex;
  align-items: center;
  gap: 5px;
  align-self: flex-start;
  font-size: 12px;
  color: var(--accent);
}
.link svg {
  width: 13px;
  height: 13px;
}
.box {
  display: flex;
  flex-direction: column;
  gap: 8px;
  padding: 12px;
  border-radius: var(--radius-md);
  background: var(--glass-bg);
  border: 1px solid var(--glass-border);
  box-shadow: var(--glass-specular), var(--shadow-sm);
  backdrop-filter: var(--glass-blur);
  -webkit-backdrop-filter: var(--glass-blur);
  min-width: 0;
}
.exp {
  font-weight: 400;
  font-size: 11.5px;
}
.url {
  min-width: 0;
  font-size: 11.5px;
  padding: 6px 8px;
  border-radius: 6px;
  background: var(--fill-3);
  display: flex;
}
.open {
  display: inline-flex;
  align-items: center;
  gap: 5px;
  align-self: flex-start;
  font-size: 12.5px;
  font-weight: 500;
}
.open svg {
  width: 13px;
  height: 13px;
}
.kv {
  display: grid;
  grid-template-columns: auto minmax(0, 1fr);
  gap: 4px 14px;
  margin: 0;
  font-size: 12px;
}
.kv dt {
  color: var(--text-3);
}
.kv dd {
  margin: 0;
  word-break: break-all;
}
.row {
  display: flex;
  flex-wrap: wrap;
  gap: 8px;
  align-items: center;
}
.choice {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 10px;
  min-height: 36px;
  padding: 6px 10px;
  border-radius: var(--radius-sm);
  background: var(--surface);
  border: 1px solid var(--border);
  box-shadow: var(--card-highlight);
  font-size: 12.5px;
  text-align: left;
}
.choice:hover:not(:disabled) {
  background: var(--accent-soft);
  border-color: var(--accent-line);
}
.waiting {
  display: flex;
  align-items: center;
  gap: 8px;
  font-size: 12.5px;
  color: var(--text-2);
}
.spin {
  width: 13px;
  height: 13px;
  flex-shrink: 0;
  border-radius: 50%;
  border: 2px solid var(--accent);
  border-right-color: transparent;
  animation: spin 0.8s linear infinite;
}
.alert {
  display: flex;
  align-items: flex-start;
  gap: 8px;
  padding: 9px 11px;
  border-radius: var(--radius-md);
  font-size: 12.5px;
  line-height: 1.5;
  color: var(--text);
  background: color-mix(in srgb, var(--orange) 14%, transparent);
  border: 1px solid color-mix(in srgb, var(--orange) 30%, var(--glass-border));
}
.alert svg {
  width: 15px;
  height: 15px;
  flex-shrink: 0;
  margin-top: 2px;
  color: var(--orange);
}
.small {
  font-size: 11.5px;
}
.done {
  display: flex;
  flex-direction: column;
  align-items: center;
  gap: 6px;
  padding: 18px 0 8px;
  text-align: center;
  word-break: break-all;
}
.ok {
  width: 34px;
  height: 34px;
  color: var(--green);
}
.dt {
  font-size: 15px;
  font-weight: 650;
}
@media (max-width: 480px) {
  .providers {
    grid-template-columns: minmax(0, 1fr);
  }
  .flow-steps,
  .sheet-steps {
    margin-inline: -2px;
    padding-inline: 7px;
  }
  .kv {
    grid-template-columns: minmax(68px, auto) minmax(0, 1fr);
    column-gap: 8px;
  }
}


/* Rome glass alignment: unify provider cards and flow steps without touching auth logic. */
:deep(.faint),
.faint,
.ph { color: var(--text-2); }
:deep(.modal) {
  border-color: color-mix(in srgb, var(--accent) 24%, var(--glass-border));
}
.providers .prov,
.flow-steps,
.sheet-steps,
.box {
  border-color: color-mix(in srgb, var(--accent) 18%, var(--glass-border));
}
.providers .prov:hover,
.choice:hover:not(:disabled) {
  border-color: var(--accent);
  box-shadow: inset 0 0 0 1px var(--accent-line), var(--shadow-sm);
}
.step, .kv dt, .exp { color: var(--text-2); }
.step.active, .link { color: var(--text); }
.flow-steps { justify-content: center; }
.method-tabs {
  display: grid;
  grid-template-columns: repeat(var(--tab-cols, 4), minmax(0, 1fr));
  gap: 6px;
  margin: 0 0 14px;
  padding: 4px;
  border-radius: var(--radius-md);
  background: var(--fill-3);
  border: 1px solid color-mix(in srgb, var(--accent) 18%, var(--glass-border));
}
.method-tab {
  min-height: 36px;
  padding: 6px 8px;
  border-radius: calc(var(--radius-md) - 3px);
  border: 1px solid transparent;
  background: transparent;
  color: var(--text-2);
  font-size: 12.5px;
  font-weight: 500;
  line-height: 1.25;
  text-align: center;
  transition: background 0.18s var(--ease-out), color 0.18s var(--ease-out), border-color 0.18s var(--ease-out);
  touch-action: manipulation;
}
.method-tab:hover:not(:disabled) {
  color: var(--text);
  background: var(--surface-hover);
}
.method-tab.active {
  color: var(--text);
  background: var(--surface-solid);
  border-color: var(--border);
  font-weight: 600;
  box-shadow: 0 1px 3px rgb(15 23 42 / 10%), 0 1px 1px rgb(15 23 42 / 4%);
}
:root[data-theme='dark'] .method-tab.active {
  background: var(--surface-raised);
  border-color: var(--border-strong);
  box-shadow: inset 0 1px 0 rgb(255 255 255 / 10%), 0 1px 3px rgb(0 0 0 / 40%);
}
.method-tab:focus-visible {
  outline: 2px solid var(--accent);
  outline-offset: 2px;
}
.method-tab:disabled {
  opacity: 0.55;
  cursor: not-allowed;
}
.auth-card {
  display: flex;
  flex-direction: column;
  gap: 10px;
  padding: 12px;
  border-radius: var(--radius-md);
  background: var(--glass-bg);
  border: 1px solid color-mix(in srgb, var(--accent) 18%, var(--glass-border));
  box-shadow: var(--glass-specular), var(--shadow-sm);
  min-width: 0;
}
.auth-actions {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 10px;
  flex-wrap: wrap;
}
.auth-meta {
  display: inline-flex;
  align-items: center;
  gap: 10px;
  flex-wrap: wrap;
}
.regen-btn {
  position: relative;
  display: inline-flex;
  align-items: center;
  gap: 5px;
  min-height: 32px;
  padding: 4px 13px;
  border-radius: 999px;
  border: 1px solid rgb(15 23 42 / 9%);
  background: color-mix(in srgb, var(--surface-solid) 70%, transparent);
  color: var(--text);
  font-size: 12px;
  font-weight: 500;
  backdrop-filter: blur(14px) saturate(170%);
  -webkit-backdrop-filter: blur(14px) saturate(170%);
  box-shadow:
    inset 0 1px 1px rgb(255 255 255 / 90%),
    inset 0 -1px 1.5px rgb(255 255 255 / 40%),
    0 4px 14px -4px rgb(15 23 42 / 12%),
    0 1px 2px rgb(15 23 42 / 6%);
  touch-action: manipulation;
  transition: background 0.2s var(--ease-out), box-shadow 0.22s var(--ease-out), transform 0.24s var(--ease-out);
}
.regen-btn > :not(.lg-canvas) {
  position: relative;
  z-index: 1;
}
.regen-btn:hover:not(:disabled):not([data-glass-ready]) {
  background: color-mix(in srgb, var(--surface-solid) 86%, transparent);
  transform: scale(1.02);
}
.regen-btn:active:not(:disabled):not([data-glass-ready]) {
  transform: scale(0.965);
}
:root[data-theme='dark'] .regen-btn {
  border-color: rgb(255 255 255 / 12%);
  background: color-mix(in srgb, var(--surface-raised) 66%, transparent);
  box-shadow: inset 0 1px 1px rgb(255 255 255 / 22%), 0 6px 16px -4px rgb(0 0 0 / 45%);
}
.regen-btn:disabled {
  opacity: 0.55;
  cursor: not-allowed;
}
.regen-btn svg {
  width: 12px;
  height: 12px;
}
.copy-link { display: flex; flex-direction: column; gap: 5px; min-width: 0; }
.copy-label { font-size: 11.5px; color: var(--text-2); }
.copy-link .url {
  width: 100%;
  padding: 4px 6px;
}
.copy-link .url :deep(.ct) {
  width: 100%;
  justify-content: space-between;
  gap: 8px;
}
.copy-link .url :deep(.t) {
  flex: 1;
  min-width: 0;
}
.open {
  position: relative;
  padding: 10px 22px;
  font-weight: 600;
  border-radius: 999px;
  text-decoration: none;
  color: var(--rome-primary-contrast);
  border: 1px solid color-mix(in srgb, var(--rome-primary-solid) 24%, transparent);
  background: color-mix(in srgb, var(--rome-primary-solid) 92%, transparent);
  backdrop-filter: blur(14px) saturate(165%);
  -webkit-backdrop-filter: blur(14px) saturate(165%);
  box-shadow:
    inset 0 1px 1.5px rgb(255 255 255 / 42%),
    inset 0 -1px 2px rgb(255 255 255 / 16%),
    0 8px 22px -8px color-mix(in srgb, var(--rome-primary-solid) 52%, transparent),
    0 2px 6px -1px rgb(15 23 42 / 10%);
  touch-action: manipulation;
  transition: background 0.22s var(--ease-out), box-shadow 0.24s var(--ease-out), transform 0.28s var(--ease-out);
}
.open::before {
  content: '';
  position: absolute;
  inset: -1px;
  border-radius: inherit;
  padding: 1px;
  background: linear-gradient(
    135deg,
    rgb(255 255 255 / 68%) 0%,
    rgb(255 255 255 / 14%) 35%,
    rgb(255 255 255 / 6%) 58%,
    rgb(255 255 255 / 48%) 100%
  );
  -webkit-mask: linear-gradient(#000 0 0) content-box, linear-gradient(#000 0 0);
  -webkit-mask-composite: xor;
  mask: linear-gradient(#000 0 0) content-box, linear-gradient(#000 0 0);
  mask-composite: exclude;
  pointer-events: none;
}
.open > :not(.lg-canvas) {
  position: relative;
  z-index: 1;
}
.open:hover:not([data-glass-ready]) {
  background: color-mix(in srgb, var(--rome-primary-hover) 95%, transparent);
  transform: scale(1.02);
  box-shadow:
    inset 0 1px 2px rgb(255 255 255 / 52%),
    inset 0 -1px 2px rgb(255 255 255 / 20%),
    0 12px 28px -8px color-mix(in srgb, var(--rome-primary-solid) 60%, transparent),
    0 3px 8px -2px rgb(15 23 42 / 12%);
}
.open:active:not([data-glass-ready]) {
  transform: scale(0.965);
}
.open:focus-visible { outline: 2px solid var(--accent); outline-offset: 3px; }
.paste-field {
  min-width: 0;
}
.import-link {
  padding: 6px 2px;
  font-weight: 500;
  color: var(--accent);
}
.form > *, .alert > div { min-width: 0; overflow-wrap: anywhere; }

@media (max-width: 560px) {
  .flow-steps.compact {
    margin-bottom: 10px;
    padding: 6px 8px;
  }
  .method-tabs {
    grid-template-columns: repeat(2, minmax(0, 1fr));
    margin-bottom: 12px;
  }
  .method-tab {
    min-height: 40px;
    font-size: 13px;
  }
  .auth-card {
    padding: 11px;
    gap: 9px;
  }
  .auth-actions {
    flex-direction: column;
    align-items: stretch;
    gap: 8px;
  }
  .open {
    width: 100%;
    justify-content: center;
    min-height: 44px;
    font-size: 14px;
  }
  .auth-meta {
    justify-content: space-between;
    width: 100%;
  }
  .regen-btn {
    min-height: 34px;
    padding: 4px 12px;
  }
  .copy-link .url :deep(.b) {
    width: 36px;
    height: 36px;
  }
  .copy-link .url :deep(.b svg) {
    width: 15px;
    height: 15px;
  }
  .paste-field :deep(.area) {
    min-height: 82px;
  }
  .providers .prov {
    padding: 10px 12px;
    min-height: 60px;
  }
  .primary-action {
    flex: 1 1 auto;
  }
}

/* Snow's white canvas needs a firmer edge around each platform choice. */
:root[data-theme='light'][data-palette='snow'] .providers .prov {
  border-color: color-mix(in srgb, var(--text) 18%, var(--glass-border));
  box-shadow: inset 0 1px 0 rgb(255 255 255 / 96%), 0 1px 0 rgb(15 23 42 / 5%), var(--shadow-sm);
}
:root[data-theme='light'][data-palette='snow'] .providers .prov:hover,
:root[data-theme='light'][data-palette='snow'] .providers .prov:focus-visible {
  border-color: color-mix(in srgb, var(--accent) 58%, var(--text) 18%);
  box-shadow: inset 0 0 0 1px color-mix(in srgb, var(--accent) 22%, transparent), 0 2px 0 rgb(15 23 42 / 6%), var(--shadow-sm);
}
</style>
