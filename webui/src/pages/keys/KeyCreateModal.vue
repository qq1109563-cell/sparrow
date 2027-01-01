<script setup lang="ts">
import { computed, nextTick, ref, watch } from 'vue'
import { api, enc, type Schemas } from '@/api/client'
import { useResource } from '@/composables/useResource'
import { toast } from '@/stores/ui'
import { confirmAction } from '@/stores/dialogs'
import { errorDetail, errorTitle, fieldErrors } from '@/utils/errors'
import Btn from '@/components/ui/Btn.vue'
import CheckList from '@/components/ui/CheckList.vue'
import Disclosure from '@/components/ui/Disclosure.vue'
import Field from '@/components/ui/Field.vue'
import Modal from '@/components/ui/Modal.vue'
import NumberInput from '@/components/ui/NumberInput.vue'
import Segmented from '@/components/ui/Segmented.vue'
import Skeleton from '@/components/ui/Skeleton.vue'
import Switch from '@/components/ui/Switch.vue'
import TextInput from '@/components/ui/TextInput.vue'
import { loadModelOptions, MCP_TOOLS, nameError, notifyKeysChanged, secretError, type ApiKey, type McpTool } from './meta'

const props = defineProps<{ open: boolean; existing: string[] }>()
const emit = defineEmits<{ close: []; created: [key: ApiKey, secret: string] }>()

const name = ref('')
const defaultName = ref('')
const mode = ref<'generated' | 'custom'>('generated')
const secret = ref('')
const saving = ref(false)
const touched = ref(false)
const server = ref<Record<string, string>>({})
const allowImages = ref(false)
const allowVideos = ref(false)
const allowMcp = ref(false)
const selectedModels = ref<string[]>([])
const selectedMcpTools = ref<McpTool[]>([])
const modelOptions = ref<{ value: string; hint?: string }[] | null>(null)
const modelError = ref('')
const modelListKey = ref(0)
const mcpListKey = ref(0)
const mcp = useResource<Schemas['McpSettingsData']>('/mcp', { immediate: false })
const advancedLoaded = ref(false)
const advancedLoading = ref(false)
const advancedOpen = ref(false)
const formEl = ref<HTMLElement | null>(null)
type Tri = 'inherit' | 'on' | 'off'
type Num = 'inherit' | 'set'
const limiterEnabled = ref<Tri>('inherit')
const conc = ref<Num>('inherit')
const concVal = ref<number | null>(0)
const queue = ref<Num>('inherit')
const queueVal = ref<number | null>(0)
const wait = ref<Num>('inherit')
const waitVal = ref<number | null>(0)

watch(
  () => props.open,
  (o) => {
    if (!o) {
      secret.value = ''
      return
    }
    name.value = nextDefaultName(props.existing)
    defaultName.value = name.value
    mode.value = 'generated'
    secret.value = ''
    saving.value = false
    touched.value = false
    server.value = {}
    allowImages.value = false
    allowVideos.value = false
    allowMcp.value = false
    selectedModels.value = []
    selectedMcpTools.value = []
    modelOptions.value = null
    modelError.value = ''
    modelListKey.value += 1
    mcpListKey.value += 1
    limiterEnabled.value = 'inherit'
    conc.value = 'inherit'
    concVal.value = 0
    queue.value = 'inherit'
    queueVal.value = 0
    wait.value = 'inherit'
    waitVal.value = 0
    advancedLoaded.value = false
    advancedLoading.value = false
    advancedOpen.value = false
  },
)

function nextDefaultName(existing: string[]): string {
  const names = new Set(existing.map((item) => item.trim().toLowerCase()))
  if (!names.has('default')) return 'default'
  let index = 2
  while (names.has(`default-${index}`)) index++
  return `default-${index}`
}

async function loadAdvanced(): Promise<void> {
  if (advancedLoaded.value || advancedLoading.value) return
  advancedLoading.value = true
  await Promise.all([
    loadModelOptions().then((options) => (modelOptions.value = options)).catch((err) => (modelError.value = errorTitle(err))),
    mcp.load(),
  ])
  advancedLoaded.value = true
  advancedLoading.value = false
}

function onAdvancedToggle(open: boolean): void {
  advancedOpen.value = open
  if (open) loadAdvanced()
}

const nErr = computed(() => nameError(name.value, props.existing) || server.value.name || '')
const sErr = computed(() => (mode.value === 'custom' ? secretError(secret.value) || server.value.customSecret || '' : ''))
const mcpOptions = computed(() => MCP_TOOLS
  .filter((tool) => typeof mcp.data.value?.tools[tool.value] === 'boolean')
  .map((tool) => ({ value: tool.value, label: tool.label, hint: tool.value })))
const limiterInvalid = computed(() =>
  (conc.value === 'set' && concVal.value == null) ||
  (queue.value === 'set' && queueVal.value == null) ||
  (wait.value === 'set' && waitVal.value == null),
)
const limiterInvalidMessage = computed(() => {
  if (conc.value === 'set' && concVal.value == null) return '请输入并发上限。'
  if (queue.value === 'set' && queueVal.value == null) return '请输入队列上限。'
  if (wait.value === 'set' && waitVal.value == null) return '请输入最长等待时间。'
  return ''
})
const advancedCount = computed(() => [
  selectedModels.value.length,
  allowImages.value,
  allowVideos.value,
  allowMcp.value,
  selectedMcpTools.value.length,
  limiterEnabled.value !== 'inherit',
  conc.value !== 'inherit',
  queue.value !== 'inherit',
  wait.value !== 'inherit',
  mode.value === 'custom',
].filter(Boolean).length)
const hasDraftChanges = computed(() => name.value.trim() !== defaultName.value || secret.value !== '' || advancedCount.value > 0)
const numOpts = [
  { value: 'inherit' as Num, label: '继承默认' },
  { value: 'set' as Num, label: '单独设置' },
]
const mcpSupported = computed(() => !mcp.loading.value && !mcp.error.value && mcpOptions.value.length > 0)
function setSelectedMcp(values: string[]): void {
  selectedMcpTools.value = values.filter((value): value is McpTool => MCP_TOOLS.some((tool) => tool.value === value))
}
function advancedBody(): Schemas['ApiKeyUpdateRequest'] {
  return {
    ...(selectedModels.value.length ? { allowedModels: selectedModels.value } : {}),
    ...(allowImages.value ? { allowImages: true } : {}),
    ...(allowVideos.value ? { allowVideos: true } : {}),
    ...(allowMcp.value ? { allowMcp: true } : {}),
    ...(allowMcp.value && selectedMcpTools.value.length ? { mcpTools: selectedMcpTools.value } : {}),
    ...((limiterEnabled.value !== 'inherit' || conc.value !== 'inherit' || queue.value !== 'inherit' || wait.value !== 'inherit')
      ? {
          limitOverride: {
            enabled: limiterEnabled.value === 'inherit' ? null : limiterEnabled.value === 'on',
            maxConcurrent: conc.value === 'set' ? concVal.value : null,
            maxQueue: queue.value === 'set' ? queueVal.value : null,
            queueWaitSeconds: wait.value === 'set' ? waitVal.value : null,
          },
        }
      : {}),
  }
}

async function save(): Promise<void> {
  if (saving.value) return
  touched.value = true
  if (nErr.value || sErr.value || limiterInvalid.value) {
    void focusFirstError()
    return
  }
  saving.value = true
  server.value = {}
  try {
    const body: Schemas['ApiKeyCreateRequest'] = mode.value === 'custom'
      ? { mode: 'custom', name: name.value.trim(), customSecret: secret.value }
      : { mode: 'generated', name: name.value.trim() }
    const res = await api.post<Schemas['ApiKeySecretData']>('/api-keys', body)
    let created = res.data.apiKey
    const updates = advancedBody()
    if (Object.keys(updates).length) {
      try {
        created = (await api.patch<ApiKey>('/api-keys/' + enc(created.keyId), updates, { ifMatch: created.revision })).data
      } catch (err) {
        toast('Key 已创建，高级设置未保存', 'error', errorDetail(err), 7000)
      }
    }
    notifyKeysChanged()
    emit('created', created, res.data.secret)
    emit('close')
  } catch (err) {
    const fe = fieldErrors(err)
    server.value = Object.fromEntries(Object.entries(fe).map(([k, v]) => [k.replace(/^body\./, ''), v]))
    if ((err as { code?: string }).code === 'RESOURCE_CONFLICT') server.value = { ...server.value, [mode.value === 'custom' ? 'customSecret' : 'name']: mode.value === 'custom' ? '名称或密钥已被其他 Key 使用' : '名称已存在' }
    toast(errorTitle(err), 'error', errorDetail(err), 7000)
    await focusFirstError()
  } finally {
    saving.value = false
  }
}

async function focusFirstError(): Promise<void> {
  const advancedSelector = sErr.value ? '#key-create-secret' : limiterInvalid.value
    ? limiterInvalidMessage.value.startsWith('请输入并发')
      ? '#key-create-concurrency'
      : limiterInvalidMessage.value.startsWith('请输入队列')
        ? '#key-create-queue'
        : '#key-create-wait'
    : ''
  const selector = nErr.value ? '#key-create-name' : advancedSelector
  if (!selector) return
  if (selector !== '#key-create-name' && !advancedOpen.value) {
    advancedOpen.value = true
    await nextTick()
  }
  await nextTick()
  const target = formEl.value?.querySelector<HTMLElement>(selector)
  if (!target) return
  target.scrollIntoView({ behavior: 'smooth', block: 'center' })
  try {
    target.focus({ preventScroll: true })
  } catch {
    target.focus()
  }
}

async function requestClose(): Promise<void> {
  if (saving.value) return
  if (hasDraftChanges.value) {
    const ok = await confirmAction({
      title: '放弃未保存的修改？',
      detail: '当前 API Key 草稿尚未创建，关闭后会丢失这些修改。',
      confirmText: '放弃修改',
      cancelText: '继续编辑',
      danger: true,
    })
    if (!ok) return
  }
  emit('close')
}
</script>

<template>
  <Modal :open="open" title="新建下游 API Key" width="sm" :dismissible="!saving" @close="requestClose">
    <div ref="formEl" class="form">
      <Field label="名称" required hint="用于在日志和统计里识别这个 Key。支持字母、数字和 _ - .，最长 64 个字符" :error="touched || name ? nErr : ''">
        <TextInput id="key-create-name" v-model="name" mono placeholder="例如：team-a" :invalid="Boolean((touched || name) && nErr)" @enter="save" />
      </Field>
      <p class="hint">默认自动生成密钥、不限制模型，也不启用媒体和 MCP 权限。填写名称后即可创建。</p>
      <Disclosure :open="advancedOpen" title="高级配置（可选）" summary="模型、限流、媒体/MCP、自定义密钥" :count="advancedCount" @update:open="onAdvancedToggle">
        <div class="advanced">
          <p v-if="advancedLoading" class="subhint" role="status">正在加载高级配置…</p>
          <section class="advanced-section">
            <div class="section-title">密钥方式</div>
            <Field label="密钥">
              <Segmented
                v-model="mode"
                :options="[
                  { value: 'generated', label: '自动生成' },
                  { value: 'custom', label: '自定义' },
                ]"
              />
            </Field>
            <Field
              v-if="mode === 'custom'"
              label="自定义密钥"
              required
              hint="8～256 个字符，可用字母、数字和 - _ . ~ + / =，不能有空格或换行"
              :error="touched || secret ? sErr : ''"
            >
              <TextInput id="key-create-secret" v-model="secret" type="password" mono :invalid="Boolean((touched || secret) && sErr)" @enter="save" />
            </Field>
            <p v-else class="subhint">将生成一个以 ccp- 开头的随机密钥，只会显示一次。</p>
          </section>

          <section class="advanced-section">
            <div class="section-title">模型限制</div>
            <p class="subhint">不选择表示不限制模型。</p>
            <p v-if="modelError" class="subhint c-red">模型列表加载失败：{{ modelError }}</p>
            <Skeleton v-else-if="!modelOptions" h="96px" r="10px" />
            <CheckList v-else :key="modelListKey" v-model="selectedModels" :options="modelOptions" searchable max-height="180px" empty-text="当前没有可用模型" />
          </section>

          <section class="advanced-section">
            <div class="section-title">媒体与 MCP 权限</div>
            <Field inline label="图片接口" hint="允许此 Key 调用图片接口。">
              <Switch v-model="allowImages" label="图片接口" />
            </Field>
            <Field inline label="视频接口" hint="允许此 Key 调用视频接口。">
              <Switch v-model="allowVideos" label="视频接口" />
            </Field>
            <Field inline label="MCP" hint="启用后才会应用下面的 MCP 工具选择。">
              <Switch v-model="allowMcp" label="MCP" />
            </Field>
            <template v-if="allowMcp">
              <p v-if="mcp.loading.value" class="subhint" role="status">正在加载 MCP 工具…</p>
              <p v-else-if="!mcpSupported" class="subhint c-orange" role="alert">暂时无法确认可用工具，创建后可在 Key 详情中重试。</p>
              <CheckList v-else :key="mcpListKey" :model-value="selectedMcpTools" :options="mcpOptions" :searchable="false" max-height="160px" @update:model-value="setSelectedMcp" />
            </template>
          </section>

          <section class="advanced-section">
            <div class="section-title">并发限流</div>
            <p class="subhint">未单独设置的项目沿用系统默认值。上限填 0 表示不限或不排队。</p>
            <Field label="限流开关">
              <Segmented
                v-model="limiterEnabled"
                size="sm"
                :options="[
                  { value: 'inherit', label: '继承默认' },
                  { value: 'on', label: '开启' },
                  { value: 'off', label: '关闭' },
                ]"
              />
            </Field>
            <Field label="并发上限">
              <div class="row"><Segmented v-model="conc" size="sm" :options="numOpts" /><NumberInput id="key-create-concurrency" v-if="conc === 'set'" v-model="concVal" :min="0" integer unit="个" width="120px" /></div>
            </Field>
            <Field label="队列上限">
              <div class="row"><Segmented v-model="queue" size="sm" :options="numOpts" /><NumberInput id="key-create-queue" v-if="queue === 'set'" v-model="queueVal" :min="0" integer unit="个" width="120px" /></div>
            </Field>
            <Field label="最长等待">
              <div class="row"><Segmented v-model="wait" size="sm" :options="numOpts" /><NumberInput id="key-create-wait" v-if="wait === 'set'" v-model="waitVal" :min="0" integer unit="秒" width="120px" /></div>
            </Field>
            <p v-if="limiterInvalidMessage" class="validation" role="alert">{{ limiterInvalidMessage }}</p>
          </section>
        </div>
      </Disclosure>
    </div>
    <template #footer>
      <Btn variant="ghost" :disabled="saving" @click="requestClose">取消</Btn>
      <Btn variant="primary" :loading="saving" @click="save">创建</Btn>
    </template>
  </Modal>
</template>

<style scoped>
.form {
  display: flex;
  flex-direction: column;
  gap: 14px;
  padding: 2px;
}
.form :deep(.field) {
  padding: 12px 13px;
  border-radius: 14px;
  background: color-mix(in srgb, var(--surface-sunken) 88%, var(--accent-soft));
  box-shadow: inset 0 0 0 0.5px var(--hairline);
}
.form :deep(.field > .label) {
  font-weight: 650;
}
.hint {
  padding: 10px 12px;
  border-radius: 11px;
  font-size: 12px;
  color: var(--text-3);
  line-height: 1.5;
  background: var(--fill-3);
}
.form :deep(.field) {
  border: 1px solid color-mix(in srgb, var(--accent-line) 42%, var(--hairline));
  background: color-mix(in srgb, var(--rome-glass) 70%, var(--accent-soft));
}
.hint {
  background: color-mix(in srgb, var(--accent-soft) 64%, var(--surface));
  color: var(--text-2);
}
.advanced {
  display: flex;
  flex-direction: column;
  gap: 16px;
  margin-top: 14px;
}
.advanced-section {
  display: flex;
  flex-direction: column;
  gap: 9px;
  padding: 12px 13px;
  border: 1px solid color-mix(in srgb, var(--accent-line) 34%, var(--hairline));
  border-radius: 14px;
  background: color-mix(in srgb, var(--rome-glass) 66%, var(--surface-sunken));
}
.section-title {
  font-size: 12px;
  font-weight: 700;
  color: var(--text);
}
.subhint {
  margin: 0;
  font-size: 11.5px;
  line-height: 1.45;
  color: var(--text-3);
}
.row {
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  gap: 8px;
}
.validation {
  margin: 0;
  font-size: 11.5px;
  color: color-mix(in srgb, var(--red) 78%, var(--text-2));
}
.advanced-section :deep(.field) {
  padding: 7px 0;
  border-bottom: 0.5px solid var(--hairline);
}
.advanced-section :deep(.field:last-of-type) {
  border-bottom: 0;
}
</style>
