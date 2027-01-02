<script setup lang="ts">
import { computed, nextTick, onBeforeUnmount, ref, watch } from 'vue'
import { Check, Link2, PenLine, TriangleAlert } from '@lucide/vue'
import { api, type Schemas } from '@/api/client'
import type { Operation } from '@/api/operations'
import { toast } from '@/stores/ui'
import { confirmAction } from '@/stores/dialogs'
import { errorDetail, errorTitle, fieldErrors } from '@/utils/errors'
import Btn from '@/components/ui/Btn.vue'
import Disclosure from '@/components/ui/Disclosure.vue'
import Field from '@/components/ui/Field.vue'
import Modal from '@/components/ui/Modal.vue'
import NumberInput from '@/components/ui/NumberInput.vue'
import Select from '@/components/ui/Select.vue'
import Skeleton from '@/components/ui/Skeleton.vue'
import Switch from '@/components/ui/Switch.vue'
import TextInput from '@/components/ui/TextInput.vue'
import ProviderIcon from '@/components/ProviderIcon.vue'
import { romeFaceUrl } from '@/utils/providers'
import ModelPicker from './ModelPicker.vue'
import ProbePanel, { type ProbeState } from './ProbePanel.vue'
import {
  PROTOCOLS,
  notifyChannelsChanged,
  protocolLabel,
  runOperation,
  splitUrl,
  type Catalog,
  type Channel,
  type DiscoveryResult,
  type ModelPair,
  type OpOutcome,
  type Protocol,
} from './meta'

const props = defineProps<{ open: boolean; existingNames: string[] }>()
const emit = defineEmits<{ close: []; created: [channel: Channel] }>()

const catalog = ref<Catalog | null>(null)
const catalogError = ref('')
const advanced = ref(false)
const picked = ref(false)
const customName = ref(false)
const advancedFields = ref<HTMLElement | null>(null)
const formEl = ref<HTMLElement | null>(null)
const providerId = ref('') // '' = custom address
const presetId = ref('')
const protocol = ref<Protocol>('openai-chat')
const protocolTouched = ref(false)
const customUrl = ref(true)
const name = ref('')
const url = ref('')
const apiKey = ref('')
const models = ref<ModelPair[]>([])
const maxConcurrent = ref<number | null>(0)
const cc = ref(false)
const ccTouched = ref(false)
const omitTemperature = ref(false)
const omitThinking = ref(false)
const probes = ref<Record<string, ProbeState>>({})
const probeKey = ref(0)
const pickerKey = ref(0)
const saving = ref(false)
const serverErrors = ref<Record<string, string>>({})
const touched = ref(false)

const hasUnsavedDraft = computed(() => {
  if (apiKey.value.trim()) return true
  if (!picked.value) return false
  return Boolean(
    customUrl.value ||
    customName.value ||
    protocolTouched.value ||
    manualModels.value ||
    maxConcurrent.value ||
    ccTouched.value ||
    omitTemperature.value ||
    omitThinking.value,
  )
})

async function requestClose(): Promise<void> {
  if (saving.value) return
  if (hasUnsavedDraft.value) {
    const ok = await confirmAction({
      title: '放弃未保存的渠道草稿？',
      detail: '已填写的 API Key 或自定义配置尚未保存，关闭后会清除这些内容。',
      confirmText: '放弃并关闭',
      cancelText: '继续填写',
    })
    if (!ok) return
  }
  emit('close')
}

function reset(): void {
  advanced.value = false
  picked.value = false
  customName.value = false
  providerId.value = ''
  presetId.value = ''
  protocol.value = 'openai-chat'
  protocolTouched.value = false
  customUrl.value = true
  name.value = ''
  url.value = ''
  apiKey.value = ''
  models.value = []
  maxConcurrent.value = 0
  cc.value = false
  ccTouched.value = false
  omitTemperature.value = false
  omitThinking.value = false
  probes.value = {}
  probeKey.value++
  pickerKey.value++
  serverErrors.value = {}
  touched.value = false
}

watch(
  () => props.open,
  async (o) => {
    if (!o) return
    reset()
    if (catalog.value) return
    try {
      catalog.value = (await api.get<Catalog>('/channel-catalog')).data
      catalogError.value = ''
    } catch (err) {
      catalogError.value = errorTitle(err)
    }
  },
  { immediate: true },
)

// ---- provider / preset / protocol ----
const EXTRA_VISIBLE_PROVIDERS = new Set(['opencode-go', 'opendesign'])
const providers = computed(() =>
  (catalog.value?.providers || []).filter((p) => Boolean(romeFaceUrl(p.id)) || EXTRA_VISIBLE_PROVIDERS.has(p.id)),
)
const provider = computed(() => catalog.value?.providers.find((p) => p.id === providerId.value) || null)
const preset = computed(() => provider.value?.presets.find((p) => p.id === presetId.value) || null)
const usePreset = computed(() => Boolean(preset.value && !customUrl.value))
const protocolOptions = computed(() =>
  preset.value ? PROTOCOLS.filter((p) => preset.value!.protocols.some((x) => x.protocol === p.value)) : PROTOCOLS,
)
const protocolDesc = computed(() => {
  const item = PROTOCOLS.find((p) => p.value === protocol.value)
  return item ? `${item.label}：${item.desc}` : ''
})
const presetEndpoint = computed(() => preset.value?.protocols.find((p) => p.protocol === protocol.value)?.endpoint || '')

async function showAdvanced(): Promise<void> {
  advanced.value = true
  await nextTick()
  advancedFields.value?.scrollIntoView({ block: 'start' })
}
function pickProvider(id: string): void {
  if (picked.value && id === providerId.value) {
    if (!id) void showAdvanced()
    return
  }
  picked.value = true
  providerId.value = id
  protocolTouched.value = false
  protocol.value = 'openai-chat'
  pickPreset(provider.value?.presets[0]?.id || '')
  if (!customName.value) {
    const base = provider.value?.name || '自定义渠道'
    let candidate = base
    for (let i = 2; props.existingNames.includes(candidate); i++) candidate = base + ' ' + i
    name.value = candidate
  }
  advanced.value = false
  if (!preset.value) void showAdvanced()
}
function pickPreset(id: string): void {
  presetId.value = id
  customUrl.value = !id
  url.value = ''
  const supported = preset.value?.protocols.map((p) => p.protocol) || []
  // The catalog lists each plan's recommended protocol first; keep an explicit choice when it still applies.
  if (supported.length && (!protocolTouched.value || !supported.includes(protocol.value))) protocol.value = supported[0]
}
function setProtocol(p: Protocol): void {
  protocol.value = p
  protocolTouched.value = true
}
function setCc(value: boolean): void {
  cc.value = value
  ccTouched.value = true
}

async function focusFirstError(): Promise<void> {
  if (!picked.value) {
    await nextTick()
    const target = formEl.value?.querySelector<HTMLElement>('.prov.on, .prov')
    target?.focus({ preventScroll: true })
    target?.scrollIntoView({ block: 'center', behavior: 'smooth' })
    return
  }
  if (nameError.value || urlError.value || mismatch.value || modelsError.value) advanced.value = true
  await nextTick()
  const target = formEl.value?.querySelector<HTMLElement>('input[aria-invalid="true"], select[aria-invalid="true"], textarea[aria-invalid="true"]')
    || formEl.value?.querySelector<HTMLElement>('[aria-invalid="true"] input, [aria-invalid="true"] select, [aria-invalid="true"] textarea')
    || (modelsError.value ? formEl.value?.querySelector<HTMLElement>('.manual input') : null)
    || (mismatch.value ? formEl.value?.querySelector<HTMLElement>('input[type="url"]') : null)
  if (!target) return
  target.focus({ preventScroll: true })
  target.scrollIntoView({ block: 'center', behavior: 'smooth' })
}

// ---- connection ----
const parsed = computed(() => splitUrl(usePreset.value ? presetEndpoint.value : url.value))
// A pasted full call path decides the protocol until the user picks one explicitly.
watch(
  () => parsed.value.detected,
  (d) => {
    if (d && !usePreset.value && !protocolTouched.value) protocol.value = d
  },
)
const mismatch = computed(() => (!usePreset.value && parsed.value.detected && parsed.value.detected !== protocol.value ? parsed.value.detected : null))
const nameError = computed(() => {
  const n = name.value.trim()
  if (!n) return '请填写名称'
  if (n.length > 64) return '名称最多 64 个字符'
  if (props.existingNames.includes(n)) return '已有同名渠道，请换一个'
  return serverErrors.value.name || ''
})
const urlError = computed(() => {
  if (usePreset.value) return ''
  if (!url.value.trim()) return '请填写地址'
  return parsed.value.error || serverErrors.value.baseUrl || ''
})
const keyError = computed(() => (apiKey.value.trim().length < 5 ? '密钥太短（至少 5 个字符）' : serverErrors.value.apiKey || ''))
const connectionReady = computed(() => picked.value && !urlError.value && !keyError.value && !mismatch.value)
const modelsError = computed(() => {
  if (models.value.length > 2000) return '最多选择 2000 个模型'
  if (!models.value.length) return '请至少选择一个模型'
  if (new Set(models.value.map((m) => m.alias)).size !== models.value.length) return '别名不能重复'
  return serverErrors.value.models || ''
})
const invalid = computed(() => Boolean(nameError.value || !connectionReady.value || modelsError.value))
const effectiveCc = computed(() => (ccTouched.value ? cc.value : usePreset.value ? Boolean(preset.value?.ccMimicry) : protocol.value === 'anthropic'))
watch([name, apiKey, url, protocol, presetId, customUrl], () => { serverErrors.value = {} })

// ---- discovery and probes ----
/** Connection fields shared by discovery (DraftChannelDiscoveryRequest) and probes (ProbeDraftRequest). */
function target(): Omit<Schemas['DraftChannelDiscoveryRequest'], 'source'> {
  const p = parsed.value
  const body: Omit<Schemas['DraftChannelDiscoveryRequest'], 'source'> = { baseUrl: p.base, apiPath: p.path, apiKey: apiKey.value.trim(), protocol: protocol.value }
  if (usePreset.value) Object.assign(body, { providerId: providerId.value, providerPresetId: presetId.value })
  return body
}
const discoverable = computed(() => !usePreset.value || preset.value?.modelsUrlConfigured)
async function discover(): Promise<OpOutcome<DiscoveryResult>> {
  if (!connectionReady.value) return { ok: false, error: '请先填好地址和密钥' }
  const body: Schemas['DraftChannelDiscoveryRequest'] = { source: 'draft', ...target() }
  return runOperation<DiscoveryResult>(() => api.post<Operation>('/channel-model-discoveries', body))
}
// Several live-only presets have no staticModels. These are suggestions, never verified results.
const suggestions: Record<string, string> = {
  openai: 'gpt-4.1-mini', deepseek: 'deepseek-chat', zhipu: 'glm-4.7', kimi: 'kimi-k2.5',
  'alibaba-bailian': 'qwen-plus', minimax: 'MiniMax-M2.5', 'google-ai-studio': 'gemini-2.5-flash',
}
const recommended = computed(() => {
  if (!usePreset.value) return []
  if (preset.value?.staticModels?.length) return preset.value.staticModels
  const fallback = suggestions[providerId.value]
  return fallback ? [fallback] : []
})
const discovered = ref<string[]>([])
const discovering = ref(false)
const discoveryFailed = ref(false)
const discoveryError = ref('')
const manualModels = ref(false)
const choices = computed(() => discovered.value.length ? discovered.value : recommended.value)
let discoverySequence = 0
function selectDefaults(ids: string[]): void {
  models.value = ids.map((real) => ({ real, alias: real }))
}
function adoptRecommended(): void {
  const next = [...models.value]
  for (const real of recommended.value) {
    if (!next.some((m) => m.real === real || m.alias === real)) next.push({ real, alias: real })
  }
  models.value = next
  manualModels.value = true
  discoveryFailed.value = false
  discoveryError.value = ''
}
async function discoverModels(): Promise<void> {
  if (!props.open || !connectionReady.value || !discoverable.value) return
  const sequence = ++discoverySequence
  discovering.value = true
  discoveryFailed.value = false
  discoveryError.value = ''
  const out = await discover()
  if (sequence !== discoverySequence || !props.open) return
  discovering.value = false
  const result = out.result
  // A successful operation can still contain the catalog fallback after an upstream failure.
  if (!out.ok || !result?.models?.length || result.source === 'static' || result.error) {
    discoveryFailed.value = true
    discoveryError.value = out.error || result?.error || '上游未返回可用模型'
    return
  }
  discovered.value = [...new Set(result.models.filter((id) => id && id.length <= 256))]
  discoveryFailed.value = !discovered.value.length
  discoveryError.value = discoveryFailed.value ? '上游未返回可用模型' : ''
  if (!manualModels.value && discovered.value.length) selectDefaults(discovered.value.slice(0, 2000))
}
// A key entered for one destination must never be sent automatically to another.
watch([providerId, presetId, customUrl, () => parsed.value.base], () => {
  apiKey.value = ''
  touched.value = false
  manualModels.value = false
  models.value = []
  pickerKey.value++
})
watch([() => props.open, providerId, presetId, customUrl, url, apiKey, protocol, connectionReady], (_, __, onCleanup) => {
  discoverySequence++
  discovered.value = []
  discoveryFailed.value = false
  discoveryError.value = ''
  discovering.value = false
  if (!manualModels.value) selectDefaults([])
  if (!props.open || !connectionReady.value) return
  if (!discoverable.value) {
    if (!manualModels.value) selectDefaults(recommended.value)
    return
  }
  discovering.value = true
  const timer = window.setTimeout(discoverModels, 650)
  onCleanup(() => window.clearTimeout(timer))
})
onBeforeUnmount(() => {
  discoverySequence++
  probeKey.value++
})

function startProbe(model: string) {
  const body: Schemas['ProbeDraftRequest'] = {
    name: name.value.trim() || 'management-draft',
    model,
    ...target(),
    ccMimicry: effectiveCc.value,
  }
  return api.post<Operation>('/channel-drafts/probes', body)
}
// ProbePanel can still be iterating over its previous selection after a connection change.
const probeStart = computed(() => {
  const key = probeKey.value
  return (model: string) => {
    if (key !== probeKey.value || !props.open || !connectionReady.value) throw new Error('连接已变更')
    return startProbe(model)
  }
})
function onProbe(model: string, s: ProbeState): void {
  probes.value = { ...probes.value, [model]: s }
}
// A changed connection invalidates earlier probe results.
watch([() => props.open, () => parsed.value.base, () => parsed.value.path, apiKey, protocol, providerId, presetId, customUrl, cc, ccTouched], () => {
  probes.value = {}
  probeKey.value++
})

const failedProbeCount = computed(() => {
  return models.value.filter((m) => probes.value[m.real]?.status === 'fail').length
})
const initialProbeResults = computed<Schemas['InitialProbeResultInput'][]>(() =>
  models.value
    .map((m) => ({ m, s: probes.value[m.real] }))
    .filter(({ s }) => s && (s.status === 'ok' || s.status === 'fail'))
    .map(({ m, s }) => (s!.status === 'ok' ? { model: m.real, ok: true } : { model: m.real, ok: false, reason: (s!.reason || '测试失败').slice(0, 500) })),
)

async function save(): Promise<void> {
  touched.value = true
  if (saving.value) return
  if (invalid.value) {
    await focusFirstError()
    return
  }
  saving.value = true
  serverErrors.value = {}
  const failed = models.value.filter((m) => probes.value[m.real]?.status === 'fail').map((m) => m.alias)
  const common = {
    name: name.value.trim(),
    apiKey: apiKey.value.trim(),
    protocol: protocol.value,
    models: models.value,
    maxConcurrent: maxConcurrent.value ?? 0,
    ...(ccTouched.value ? { ccMimicry: cc.value } : {}),
    omitTemperature: omitTemperature.value,
    omitThinking: omitThinking.value,
    ...(initialProbeResults.value.length ? { initialProbeResults: initialProbeResults.value } : {}),
  }
  const body: Partial<Schemas['ManualChannelCreateRequest']> | Partial<Schemas['PresetChannelCreateRequest']> = usePreset.value
    ? { mode: 'preset', ...common, providerId: providerId.value, providerPresetId: presetId.value }
    : { mode: 'manual', ...common, baseUrl: parsed.value.base, apiPath: parsed.value.path }
  try {
    const res = await api.post<Channel>('/channels', body)
    toast(
      '渠道已保存',
      failed.length ? 'warning' : 'success',
      [failed.length ? `不可用（已加入冷却）${failed.length} 个：${failed.join('、')}` : '', '已加入负载均衡优先级队列末尾，可在「负载均衡」中调整。']
        .filter(Boolean)
        .join('\n'),
      failed.length ? 9000 : 4200,
    )
    notifyChannelsChanged()
    emit('created', res.data)
    emit('close')
  } catch (err) {
    const fe = fieldErrors(err)
    serverErrors.value = Object.fromEntries(Object.entries(fe).map(([k, v]) => [k.replace(/^body\./, '').split('.')[0], v]))
    if (serverErrors.value.name || serverErrors.value.baseUrl || serverErrors.value.models) void showAdvanced()
    toast(errorTitle(err), 'error', errorDetail(err), 7000)
    await focusFirstError()
  } finally {
    saving.value = false
  }
}
</script>

<template>
  <Modal :open="open" title="添加 API 渠道" width="lg" :dismissible="!saving" @close="requestClose">
    <div ref="formEl" class="form" :inert="saving">
      <section class="sec">
        <p class="st">选择服务商</p>
        <p v-if="catalogError" class="c-red small">{{ catalogError }}</p>
        <Skeleton v-else-if="!catalog" h="120px" r="10px" />
        <div class="providers">
          <button v-for="p in providers" :key="p.id" type="button" class="prov" :class="{ on: providerId === p.id }" :title="p.name" :aria-pressed="providerId === p.id" @click="pickProvider(p.id)">
            <ProviderIcon :provider="p.id" :size="26" />
            <span class="truncate">{{ p.name }}</span>
          </button>
          <button type="button" class="prov" :class="{ on: picked && !providerId }" :aria-pressed="picked && !providerId" @click="pickProvider('')">
            <span class="custom"><PenLine /></span>自定义地址
          </button>
        </div>
      </section>
      <template v-if="picked">
        <section class="sec">
          <div class="plan">
            <span>{{ name }}<template v-if="usePreset"> · {{ preset?.name }}</template></span>
            <button type="button" class="link" @click="showAdvanced">调整方案和名称</button>
          </div>
          <Field v-if="usePreset || (url.trim() && !parsed.error)" label="API Key" required :error="touched || apiKey ? keyError : ''">
            <TextInput v-model="apiKey" type="password" aria-label="API Key" mono placeholder="sk-…" :invalid="Boolean((touched || apiKey) && keyError)" />
          </Field>
          <div class="discovery" role="status" aria-live="polite">
            <p v-if="!connectionReady" class="hint">{{ urlError || (mismatch ? '请检查地址与协议' : '填好密钥后自动选择模型。') }}</p>
            <p v-else-if="discovering" class="hint">正在发现模型…</p>
            <template v-else-if="discoveryFailed">
              <p>模型自动发现失败：{{ discoveryError || '上游未返回可用模型' }}</p>
              <p v-if="recommended.length" class="hint">推荐模型仅供参考，采用未验证推荐模型后，如上游不支持需在渠道详情中调整。</p>
              <p v-else class="hint">可在高级选项中手动添加模型。</p>
              <p v-if="recommended.length" class="hint">{{ recommended.slice(0, 2).join('、') }}{{ recommended.length > 2 ? ' 等 ' + recommended.length + ' 个' : '' }}</p>
              <Btn v-if="recommended.length" size="sm" @click="adoptRecommended">采用推荐模型</Btn>
              <Btn size="sm" @click="discoverModels">重试</Btn>
            </template>
            <p v-else-if="discovered.length" class="hint">已发现 {{ discovered.length }} 个模型</p>
            <p v-else-if="models.length" class="hint">{{ discoverable ? '已选择模型，尚未验证可用性。' : '此方案使用预设模型。' }}</p>
            <p v-else class="hint">请在高级选项中手动添加模型。</p>
          </div>
          <p v-if="models.length" class="small">已选 {{ models.length }} 个模型 · {{ models.slice(0, 2).map(m => m.alias).join('、') }}{{ models.length > 2 ? ' 等' : '' }}</p>
        </section>
        <Disclosure v-model:open="advanced" title="高级选项" :default-open="false">
          <div ref="advancedFields" class="advanced-fields">
            <Field label="渠道名称" required :error="touched || name ? nameError : ''">
              <TextInput v-model="name" aria-label="渠道名称" :invalid="Boolean((touched || name) && nameError)" @update:model-value="customName = true" />
            </Field>
            <Field v-if="provider && provider.presets.length > 1" label="服务方案">
              <Select :model-value="presetId" :options="provider.presets.map(p => ({ value: p.id, label: p.name }))" width="100%" @update:model-value="pickPreset" />
            </Field>
            <Field label="协议" :hint="protocolDesc">
              <Select :model-value="protocol" :options="protocolOptions" width="100%" @update:model-value="setProtocol" />
            </Field>
            <Field v-if="usePreset" label="Base URL" :hint="`由「${provider?.name} · ${preset?.name}」模板提供`">
              <div class="fixed mono">{{ presetEndpoint }}</div>
              <button type="button" class="link" @click="(customUrl = true), (url = presetEndpoint)"><Link2 /> 自定义地址（需重新填写密钥）</button>
            </Field>
            <Field v-else label="Base URL" required hint="填域名或 API 根路径，会按协议自动追加接口路径；接口路径不标准时直接粘贴完整调用路径，会自动拆分。" :error="touched || url ? urlError : ''">
              <TextInput v-model="url" type="url" mono placeholder="https://api.example.com" :invalid="Boolean((touched || url) && urlError)" />
              <p v-if="parsed.path && !urlError && !mismatch" class="small c-green">已识别完整路径：基础地址 {{ parsed.base }}，接口路径 {{ parsed.path }}（{{ protocolLabel(parsed.detected) }}）</p>
              <button v-if="preset && customUrl" type="button" class="link" @click="customUrl = false"><Link2 /> 恢复使用模板地址</button>
            </Field>
            <div v-if="mismatch" class="warn">
              <TriangleAlert />
              <div>
                <p class="small">地址末尾的路径属于 <b>{{ protocolLabel(mismatch) }}</b>，与所选的 {{ protocolLabel(protocol) }} 不一致。</p>
                <div class="warn-actions">
                  <Btn size="sm" variant="primary" @click="setProtocol(mismatch)">改用 {{ protocolLabel(mismatch) }}</Btn>
                  <Btn size="sm" @click="url = parsed.base">坚持 {{ protocolLabel(protocol) }}，只保留基础地址</Btn>
                </div>
              </div>
            </div>
            <p class="st">模型映射</p>
            <ModelPicker :key="pickerKey" :model-value="models" :reset-key="pickerKey" :static-models="choices" @update:model-value="models = $event; manualModels = true" />
            <p v-if="touched && modelsError" class="c-red small">{{ modelsError }}</p>
            <Field label="最大并发" hint="0 表示使用全局默认值；正整数表示同时最多 N 个在途请求，超出会排队">
              <NumberInput v-model="maxConcurrent" :min="0" :max="100000" integer unit="个" />
            </Field>
            <Field inline label="CC 伪装" hint="以 Claude Code 客户端的身份请求上游，仅对 Anthropic 协议有意义">
              <Switch :model-value="effectiveCc" label="CC 伪装" @update:model-value="setCc" />
            </Field>
            <Field inline label="剔除 temperature" hint="发往上游前去掉 temperature 参数，适配不接受该参数的上游">
              <Switch v-model="omitTemperature" label="剔除 temperature" />
            </Field>
            <Field inline label="剔除 thinking" hint="发往上游前去掉 thinking（思考）参数">
              <Switch v-model="omitThinking" label="剔除 thinking" />
            </Field>
            <Disclosure v-if="models.length && connectionReady" title="连通性测试" :default-open="false">
              <p class="hint">测试会发起真实调用，失败的模型保存后进入冷却。</p>
              <ProbePanel :key="probeKey" :models="models" :start="probeStart" :initial="probes" @result="onProbe" />
            </Disclosure>
          </div>
        </Disclosure>
      </template>
    </div>

    <template #footer>
      <span v-if="touched && invalid" class="foot-err">
        {{ !picked ? '请选择服务商' : nameError || urlError || keyError || (mismatch ? '协议与地址路径不一致' : '') || (discovering ? '正在发现模型…' : modelsError) }}
      </span>
      <span v-else-if="failedProbeCount" class="foot-warn">{{ failedProbeCount }} 个模型测试失败，保存后进入冷却</span>
      <span class="grow" />
      <Btn variant="ghost" :disabled="saving" @click="requestClose">取消</Btn>
      <Btn variant="primary" :loading="saving" @click="save"><Check /> 添加</Btn>
    </template>
  </Modal>
</template>

<style scoped>
.form, .sec {
  display: flex;
  flex-direction: column;
  min-width: 0;
  gap: 16px;
  overflow-wrap: anywhere;
  --text-3: var(--text-2);
  --red: var(--text-red);
  --orange: var(--text-orange);
}
.sec { gap: 8px; }
.form > :deep(.disclosure) { margin-top: 2px; }
.form :deep(.disclosure .trigger) { min-height: 48px; padding: 10px 12px; }
.form :deep(.disclosure .content) { padding: 12px 14px 14px; }
.form :deep(.c-green), .form :deep(.status-pill.ok), .form :deep(.note) { color: var(--text-green); }
.form :deep(.status-pill.fail) { color: var(--text-red); }
.form :deep(.cl .bar button), .form :deep(.section-count), .form :deep(.alias-pill) {
  color: color-mix(in srgb, var(--accent) 50%, var(--text));
}
.plan, .discovery {
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  gap: 8px;
  color: var(--text-2);
  font-size: 12.5px;
}
.plan { justify-content: space-between; }
.advanced-fields {
  scroll-margin-top: 16px;
  display: flex;
  flex-direction: column;
  gap: 12px;
}
.st {
  display: flex;
  align-items: baseline;
  gap: 8px;
  margin: 0;
  font-size: 13px;
  line-height: 1.3;
  font-weight: 650;
}
.hint,
.small {
  font-size: 12px;
  line-height: 1.5;
}
.hint {
  color: var(--text-3);
}
.providers {
  display: grid;
  grid-template-columns: repeat(auto-fit, minmax(min(140px, 100%), 1fr));
  gap: 8px;
  padding: 3px;
}
.prov {
  display: flex;
  align-items: center;
  gap: 8px;
  min-height: 44px;
  padding: 6px 10px;
  border: 1px solid color-mix(in srgb, var(--rome-glass-border) 68%, transparent);
  border-radius: var(--radius-sm);
  font-size: 12.5px;
  text-align: left;
  background: color-mix(in srgb, var(--rome-glass) 62%, var(--fill-3));
  box-shadow: inset 0 1px 0 color-mix(in srgb, var(--rome-glass-highlight) 68%, transparent);
  transition: background 160ms ease, border-color 160ms ease, transform 160ms ease;
}
.prov:hover {
  background: var(--surface-hover);
  transform: translateY(-1px);
}
.prov.on {
  background: color-mix(in srgb, var(--accent-soft) 78%, var(--rome-glass));
  color: color-mix(in srgb, var(--accent) 50%, var(--text));
  border-color: var(--accent-line);
  box-shadow: inset 0 0 0 1px var(--accent-line), 0 6px 16px var(--accent-glow, color-mix(in srgb, var(--accent) 18%, transparent));
}
:root[data-theme='light'][data-palette='snow'] .prov {
  border-color: var(--border-strong);
}
.custom {
  display: grid;
  place-items: center;
  width: 26px;
  height: 26px;
  flex-shrink: 0;
  border-radius: 50%;
  background: color-mix(in srgb, var(--accent-soft) 72%, var(--surface-solid));
  border: 1px solid var(--accent-line);
  color: color-mix(in srgb, var(--accent) 50%, var(--text));
}
.custom svg {
  width: 14px;
  height: 14px;
}
.fixed {
  padding: 7px 10px;
  border-radius: var(--radius-xs);
  font-size: 12px;
  word-break: break-all;
  background: color-mix(in srgb, var(--rome-glass) 54%, var(--surface-sunken));
  color: var(--text-2);
  box-shadow: inset 0 0 0 0.5px var(--hairline);
}
.link {
  display: inline-flex;
  align-items: center;
  gap: 4px;
  margin-top: 4px;
  font-size: 12px;
  color: color-mix(in srgb, var(--accent) 50%, var(--text));
}
.link svg {
  width: 13px;
  height: 13px;
}
.warn {
  display: flex;
  gap: 10px;
  padding: 10px 12px;
  border: 1px solid color-mix(in srgb, var(--orange) 20%, transparent);
  border-radius: var(--radius-sm);
  background: color-mix(in srgb, var(--orange) 12%, transparent);
}
.warn > svg {
  width: 16px;
  height: 16px;
  color: var(--text-orange);
  flex-shrink: 0;
  margin-top: 2px;
}
.warn-actions {
  display: flex;
  flex-wrap: wrap;
  gap: 6px;
  margin-top: 8px;
}
.foot-err {
  font-size: 12px;
  color: var(--text-red);
}
.foot-warn {
  font-size: 12px;
  color: var(--text-orange);
}
.sec :deep(.ctl),
.sec :deep(select),
.sec :deep(textarea) {
  border-color: color-mix(in srgb, var(--rome-glass-border) 78%, var(--border-strong));
}
.sec :deep(.ctl:focus-within) {
  border-color: var(--focus-ring);
  box-shadow: 0 0 0 3px var(--accent-glow, color-mix(in srgb, var(--focus-ring) 18%, transparent));
}
.grow {
  flex: 1;
}
@media (max-width: 560px) {
  .providers { grid-template-columns: repeat(2, minmax(0, 1fr)); gap: 6px; }
  .prov { min-height: 40px; padding: 5px 7px; }
  .advanced-fields :deep(.field.inline) { padding-right: 9px; }
  .advanced-fields :deep(.bar), .advanced-fields :deep(.manual) { flex-wrap: wrap; }
  .advanced-fields :deep(.manual .ctl) { min-width: 0; }
}
</style>
