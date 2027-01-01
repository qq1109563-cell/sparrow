<script setup lang="ts">
import { computed, onBeforeUnmount, onMounted, ref, watch } from 'vue'
import { useRoute } from 'vue-router'
import { ArrowDown, ArrowUp, Check, ChevronRight, FlaskConical, GripVertical, Plus, Search, SearchX, TriangleAlert, Waypoints, X } from '@lucide/vue'
import { api } from '@/api/client'
import { waitOperation, operationErrorText, type Operation } from '@/api/operations'
import { useResource, useSection } from '@/composables/useResource'
import { inspector, openInspector } from '@/stores/ui'
import { errorDetail, errorTitle, fieldErrors } from '@/utils/errors'
import Page from '@/components/ui/Page.vue'
import Badge from '@/components/ui/Badge.vue'
import Btn from '@/components/ui/Btn.vue'
import Card from '@/components/ui/Card.vue'
import Disclosure from '@/components/ui/Disclosure.vue'
import Empty from '@/components/ui/Empty.vue'
import Field from '@/components/ui/Field.vue'
import Modal from '@/components/ui/Modal.vue'
import NumberInput from '@/components/ui/NumberInput.vue'
import Segmented from '@/components/ui/Segmented.vue'
import Select from '@/components/ui/Select.vue'
import SettingsSection from '@/components/ui/SettingsSection.vue'
import Skeleton from '@/components/ui/Skeleton.vue'
import Switch from '@/components/ui/Switch.vue'
import TextArea from '@/components/ui/TextArea.vue'
import TextInput from '@/components/ui/TextInput.vue'
import { integer, newIdempotencyKey } from '@/utils/format'
import BackendDetail from './BackendDetail.vue'
import SearchActivity from './SearchActivity.vue'
import {
  BACKEND_TYPES,
  credentialText,
  KEY_TYPES,
  kindLabel,
  MODES,
  stateOf,
  TYPE_NAME,
  type Backend,
  type BackendType,
  type Settings,
} from './labels'
import { mutateSearch, searchRes, searchUi } from './store'

const route = useRoute()
const res = useResource<Settings>('/search', { successText: '搜索设置已保存' })
searchRes.value = res
onBeforeUnmount(() => {
  if (searchRes.value === res) searchRes.value = null
})

const modes = useSection(res, ['functionMode', 'hostedMode'])
const params = useSection(res, [
  'maxAttempts',
  'timeoutSeconds',
  'maxToolRounds',
  'maxResults',
  'maxFetchChars',
  'maxConcurrentToolCalls',
  'requireKnownUrlForFetch',
  'maxFetchUrlChars',
  'minQueryChars',
  'language',
  'country',
  'freshness',
])

const loadError = computed(() => (res.error.value ? errorTitle(res.error.value) : ''))
const d = computed(() => res.draft.value)

const modeOptions = MODES.map((m) => ({ value: m.value, label: m.label }))
function modeHint(v: string | undefined): string {
  return MODES.find((m) => m.value === v)?.hint || ''
}

// ---- backends & priority ----
const order = ref<Backend[]>([])
watch(
  () => res.data.value?.backends,
  (b) => (order.value = [...(b || [])]),
  { immediate: true },
)
const counts = computed(() => {
  const b = res.data.value?.backends || []
  return { total: b.length, ready: b.filter((x) => x.enabled && x.available).length, off: b.filter((x) => !x.enabled).length }
})
const spotlightQuery = ref('')
const spotlightActive = computed(() => Boolean(spotlightQuery.value.trim()))
const filteredOrder = computed(() => {
  const q = spotlightQuery.value.trim().toLocaleLowerCase()
  if (!q) return order.value
  return order.value.filter((b) => `${b.name} ${TYPE_NAME[b.type] || b.type} ${credentialText(b)}`.toLocaleLowerCase().includes(q))
})
const spotlightCountLabel = computed(() => {
  const total = order.value.length
  const shown = filteredOrder.value.length
  return spotlightActive.value ? '显示 ' + shown + ' / ' + total + ' 个来源' : '共 ' + total + ' 个来源'
})

// ---- one-click search smoke test ----
const quickSourceId = ref('')
const quickQuery = ref('')
const quickTesting = ref(false)
const quickResult = ref<{ ok: boolean; text: string } | null>(null)
const quickSource = computed(() => order.value.find((b) => b.id === quickSourceId.value) || null)
const quickSourceOptions = computed(() =>
  order.value.map((b) => ({
    value: b.id,
    label: `${b.name} · ${TYPE_NAME[b.type] || b.type}${b.enabled ? '' : ' · 已停用'}`,
  })),
)
watch(
  () => order.value,
  (list) => {
    if (!list.some((b) => b.id === quickSourceId.value)) quickSourceId.value = list.find((b) => b.enabled && b.available)?.id || list[0]?.id || ''
  },
  { immediate: true },
)
async function runQuickSearch(): Promise<void> {
  const query = quickQuery.value.trim()
  if (!query || !quickSourceId.value) return
  quickTesting.value = true
  quickResult.value = null
  try {
    const op = (await api.post<Operation>('/search/test', { backendId: quickSourceId.value, operation: 'search', query }, { headers: { 'Idempotency-Key': newIdempotencyKey() } })).data
    const done = await waitOperation(op)
    if (done.status === 'succeeded') {
      const result = (done.result || {}) as { resultCount?: number; contentChars?: number; attemptCount?: number }
      quickResult.value = {
        ok: true,
        text: `测试成功 · 返回 ${integer(result.resultCount ?? 0)} 条结果 · 正文 ${integer(result.contentChars ?? 0)} 字符 · 尝试 ${integer(result.attemptCount ?? 0)} 次`,
      }
    } else {
      quickResult.value = { ok: false, text: `测试失败：${operationErrorText(done)}` }
    }
  } catch (err) {
    quickResult.value = { ok: false, text: `测试失败：${errorTitle(err)}${errorDetail(err) ? `（${errorDetail(err)}）` : ''}` }
  } finally {
    searchUi.logsTick++
    quickTesting.value = false
  }
}
function clearSpotlight(): void {
  spotlightQuery.value = ''
}
function sourcePosition(id: string): number {
  return order.value.findIndex((x) => x.id === id)
}

function openBackend(b: Backend): void {
  openInspector(`search:${b.id}`, b.name, BackendDetail, { id: b.id }, `${TYPE_NAME[b.type] || b.type} · 搜索来源`)
}
const selected = computed(() => (inspector.open && inspector.key.startsWith('search:') ? inspector.key.slice(7) : ''))

const savingOrder = ref(false)
async function commitOrder(ids: string[]): Promise<void> {
  const cur = (res.data.value?.backends || []).map((b) => b.id)
  if (JSON.stringify(ids) === JSON.stringify(cur)) return
  savingOrder.value = true
  const ok = await mutateSearch((rev) => api.put<Settings>('/search/priority', { backendIds: ids }, { ifMatch: rev }), '已调整搜索顺序')
  savingOrder.value = false
  if (!ok) order.value = [...(res.data.value?.backends || [])]
}

function move(i: number, d: number): void {
  const j = i + d
  if (j < 0 || j >= order.value.length) return
  const next = [...order.value]
  const [x] = next.splice(i, 1)
  next.splice(j, 0, x)
  order.value = next
  commitOrder(next.map((b) => b.id))
}

const dragId = ref('')
function onDragStart(e: DragEvent, b: Backend): void {
  if (spotlightActive.value || savingOrder.value) return
  dragId.value = b.id
  e.dataTransfer?.setData('text/plain', b.id)
  if (e.dataTransfer) e.dataTransfer.effectAllowed = 'move'
}
function onDragOver(e: DragEvent, target: Backend): void {
  if (spotlightActive.value || savingOrder.value) return
  if (!dragId.value || dragId.value === target.id) return
  e.preventDefault()
  const from = order.value.findIndex((b) => b.id === dragId.value)
  const to = order.value.findIndex((b) => b.id === target.id)
  if (from < 0 || to < 0) return
  const next = [...order.value]
  const [x] = next.splice(from, 1)
  next.splice(to, 0, x)
  order.value = next
}
function onDragEnd(): void {
  if (!dragId.value || spotlightActive.value || savingOrder.value) {
    dragId.value = ''
    return
  }
  dragId.value = ''
  commitOrder(order.value.map((b) => b.id))
}

async function toggle(b: Backend, v: boolean): Promise<void> {
  const i = order.value.findIndex((x) => x.id === b.id)
  if (i >= 0) order.value[i] = { ...b, enabled: v }
  const ok = await mutateSearch(
    (rev) => api.patch<Settings>(`/search/backends/${encodeURIComponent(b.id)}`, { enabled: v }, { ifMatch: rev }),
    v ? `已启用 ${b.name}` : `已停用 ${b.name}`,
  )
  if (!ok) order.value = [...(res.data.value?.backends || [])]
}

// ---- create ----
const typeOptions = BACKEND_TYPES.map((bt) => ({ value: bt, label: `${TYPE_NAME[bt]} · ${kindLabel(bt)}` }))
const createOpen = ref(false)
const creating = ref(false)
const createErr = ref<Record<string, string>>({})
const form = ref({ type: 'tavily' as BackendType, name: '', keys: '', endpoint: '' })
function startCreate(): void {
  form.value = { type: 'tavily', name: '', keys: '', endpoint: '' }
  createErr.value = {}
  createOpen.value = true
}
async function create(): Promise<void> {
  const body: Record<string, unknown> = { type: form.value.type }
  if (form.value.name.trim()) body.name = form.value.name.trim()
  const keys = form.value.keys.split(/\r?\n/).map((s) => s.trim()).filter(Boolean)
  if (KEY_TYPES.has(form.value.type) && keys.length) body.apiKeys = keys
  if (KEY_TYPES.has(form.value.type) && form.value.endpoint.trim()) body.endpoint = form.value.endpoint.trim()
  creating.value = true
  const before = new Set((res.data.value?.backends || []).map((b) => b.id))
  let err: unknown = null
  const ok = await mutateSearch(async (rev) => {
    try {
      return await api.post<Settings>('/search/backends', body, { ifMatch: rev })
    } catch (e) {
      err = e
      throw e
    }
  }, '已新增搜索来源')
  creating.value = false
  if (!ok) {
    createErr.value = fieldErrors(err)
    return
  }
  createOpen.value = false
  const added = (res.data.value?.backends || []).find((b) => !before.has(b.id))
  if (added) openBackend(added)
}

onMounted(() => {
  const id = typeof route.query.source === 'string' ? route.query.source : ''
  if (id) {
    const stop = watch(
      () => res.data.value,
      (v) => {
        const b = v?.backends.find((x) => x.id === id)
        if (b) {
          openBackend(b)
          stop()
        }
      },
      { immediate: true },
    )
  }
})
</script>

<template>
  <Page title="搜索" subtitle="客户端请求联网搜索 / 网页抓取时，由 Sparrow 按顺序调用这些搜索来源。">
    <template #actions>
      <Btn variant="primary" @click="startCreate"><Plus /> 新增来源</Btn>
    </template>

    <div class="spotlight-search">
      <Search class="spotlight-icon" aria-hidden="true" />
      <input v-model="spotlightQuery" type="search" placeholder="搜索来源、类型或凭据" aria-label="搜索来源、类型或凭据" @keydown.esc.prevent="clearSpotlight" />
      <span class="spotlight-count" aria-live="polite">{{ spotlightCountLabel }}</span>
      <button v-if="spotlightQuery" type="button" class="spotlight-clear" aria-label="清空搜索" title="清空搜索" @click="clearSpotlight"><X /></button>
    </div>

    <p v-if="loadError" class="err" role="alert">搜索设置加载失败：{{ loadError }}</p>

    <Card title="搜索来源" :subtitle="`共 ${counts.total} 个 · 可用 ${counts.ready} · 停用 ${counts.off} · 拖动或用箭头调整顺序，失败时按顺序切换下一个`" flush>
      <template #icon><Waypoints /></template>
      <template #actions>
        <Badge v-if="savingOrder" tone="blue">正在保存顺序…</Badge>
      </template>
      <div v-if="res.loading.value && !res.data.value" class="pad"><Skeleton v-for="i in 5" :key="i" h="36px" r="8px" /></div>
      <Empty v-else-if="!filteredOrder.length" :title="spotlightQuery ? '没有匹配的来源' : '还没有搜索来源'" :detail="spotlightQuery ? '换个关键词试试。' : '点「新增来源」添加 Tavily、Exa 等 API Key，或使用已有的 OAuth 账户。'">
        <template #icon><SearchX /></template>
        <Btn v-if="!spotlightQuery" variant="primary" @click="startCreate"><Plus /> 添加首个来源</Btn>
        <Btn variant="primary" @click="startCreate"><Plus /> 新增来源</Btn>
      </Empty>
      <ol v-else class="blist">
        <li
          v-for="b in filteredOrder"
          :key="b.id"
          class="brow"
          :class="{ dragging: dragId === b.id, sel: selected === b.id, off: !b.enabled }"
          role="button"
          tabindex="0"
          :aria-label="b.name + '，' + (TYPE_NAME[b.type] || b.type) + '，' + stateOf(b).label + '，按 Enter 打开详情'"
          :draggable="!spotlightActive && !savingOrder"
          @dragstart="onDragStart($event, b)"
          @dragover="onDragOver($event, b)"
          @drop.prevent="onDragEnd"
          @dragend="onDragEnd"
          @click="openBackend(b)"
          @keydown.enter.prevent="openBackend(b)"
          @keydown.space.prevent="openBackend(b)"
        >
          <span class="grip" title="拖动调整顺序"><GripVertical /></span>
          <span class="pos mono">{{ sourcePosition(b.id) + 1 }}</span>
          <span class="main">
            <span class="nm">
              <span class="truncate">{{ b.name }}</span>
              <Badge :tone="stateOf(b).tone" dot>{{ stateOf(b).label }}</Badge>
              <Badge v-if="!b.verified" tone="orange">未验证</Badge>
            </span>
            <span class="meta">{{ TYPE_NAME[b.type] || b.type }} · {{ kindLabel(b.type) }} · {{ credentialText(b) }}</span>
          </span>
          <span class="ops" @click.stop @keydown.stop>
            <Btn size="sm" variant="ghost" icon title="上移" :disabled="spotlightActive || sourcePosition(b.id) === 0 || savingOrder" @click="move(sourcePosition(b.id), -1)"><ArrowUp /></Btn>
            <Btn size="sm" variant="ghost" icon title="下移" :disabled="spotlightActive || sourcePosition(b.id) === order.length - 1 || savingOrder" @click="move(sourcePosition(b.id), 1)"><ArrowDown /></Btn>
            <Btn size="sm" variant="ghost" class="test-btn" title="测试这个来源" @click="openBackend(b)"><FlaskConical /> 测试</Btn>
            <Switch :model-value="b.enabled" :label="b.enabled ? '停用' : '启用'" @update:model-value="(v: boolean) => toggle(b, v)" />
          </span>
          <ChevronRight class="chev" />
        </li>
      </ol>
    </Card>

    <Card title="快速测试" subtitle="选一个来源，输入搜索词即可发起一次真实上游调用。">
      <template #icon><FlaskConical /></template>
      <div class="quick-test">
        <div class="quick-fields">
          <Field label="搜索来源" hint="只调用选中的来源，不会按优先级切换。">
            <Select v-model="quickSourceId" :options="quickSourceOptions" :disabled="!quickSourceOptions.length" searchable />
          </Field>
          <Field label="搜索词" hint="会真实调用该来源，可能消耗额度。">
            <div class="quick-row">
              <TextInput v-model="quickQuery" placeholder="例如：本周 AI 行业新闻" @enter="runQuickSearch" />
              <Btn variant="primary" :loading="quickTesting" :disabled="!quickQuery.trim() || !quickSource" @click="runQuickSearch"><FlaskConical /> 测试搜索</Btn>
            </div>
          </Field>
        </div>
        <div v-if="quickResult" class="quick-result" :class="quickResult.ok ? 'ok' : 'bad'" :role="quickResult.ok ? 'status' : 'alert'" aria-live="polite">
          <component :is="quickResult.ok ? Check : TriangleAlert" />
          <span>{{ quickResult.text }}</span>
        </div>
      </div>
    </Card>

    <div class="stack">
      <Disclosure title="进阶调用设置" summary="工具模式、超时、并发、区域与提取约束">
        <div class="advanced-stack">
      <SettingsSection
        title="调用方式"
        description="客户端在请求里声明搜索工具时，交给谁来执行。"
        :loading="res.loading.value && !d"
        :dirty="modes.dirty.value"
        :saving="modes.saving.value"
        @save="modes.save()"
        @reset="modes.reset()"
      >
        <template v-if="d">
          <div class="modes">
            <Field label="普通 function 工具" :hint="modeHint(d.functionMode)">
              <Segmented v-model="d.functionMode" :options="modeOptions" />
            </Field>
            <Field label="原生 hosted 搜索" :hint="modeHint(d.hostedMode)">
              <Segmented v-model="d.hostedMode" :options="modeOptions" />
            </Field>
          </div>
          <p class="note">「普通 function」指客户端自己定义的 web_search / web_fetch 函数；「原生 hosted」指上游原生搜索工具（如 Anthropic web_search、OpenAI web_search_preview）。</p>
        </template>
      </SettingsSection>

      <SettingsSection
        title="默认参数"
        description="对所有搜索来源生效。"
        :loading="res.loading.value && !d"
        :dirty="params.dirty.value"
        :saving="params.saving.value"
        @save="params.save()"
        @reset="params.reset()"
      >
        <template v-if="d">
          <div class="pgrid">
            <div class="pcol">
              <p class="grp">执行</p>
              <Field inline label="总尝试次数" hint="含首次，失败后按顺序换下一个来源（1–10）">
                <NumberInput v-model="d.maxAttempts" :min="1" :max="10" integer unit="次" />
              </Field>
              <Field inline label="单次超时" hint="一次完整来源调用的上限；OAuth 原生搜索通常更慢（0.1–600）">
                <NumberInput v-model="d.timeoutSeconds" :min="0.1" :max="600" unit="秒" />
              </Field>
              <Field inline label="工具轮数上限" hint="一次对话内最多执行多少轮搜索（1–1000）">
                <NumberInput v-model="d.maxToolRounds" :min="1" :max="1000" integer unit="轮" />
              </Field>
              <p class="grp">返回内容</p>
              <Field inline label="结果数" hint="每次搜索返回的条数（1–20）">
                <NumberInput v-model="d.maxResults" :min="1" :max="20" integer unit="条" />
              </Field>
              <Field inline label="提取字符上限" hint="网页提取最多返回的字符数">
                <NumberInput v-model="d.maxFetchChars" :min="1" :max="10000000" integer unit="字符" />
              </Field>
              <Field inline label="工具并发" hint="同时执行的搜索调用数，0 表示不限">
                <NumberInput v-model="d.maxConcurrentToolCalls" :min="0" :max="1000" integer unit="个" />
              </Field>
            </div>
            <div class="pcol">
              <p class="grp">提取</p>
              <Field inline label="仅提取已知网址" hint="只允许提取先前搜索结果中出现过的网址">
                <Switch v-model="d.requireKnownUrlForFetch" />
              </Field>
              <Field inline label="网址长度上限" hint="超过此长度的网址会被拒绝">
                <NumberInput v-model="d.maxFetchUrlChars" :min="1" :max="100000" integer unit="字符" />
              </Field>
              <Field inline label="最短搜索词" hint="短于此长度的搜索词会被拒绝">
                <NumberInput v-model="d.minQueryChars" :min="1" :max="1000" integer unit="字符" />
              </Field>
              <p class="grp">区域偏好</p>
              <Field inline label="默认语言" hint="例如 zh-CN、en；留空表示不指定">
                <TextInput v-model="d.language" width="140px" placeholder="不指定" mono />
              </Field>
              <Field inline label="默认国家" hint="例如 CN、US；留空表示不指定">
                <TextInput v-model="d.country" width="140px" placeholder="不指定" mono />
              </Field>
              <Field inline label="默认时间范围">
                <Select
                  v-model="d.freshness"
                  width="140px"
                  :options="[
                    { value: '', label: '不限' },
                    { value: 'day', label: '最近一天' },
                    { value: 'week', label: '最近一周' },
                    { value: 'month', label: '最近一月' },
                    { value: 'year', label: '最近一年' },
                  ]"
                />
              </Field>
            </div>
          </div>
        </template>
      </SettingsSection>
        </div>
      </Disclosure>
    </div>

    <SearchActivity />

    <Modal :open="createOpen" title="新增搜索来源" subtitle="来源身份创建后固定，调整顺序不会改变身份。" @close="createOpen = false">
      <div class="cform">
        <Field label="类型" required :error="createErr.type">
          <Select v-model="form.type" :options="typeOptions" />
        </Field>
        <Field label="名称" :hint="`留空使用「${TYPE_NAME[form.type]}」`" :error="createErr.name">
          <TextInput v-model="form.name" :placeholder="TYPE_NAME[form.type]" />
        </Field>
        <template v-if="KEY_TYPES.has(form.type)">
          <Field label="API Key" hint="每行一个，可以稍后在来源详情里追加；保存后不再显示。" :error="createErr.apiKeys">
            <TextArea v-model="form.keys" :rows="3" mono placeholder="每行一个 Key" />
          </Field>
          <Field v-if="form.type !== 'zhipu'" label="接口地址" hint="留空使用默认地址" :error="createErr.endpoint">
            <TextInput v-model="form.endpoint" mono placeholder="默认" />
          </Field>
        </template>
        <p v-else class="note">OAuth 来源使用已登录的 {{ TYPE_NAME[form.type] }} 账户，不需要填写 Key。创建后可以指定使用哪些账户。</p>
      </div>
      <template #footer>
        <Btn variant="ghost" @click="createOpen = false">取消</Btn>
        <Btn variant="primary" :loading="creating" @click="create">创建</Btn>
      </template>
    </Modal>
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
:global(:root[data-theme='light'][data-palette='snow']) .err { border: 1px solid var(--border); }
.spotlight-search {
  position: relative;
  display: flex;
  align-items: center;
  gap: 10px;
  width: min(620px, 100%);
  min-height: 48px;
  margin: -4px auto 4px;
  padding: 0 10px 0 16px;
  border: 0.5px solid color-mix(in srgb, var(--border) 64%, var(--accent) 36%);
  border-radius: 999px;
  background: color-mix(in srgb, var(--surface) 82%, var(--accent-soft) 18%);
  box-shadow: 0 14px 36px color-mix(in srgb, var(--text) 9%, transparent), inset 0 1px 0 color-mix(in srgb, var(--surface-solid) 42%, transparent);
  backdrop-filter: blur(18px);
}
.spotlight-search:focus-within {
  border-color: var(--accent);
  box-shadow: 0 0 0 4px var(--accent-soft), 0 14px 36px color-mix(in srgb, var(--text) 9%, transparent);
}
.spotlight-icon { width: 18px; height: 18px; color: var(--accent); flex-shrink: 0; }
.spotlight-search input {
  flex: 1;
  min-width: 0;
  height: 42px;
  border: 0;
  outline: 0;
  background: transparent;
  color: var(--text);
  font-size: 14px;
}
.spotlight-search input::placeholder { color: var(--text-3); }
.spotlight-count { flex-shrink: 0; padding-inline: 4px; color: var(--text-3); font-size: 11px; font-variant-numeric: tabular-nums; white-space: nowrap; }
.spotlight-clear { display: grid; place-items: center; width: 30px; height: 30px; flex-shrink: 0; border-radius: 999px; color: var(--text-3); }
.spotlight-clear:hover { color: var(--accent); background: var(--accent-soft); }
.spotlight-clear:focus-visible, .brow:focus-visible { outline: 2px solid var(--focus-ring); outline-offset: 3px; }
.spotlight-clear svg { width: 15px; height: 15px; }
.pad {
  display: flex;
  flex-direction: column;
  gap: 8px;
  padding: 12px 14px;
}
.blist {
  list-style: none;
  margin: 0;
  padding: 0;
  display: grid;
  gap: 8px;
}
.brow {
  display: flex;
  align-items: center;
  gap: 10px;
  min-height: 62px;
  padding: 9px 12px 9px 8px;
  border: 0.5px solid color-mix(in srgb, var(--border) 70%, transparent);
  border-radius: 16px;
  background: color-mix(in srgb, var(--surface-raised) 88%, var(--accent-soft) 12%);
  box-shadow: inset 0 1px 0 color-mix(in srgb, var(--surface-solid) 28%, transparent);
  cursor: pointer;
  transition: background 0.15s, border-color 0.15s, transform 0.15s;
}
.brow:last-child {
  border-bottom: 0.5px solid color-mix(in srgb, var(--border) 70%, transparent);
}
.brow:hover {
  background: color-mix(in srgb, var(--surface-raised) 76%, var(--accent-soft) 24%);
  border-color: color-mix(in srgb, var(--accent) 42%, var(--border));
  transform: translateY(-1px);
}
.brow.dragging {
  opacity: 0.5;
  background: var(--fill-2);
}
.brow.sel {
  background: var(--accent-soft);
  border-color: color-mix(in srgb, var(--accent) 52%, var(--border));
}
.brow:focus-visible { transform: translateY(-1px); }
.brow.off .nm > .truncate {
  color: var(--text-2);
}
.grip {
  display: grid;
  place-items: center;
  width: 20px;
  height: 32px;
  color: var(--text-3);
  cursor: grab;
}
.grip svg {
  width: 14px;
  height: 14px;
}
.pos {
  width: 18px;
  font-size: 11.5px;
  color: var(--text-3);
  text-align: right;
}
.main {
  flex: 1;
  min-width: 0;
  display: flex;
  flex-direction: column;
  gap: 2px;
}
.nm {
  display: flex;
  align-items: center;
  gap: 6px;
  min-width: 0;
  font-weight: 550;
}
.meta {
  font-size: 11.5px;
  color: var(--text-3);
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
}
.ops {
  display: flex;
  align-items: center;
  gap: 2px;
  flex-shrink: 0;
}
.ops :deep(.switch) {
  margin-left: 8px;
}
.chev {
  width: 14px;
  height: 14px;
  color: var(--text-3);
  flex-shrink: 0;
}
.stack {
  display: flex;
  flex-direction: column;
  gap: 16px;
}
.advanced-stack {
  display: flex;
  flex-direction: column;
  gap: 18px;
}
.advanced-stack :deep(.sec) { margin: 0; }
.quick-test {
  display: flex;
  flex-direction: column;
  gap: 12px;
  padding: 4px 2px 2px;
}
.quick-fields {
  display: grid;
  grid-template-columns: minmax(180px, 0.8fr) minmax(0, 1.5fr);
  gap: 16px;
  align-items: end;
}
.quick-row {
  display: flex;
  align-items: center;
  gap: 8px;
}
.quick-row :deep(.ctl) { flex: 1; min-width: 0; }
.quick-result {
  display: flex;
  align-items: flex-start;
  gap: 7px;
  padding: 10px 12px;
  border-radius: var(--radius-md);
  font-size: 12.5px;
  line-height: 1.45;
}
.quick-result.ok { color: var(--green); background: color-mix(in srgb, var(--green) 10%, transparent); }
.quick-result.bad { color: var(--red); background: color-mix(in srgb, var(--red) 10%, transparent); }
.quick-result svg { width: 15px; height: 15px; flex: 0 0 auto; margin-top: 1px; }
.modes,
.pgrid {
  display: grid;
  grid-template-columns: minmax(0, 1fr) minmax(0, 1fr);
  gap: 14px 40px;
  align-items: start;
}
.pcol {
  display: flex;
  flex-direction: column;
  gap: 10px;
  min-width: 0;
}
@container (max-width: 980px) {
  .modes,
  .pgrid {
    grid-template-columns: minmax(0, 1fr);
  }
}
.gap {
  margin-top: 14px;
}
.grp {
  margin-top: 6px;
  font-size: 11px;
  font-weight: 650;
  color: var(--text-3);
}
.grp:first-child {
  margin-top: 0;
}
.note {
  margin-top: 12px;
  font-size: 11.5px;
  line-height: 1.55;
  color: var(--text-3);
}
.cform {
  display: flex;
  flex-direction: column;
  gap: 14px;
}
@media (max-width: 767px) {
  .spotlight-search { margin-top: 0; }
  .brow {
    gap: 6px;
    padding: 8px 10px;
  }
  .grip,
  .chev,
  .ops .test-btn {
    display: none;
  }
  .ops :deep(.switch) {
    margin-left: 4px;
  }
  .quick-fields { grid-template-columns: minmax(0, 1fr); gap: 10px; }
  .quick-row { align-items: stretch; flex-direction: column; }
}
.spotlight-search { border-color: color-mix(in srgb, var(--accent-line) 78%, var(--border)); background: color-mix(in srgb, var(--surface-raised) 82%, var(--accent-soft) 18%); box-shadow: 0 16px 34px -24px var(--accent-glow, color-mix(in srgb, var(--accent) 42%, transparent)), inset 0 1px 0 color-mix(in srgb, var(--surface-solid) 68%, transparent); }
.spotlight-icon { color: var(--accent); }
.brow { border-color: color-mix(in srgb, var(--border) 66%, var(--accent) 34%); background: color-mix(in srgb, var(--surface-raised) 82%, var(--accent-soft) 18%); }
.brow:hover, .brow.sel { border-color: color-mix(in srgb, var(--accent) 58%, var(--border)); background: color-mix(in srgb, var(--accent-soft) 72%, var(--surface-raised)); }
.pos { display: grid; place-items: center; width: 24px; height: 24px; border-radius: 8px; color: var(--accent); background: color-mix(in srgb, var(--accent-soft) 78%, transparent); font-weight: 700; }
.ops { padding: 4px 6px; border: 1px solid color-mix(in srgb, var(--border) 74%, var(--accent)); border-radius: 999px; background: color-mix(in srgb, var(--surface) 72%, transparent); }
.brow.off { opacity: .7; }
.spotlight-search, .brow, .quick-result { border-radius: 14px; }
:global(:root[data-theme='light'][data-palette='snow']) .brow { border: 1px solid var(--border); }
</style>
