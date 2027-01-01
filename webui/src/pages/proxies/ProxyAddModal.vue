<script setup lang="ts">
import { computed, nextTick, ref, watch } from 'vue'
import { CircleCheck, CircleX, LoaderCircle } from '@lucide/vue'
import { api } from '@/api/client'
import type { Operation } from '@/api/operations'
import { toast } from '@/stores/ui'
import { confirmAction } from '@/stores/dialogs'
import { errorDetail, errorTitle } from '@/utils/errors'
import Btn from '@/components/ui/Btn.vue'
import Disclosure from '@/components/ui/Disclosure.vue'
import Field from '@/components/ui/Field.vue'
import Modal from '@/components/ui/Modal.vue'
import NumberInput from '@/components/ui/NumberInput.vue'
import Segmented from '@/components/ui/Segmented.vue'
import Select from '@/components/ui/Select.vue'
import Switch from '@/components/ui/Switch.vue'
import TextArea from '@/components/ui/TextArea.vue'
import TextInput from '@/components/ui/TextInput.vue'
import { runOperation } from '@/pages/channels/meta'
import { nameError, notifyProxiesChanged, parseProxyLine, type ProbeOutcome, type ProbeItem, type Proxy } from './meta'

// Two ways to add proxies: a field-by-field form, or pasting ss:// / socks5:// links (one per
// line, previewed live with editable names).

const props = defineProps<{ open: boolean; taken: string[] }>()
const emit = defineEmits<{ close: [] }>()

type Mode = 'form' | 'paste'
const mode = ref<Mode>('paste')
const testAfter = ref(true)
const running = ref(false)
const added = ref<string[]>([])

// ---- form ----
const CIPHERS = ['2022-blake3-aes-128-gcm', '2022-blake3-aes-256-gcm', '2022-blake3-chacha20-poly1305', 'chacha20-ietf-poly1305', 'aes-128-gcm', 'aes-256-gcm']
const f = ref({ type: 'ss' as 'ss' | 'socks5', name: '', server: '', port: null as number | null, cipher: CIPHERS[0], password: '', username: '' })
const formTouched = ref(false)
const formResult = ref<{ ok: boolean; text: string } | null>(null)
const advancedOpen = ref(true)
const pasteTouched = ref(false)

// ---- paste ----
interface Row {
  url: string
  name: string
  parseError: string
  status: 'idle' | 'saving' | 'ok' | 'fail'
  message: string
}
const text = ref('')
const rows = ref<Row[]>([])

watch(
  () => props.open,
  (o) => {
    if (!o) return
    mode.value = 'paste'
    f.value = { type: 'ss', name: '', server: '', port: null, cipher: CIPHERS[0], password: '', username: '' }
    formTouched.value = false
    formResult.value = null
    advancedOpen.value = true
    text.value = ''
    rows.value = []
    running.value = false
    added.value = []
    testAfter.value = true
    pasteTouched.value = false
  },
)

const taken = computed(() => [...props.taken, ...added.value])

const hostError = computed(() => {
  const h = f.value.server.trim()
  if (!h) return '请填写服务器地址'
  if (/[\s/@?#[\]]/.test(h)) return '只填主机名或 IP，不要带协议、路径或端口'
  if (h.includes(':')) {
    const colonCount = h.match(/:/g)?.length ?? 0
    if (colonCount < 2 || !/^[0-9a-fA-F:]+(?:\.[0-9a-fA-F.]+)?$/.test(h)) {
      return '只填主机名或 IP，不要带协议、路径或端口'
    }
  }
  return ''
})
const formErrors = computed(() => ({
  name: nameError(f.value.name, taken.value),
  server: hostError.value,
  port: f.value.port == null || f.value.port < 1 || f.value.port > 65535 ? '端口范围 1～65535' : '',
  password: f.value.type === 'ss' && !f.value.password ? '请填写密码' : '',
  username: f.value.type === 'socks5' && f.value.password && !f.value.username.trim() ? '填写密码时必须同时填写用户名' : '',
}))
const formInvalid = computed(() => Object.values(formErrors.value).some(Boolean))
const formUrl = computed(() => {
  const host = f.value.server.trim().includes(':') ? `[${f.value.server.trim()}]` : f.value.server.trim()
  const hp = `${host}:${f.value.port}`
  if (f.value.type === 'ss') return `ss://${encodeURIComponent(f.value.cipher)}:${encodeURIComponent(f.value.password)}@${hp}`
  const user = f.value.username.trim()
  const auth = user ? `${encodeURIComponent(user)}${f.value.password ? `:${encodeURIComponent(f.value.password)}` : ''}@` : ''
  return `socks5://${auth}${hp}`
})

async function createOne(name: string, url: string): Promise<{ ok: boolean; text: string }> {
  try {
    const res = await api.post<Proxy>('/proxies', { name, url })
    added.value.push(name)
    if (!testAfter.value) return { ok: true, text: `已添加 ${name}` }
    const out = await runOperation<ProbeOutcome>(() => api.post<Operation>(`/proxies/${encodeURIComponent(res.data.proxyId)}/actions/test`))
    const item = (out.result?.results as ProbeItem | undefined) || null
    return out.ok && item?.ok
      ? { ok: true, text: `已添加 ${name} · 出口 IP ${item.ip || '未知'} · 延迟 ${item.latencyMilliseconds ?? '—'}ms` }
      : { ok: true, text: `已添加 ${name}，但测试未通过${item?.error?.message ? `：${item.error.message}` : out.error ? `：${out.error}` : ''}` }
  } catch (err) {
    return { ok: false, text: [errorTitle(err), errorDetail(err)].filter(Boolean).join('：') }
  }
}

function focusFirstError(): void {
  void nextTick(() => {
    const target = document.querySelector<HTMLElement>('.modal .invalid')
    const input = target?.matches('input, textarea, select') ? target : target?.querySelector<HTMLElement>('input, textarea, select')
    if (!input) return
    input.scrollIntoView({ block: 'center', behavior: 'smooth' })
    input.focus({ preventScroll: true })
  })
}

async function requestClose(): Promise<void> {
  if (running.value) return
  const draft = Boolean(
    text.value.trim() ||
      pending.value.length ||
      f.value.name.trim() ||
      f.value.server.trim() ||
      f.value.port ||
      f.value.password ||
      f.value.username.trim(),
  )
  if (draft) {
    const ok = await confirmAction({
      title: '放弃未提交的代理？',
      detail: '当前内容还没有提交，关闭后会清空。',
      confirmText: '放弃并关闭',
      cancelText: '继续编辑',
    })
    if (!ok) return
  }
  emit('close')
}

async function submitForm(): Promise<void> {
  formTouched.value = true
  if (formInvalid.value) {
    if (formErrors.value.password || formErrors.value.username) advancedOpen.value = true
    focusFirstError()
    return
  }
  running.value = true
  formResult.value = null
  const r = await createOne(f.value.name.trim(), formUrl.value)
  running.value = false
  formResult.value = r
  if (r.ok) {
    notifyProxiesChanged()
    toast('代理已添加', 'success')
    // Ready for the next one; keep type and cipher.
    f.value = { ...f.value, name: '', server: '', port: null, password: '', username: '' }
    formTouched.value = false
  }
}

// Paste mode: parse as you type, keeping names the user already edited.
watch(text, (t) => {
  pasteTouched.value = true
  const prev = Object.fromEntries(rows.value.map((r) => [r.url, r]))
  const used = [...taken.value]
  rows.value = t
    .split('\n')
    .map((l) => l.trim())
    .filter(Boolean)
    .map((l) => {
      const p = parseProxyLine(l, used)
      const old = prev[p.url]
      const name = old && old.status !== 'ok' ? old.name : p.name
      used.push(name)
      return old && old.status === 'ok' ? old : { url: p.url, name, parseError: p.error, status: 'idle' as const, message: '' }
    })
})
function rowError(r: Row, i: number): string {
  const detail = pasteUrlError(r.url)
  if (detail) return `第 ${i + 1} 行：${detail}`
  if (r.parseError) return `第 ${i + 1} 行：${r.parseError}`
  const others = [...props.taken, ...rows.value.filter((_, j) => j !== i).map((x) => x.name.trim())]
  const name = nameError(r.name, others)
  return name ? `第 ${i + 1} 行：${name}` : ''
}
const pending = computed(() => rows.value.filter((r) => r.status !== 'ok'))
const pasteInvalid = computed(() => rows.value.some((r, i) => r.status !== 'ok' && rowError(r, i)))

function decodeBase64(value: string): string | null {
  try {
    const normalized = value.replace(/-/g, '+').replace(/_/g, '/')
    return atob(normalized + '='.repeat((4 - (normalized.length % 4)) % 4))
  } catch {
    return null
  }
}

function hostPortError(hostPort: string): string {
  const value = hostPort.trim()
  if (!value) return '缺少主机和端口，请写成 host:port'
  const match = value.match(/^\[([^\]]+)\]:(\d+)$/) || value.match(/^([^:?#/]+):(\d+)$/)
  if (!match || !match[1]) return '缺少主机或端口，请写成 host:port（IPv6 请使用 [::1]:port）'
  const port = Number(match[2])
  if (!Number.isInteger(port) || port < 1 || port > 65535) return '端口必须是 1～65535 的数字'
  return ''
}

function pasteUrlError(value: string): string {
  const raw = value.trim()
  const scheme = raw.match(/^([^:]+):\/\//)?.[1]?.toLowerCase()
  if (!scheme) return '缺少协议，请使用 ss://、socks5:// 或 socks5h:// 地址'
  if (!['ss', 'socks5', 'socks5h'].includes(scheme)) return '协议不受支持，仅支持 ss://、socks5:// 和 socks5h://'
  const withoutFragment = raw.split('#', 1)[0] || ''
  if (scheme !== 'ss') {
    try {
      const parsed = new URL(withoutFragment)
      return hostPortError(`${parsed.hostname}${parsed.port ? `:${parsed.port}` : ''}`)
    } catch {
      return 'SOCKS5 地址格式异常，请写成 [用户名:密码@]host:port'
    }
  }
  let body = withoutFragment.slice(withoutFragment.indexOf('://') + 3)
  if (body.includes('?')) body = body.split('?', 1)[0] || ''
  let userinfo = ''
  let hostPort = ''
  const at = body.lastIndexOf('@')
  if (at >= 0) {
    userinfo = body.slice(0, at)
    hostPort = body.slice(at + 1)
  } else {
    const decoded = decodeBase64(body)
    if (!decoded || !decoded.includes('@')) return 'SS 认证/Base64 格式异常，请使用 method:密码@主机:端口或有效 Base64'
    const split = decoded.lastIndexOf('@')
    userinfo = decoded.slice(0, split)
    hostPort = decoded.slice(split + 1)
  }
  let auth = ''
  try { auth = decodeURIComponent(userinfo) } catch { return 'SS 认证/Base64 格式异常，认证信息无法解码' }
  const decodedAuth = decodeBase64(userinfo)
  const normalizedAuth = decodedAuth && decodedAuth.includes(':') ? decodedAuth : auth
  if (!normalizedAuth.includes(':') || !normalizedAuth.split(':', 1)[0]) return 'SS 认证/Base64 格式异常，需要 method:密码'
  return hostPortError(hostPort)
}

async function submitPaste(): Promise<void> {
  if (running.value) return
  if (pasteInvalid.value) {
    focusFirstError()
    return
  }
  if (!pending.value.length) return
  running.value = true
  let okCount = 0
  for (const r of rows.value) {
    if (r.status === 'ok') continue
    r.status = 'saving'
    r.message = ''
    const out = await createOne(r.name.trim(), r.url)
    r.status = out.ok ? 'ok' : 'fail'
    r.message = out.text
    if (out.ok) okCount++
  }
  running.value = false
  if (okCount) {
    notifyProxiesChanged()
    toast(`已添加 ${okCount} 个代理`, 'success')
  }
}
</script>

<template>
  <Modal :open="open" title="添加代理" width="lg" :dismissible="!running" @close="requestClose">
    <div class="mode">
      <Segmented
        v-model="mode"
        :options="[
          { value: 'form', label: '手动逐项填写' },
          { value: 'paste', label: '粘贴代理链接（推荐）' },
        ]"
      />
    </div>

    <template v-if="mode === 'form'">
      <div class="form">
        <Field label="地址" required :error="formTouched || f.server ? formErrors.server : ''">
          <TextInput v-model="f.server" mono placeholder="1.2.3.4 或 proxy.example.com" :invalid="Boolean((formTouched || f.server) && formErrors.server)" />
        </Field>
        <Field label="端口" required :error="formTouched ? formErrors.port : ''">
          <NumberInput v-model="f.port" :min="1" :max="65535" integer width="100%" placeholder="8388" :class="{ invalid: formTouched && formErrors.port }" />
        </Field>
        <Field label="协议">
          <Segmented
            v-model="f.type"
            size="sm"
            :options="[
              { value: 'ss', label: 'Shadowsocks' },
              { value: 'socks5', label: 'SOCKS5' },
            ]"
          />
        </Field>
        <Field label="名称" required hint="小写字母、数字、- 和 _" :error="formTouched || f.name ? formErrors.name : ''">
          <TextInput v-model="f.name" mono placeholder="例如：us-west" :invalid="Boolean((formTouched || f.name) && formErrors.name)" />
        </Field>
      </div>
      <Disclosure title="认证与高级选项（可选）" summary="密码、用户名与添加后测试" :open="advancedOpen" @update:open="advancedOpen = $event">
        <div class="advanced">
          <template v-if="f.type === 'ss'">
            <Field label="加密方式">
              <Select v-model="f.cipher" :options="CIPHERS.map((c) => ({ value: c, label: c }))" />
            </Field>
            <Field label="密码" required :error="formTouched ? formErrors.password : ''">
              <TextInput v-model="f.password" type="password" mono :invalid="Boolean(formTouched && formErrors.password)" />
            </Field>
          </template>
          <template v-else>
            <Field label="用户名" hint="不需要认证时留空" :error="formTouched ? formErrors.username : ''">
              <TextInput v-model="f.username" mono :invalid="Boolean(formTouched && formErrors.username)" />
            </Field>
            <Field label="密码">
              <TextInput v-model="f.password" type="password" mono />
            </Field>
          </template>
          <label class="test"><Switch v-model="testAfter" label="添加后测试" /> 添加后立即测试连通性</label>
        </div>
      </Disclosure>
      <p v-if="formResult" class="result" role="status" aria-live="polite" :class="formResult.ok ? 'ok' : 'fail'">{{ formResult.text }}</p>
    </template>

    <template v-else>
      <TextArea v-model="text" :rows="6" mono :invalid="pasteTouched && pasteInvalid" placeholder="ss://method:password@host:port#名称&#10;ss://base64@host:port#名称&#10;socks5://user:pass@host:port#名称" />
      <div class="help">
        <ul>
          <li><span class="mono">ss://method:password@host:port#名称</span> 或 <span class="mono">ss://&lt;base64&gt;@host:port#名称</span>（Shadowsocks 2022 或 AEAD，不支持 SIP003 插件）</li>
          <li><span class="mono">socks5://[用户名:密码@]host:port#名称</span> 或 <span class="mono">socks5h://[用户名:密码@]host:port#名称</span></li>
        </ul>
        <p># 后面的名称可选，没有时会自动起名，下面可以直接修改。</p>
      </div>
      <div v-if="rows.length" class="preview">
        <p class="pt">将添加 {{ pending.length }} 个</p>
        <ul class="rows">
          <li v-for="(r, i) in rows" :key="r.url + i" :class="r.status">
            <span class="st">
              <LoaderCircle v-if="r.status === 'saving'" class="spin" />
              <CircleCheck v-else-if="r.status === 'ok'" />
              <CircleX v-else-if="r.status === 'fail' || rowError(r, i)" class="bad" />
              <span v-else class="n mono">{{ i + 1 }}</span>
            </span>
            <div class="main">
              <div class="line">
                <input v-model="r.name" class="ctl mono name" :class="{ invalid: r.status !== 'ok' && rowError(r, i) }" :disabled="r.status === 'ok' || running" placeholder="名称" />
                <span class="url mono" :title="r.url">{{ r.url.replace(/:\/\/[^@]*@/, '://***@') }}</span>
              </div>
              <p v-if="r.status !== 'ok' && rowError(r, i)" class="msg err" role="alert">{{ rowError(r, i) }}</p>
              <p v-if="r.message" class="msg" :class="{ err: r.status === 'fail' }" :role="r.status === 'fail' ? 'alert' : 'status'">{{ r.message }}</p>
            </div>
          </li>
        </ul>
      </div>
    </template>
    <Disclosure v-if="mode === 'paste'" title="认证与高级选项（可选）" summary="添加后测试">
      <label class="test"><Switch v-model="testAfter" label="添加后测试" /> 添加后立即测试连通性</label>
    </Disclosure>

    <template #footer>
      <span class="grow" />
      <Btn variant="ghost" :disabled="running" @click="requestClose">{{ added.length ? '完成' : '取消' }}</Btn>
      <Btn v-if="mode === 'form'" variant="primary" :loading="running" @click="submitForm">添加代理</Btn>
      <Btn v-else variant="primary" :loading="running" :disabled="running || !pending.length" @click="submitPaste">添加 {{ pending.length }} 个</Btn>
    </template>
  </Modal>
</template>

<style scoped>
.help {
  margin-top: 10px;
  font-size: 12px;
  line-height: 1.6;
  color: var(--text-3);
}
.help ul {
  margin: 2px 0;
  padding-left: 18px;
}
.help .mono {
  word-break: break-all;
}
.rows {
  list-style: none;
  margin: 0;
  padding: 10px;
  display: flex;
  flex-direction: column;
  gap: 6px;
  border: 1px solid color-mix(in srgb, var(--glass-border) 65%, var(--hairline));
  border-radius: 16px;
  background: color-mix(in srgb, var(--glass-bg) 72%, var(--fill-3));
  box-shadow: var(--glass-specular);
}
.rows li {
  display: flex;
  gap: 10px;
  padding: 8px 10px;
  border-radius: 10px;
  background: var(--fill-3);
}
.rows li.ok {
  background: color-mix(in srgb, var(--green) 9%, transparent);
}
.rows li.fail {
  background: color-mix(in srgb, var(--red) 9%, transparent);
}
.st {
  width: 18px;
  display: grid;
  place-items: center;
  height: 30px;
  flex-shrink: 0;
}
.st svg {
  width: 15px;
  height: 15px;
}
.ok .st {
  color: var(--green);
}
.bad {
  color: var(--red);
}
.spin {
  color: var(--blue);
  animation: spin 0.9s linear infinite;
}
.n {
  font-size: 11px;
  color: var(--text-3);
}
.main {
  flex: 1;
  min-width: 0;
}
.line {
  display: flex;
  align-items: center;
  gap: 10px;
  min-width: 0;
}
.name {
  width: 170px;
  flex-shrink: 0;
}
.url {
  flex: 1;
  font-size: 11.5px;
  color: var(--text-2);
  overflow-wrap: anywhere;
  white-space: normal;
}
.msg {
  margin-top: 4px;
  font-size: 11.5px;
  color: var(--text-2);
  word-break: break-word;
}
.msg.err {
  color: var(--red);
}
.test {
  display: flex;
  align-items: center;
  gap: 8px;
  margin-top: 12px;
  font-size: 12.5px;
}
.grow {
  flex: 1;
}
@media (max-width: 560px) {
  .line {
    flex-direction: column;
    align-items: stretch;
    gap: 4px;
  }
  .name {
    width: 100%;
  }
}
.mode {
  margin-bottom: 14px;
  display: flex;
  justify-content: center;
  padding: 2px 0 4px;
}
.form {
  display: grid;
  grid-template-columns: repeat(2, minmax(0, 1fr));
  gap: 12px 14px;
  padding: 2px;
}
.advanced {
  display: grid;
  grid-template-columns: repeat(2, minmax(0, 1fr));
  gap: 12px 14px;
}
.advanced .test {
  grid-column: 1 / -1;
}
.form .full {
  grid-column: 1 / -1;
}
.result {
  margin-top: 12px;
  padding: 8px 10px;
  border-radius: 8px;
  font-size: 12.5px;
  word-break: break-word;
}
.result.ok {
  background: color-mix(in srgb, var(--green) 10%, transparent);
}
.result.fail {
  color: var(--red);
  background: color-mix(in srgb, var(--red) 10%, transparent);
}
.preview {
  margin-top: 12px;
}
.pt {
  margin-bottom: 6px;
  font-size: 12px;
  font-weight: 600;
  color: var(--text-2);
}
@media (max-width: 560px) {
  .form,
  .advanced {
    grid-template-columns: minmax(0, 1fr);
  }
}
</style>
