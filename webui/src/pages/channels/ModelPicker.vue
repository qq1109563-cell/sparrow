<script setup lang="ts">
import { computed, onMounted, ref, watch } from 'vue'
import { CloudDownload, Plus } from '@lucide/vue'
import { promptText } from '@/stores/dialogs'
import Btn from '@/components/ui/Btn.vue'
import CheckList from '@/components/ui/CheckList.vue'
import TextInput from '@/components/ui/TextInput.vue'
import { parseModelsInput, type DiscoveryResult, type ModelPair, type OpOutcome } from './meta'

const props = defineProps<{
  modelValue: ModelPair[]
  discover?: (() => Promise<OpOutcome<DiscoveryResult>>) | null
  staticModels?: string[]
  autoDiscover?: boolean
  resetKey?: string | number
}>()
const emit = defineEmits<{ 'update:modelValue': [value: ModelPair[]] }>()

const discovered = ref<string[]>([])
const extra = ref<string[]>([])
const discovering = ref(false)
const note = ref<{ tone: 'ok' | 'warn'; text: string } | null>(null)
const manual = ref('')
const manualError = ref('')
let discoverySequence = 0

function resetPickerState(): void {
  discoverySequence += 1
  discovered.value = []
  extra.value = []
  discovering.value = false
  note.value = null
  manual.value = ''
  manualError.value = ''
}

watch(() => props.resetKey, resetPickerState)
watch(() => props.discover, resetPickerState)

const aliasOf = computed(() => Object.fromEntries(props.modelValue.map((m) => [m.real, m.alias])))
const options = computed(() => {
  const seen = new Set<string>()
  const out: { value: string; hint?: string }[] = []
  const add = (v: string, hint?: string) => {
    if (!v || seen.has(v)) return
    seen.add(v)
    out.push({ value: v, hint })
  }
  for (const m of props.modelValue) add(m.real)
  for (const v of discovered.value) add(v)
  for (const v of props.staticModels || []) add(v, '内置参考')
  for (const v of extra.value) add(v, '手动添加')
  return out.map((o) => ({ ...o, hint: aliasOf.value[o.value] && aliasOf.value[o.value] !== o.value ? `别名：${aliasOf.value[o.value]}` : o.hint }))
})
const selected = computed(() => props.modelValue.map((m) => m.real))

function setSelected(reals: string[]): void {
  emit(
    'update:modelValue',
    reals.map((r) => ({ real: r, alias: aliasOf.value[r] || r })),
  )
}

async function runDiscover(): Promise<void> {
  if (!props.discover) return
  const sequence = ++discoverySequence
  discovering.value = true
  note.value = null
  let out: OpOutcome<DiscoveryResult>
  try {
    out = await props.discover()
  } catch (err) {
    if (sequence !== discoverySequence) return
    discovering.value = false
    note.value = { tone: 'warn', text: '自动获取模型失败（' + (err instanceof Error ? err.message : '请求失败') + '），请手动添加模型。' }
    return
  }
  if (sequence !== discoverySequence) return
  discovering.value = false
  if (out.ok && out.result?.models?.length) {
    discovered.value = out.result.models
    note.value = { tone: 'ok', text: `已从上游获取 ${out.result.models.length} 个模型` }
  } else {
    const reason = out.error || out.result?.error || '上游未返回可用模型'
    note.value = {
      tone: 'warn',
      text: props.staticModels?.length
        ? `实时模型列表获取失败（${reason}）。当前显示 ${props.staticModels.length} 个内置参考模型，可能不是最新版本，也可以手动添加。`
        : `自动获取模型失败（${reason}），请手动添加模型。`,
    }
  }
}

function addManual(): void {
  manualError.value = ''
  const items = parseModelsInput(manual.value)
  if (!items.length) {
    manualError.value = '请输入模型名'
    return
  }
  const next = [...props.modelValue]
  for (const it of items) {
    const at = next.findIndex((m) => m.real === it.real)
    if (at >= 0) next[at] = it
    else next.push(it)
  }
  const aliases = next.map((m) => m.alias)
  if (new Set(aliases).size !== aliases.length) {
    manualError.value = '别名不能重复'
    return
  }
  emit('update:modelValue', next)
  extra.value = [...new Set([...extra.value, ...items.map((it) => it.real)])]
  manual.value = ''
}

async function editAlias(m: ModelPair): Promise<void> {
  const v = await promptText({
    title: '设置别名',
    detail: `下游客户端按别名请求时，会以 ${m.real} 发往上游。留空表示与真实名相同。`,
    label: '别名',
    initial: m.alias === m.real ? '' : m.alias,
    placeholder: m.real,
    mono: true,
    validate: (text) => {
      const alias = text.trim() || m.real
      return props.modelValue.some((x) => x.real !== m.real && x.alias === alias) ? `别名 ${alias} 已被其他模型使用` : null
    },
  })
  if (v === null) return
  const alias = v.trim() || m.real
  emit(
    'update:modelValue',
    props.modelValue.map((x) => (x.real === m.real ? { real: x.real, alias } : x)),
  )
}

onMounted(() => {
  if (props.autoDiscover && props.discover) runDiscover()
})
</script>

<template>
  <div class="mp">
    <div v-if="discover" class="disc">
      <Btn size="sm" :loading="discovering" @click="runDiscover"><CloudDownload /> {{ discovered.length ? '重新获取' : '从上游获取模型' }}</Btn>
      <span v-if="discovering" class="faint small">正在获取模型列表…</span>
      <span v-else-if="note" class="discovery-note small" :class="note.tone === 'ok' ? 'ok' : 'warn'" role="status" aria-live="polite">{{ note.text }}</span>
      <span v-else-if="staticModels?.length" class="discovery-note faint small">已列出 {{ staticModels.length }} 个内置参考模型</span>
      <span class="selection-pill">已选 {{ modelValue.length }}</span>
    </div>
    <section class="picker-section">
      <div class="section-head">
        <div>
          <p class="section-title">可用模型</p>
          <p class="section-subtitle">搜索后可用全选或清空快速调整当前结果。</p>
        </div>
        <span class="section-count">{{ options.length }} 个可用</span>
      </div>
      <CheckList :model-value="selected" :options="options" max-height="260px" empty-text="还没有模型，可从上游获取或手动添加" @update:model-value="setSelected" />
    </section>
    <section class="manual-section">
      <div class="section-head">
        <div>
          <p class="section-title">手动添加</p>
          <p class="section-subtitle">支持真实名:别名，多个模型用逗号分隔。</p>
        </div>
        <Plus class="section-icon" aria-hidden="true" />
      </div>
      <div class="manual glass-row">
        <TextInput v-model="manual" mono placeholder="真实名[:别名]，多个用逗号分隔" aria-label="手动添加模型" @enter="addManual" />
        <Btn size="md" @click="addManual"><Plus /> 添加模型</Btn>
      </div>
    </section>
    <p v-if="manualError" class="err" role="alert">{{ manualError }}</p>
    <div v-if="modelValue.length" class="sel">
      <div class="selected-head">
        <p class="section-title">已选模型</p>
        <p class="faint small">点击模型可设置别名</p>
      </div>
      <p class="faint small selected-help">下游按别名请求，发往上游时使用真实名。</p>
      <div class="selected-list">
        <button v-for="m in modelValue" :key="m.real" type="button" class="selected-row" @click="editAlias(m)">
          <span class="model-dot" />
          <span class="model-real mono truncate">{{ m.real }}</span>
          <span v-if="m.alias !== m.real" class="alias-pill mono truncate">{{ m.alias }}</span>
          <span v-else class="alias-pill neutral">原名</span>
        </button>
      </div>
    </div>
  </div>
</template>

<style scoped>
.mp {
  display: flex;
  flex-direction: column;
  gap: 10px;
  min-width: 0;
}
.picker-section,
.manual-section {
  display: flex;
  flex-direction: column;
  gap: 8px;
}
.manual-section {
  padding-top: 2px;
}
.section-head,
.selected-head {
  display: flex;
  align-items: flex-start;
  justify-content: space-between;
  gap: 10px;
}
.section-title {
  margin: 0;
  color: var(--text-1);
  font-size: 12.5px;
  font-weight: 650;
}
.section-subtitle {
  margin: 3px 0 0;
  color: var(--text-3);
  font-size: 11.5px;
  line-height: 1.45;
}
.section-count {
  flex: 0 0 auto;
  padding: 3px 8px;
  border: 1px solid color-mix(in srgb, var(--accent-line) 70%, var(--hairline));
  border-radius: var(--radius-pill);
  color: var(--accent);
  background: color-mix(in srgb, var(--accent-soft) 70%, var(--rome-glass));
  font-size: 10.5px;
  white-space: nowrap;
}
.section-icon {
  width: 15px;
  height: 15px;
  flex: 0 0 auto;
  color: var(--accent);
}
.disc {
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  gap: 8px;
  min-height: 32px;
}
.discovery-note {
  flex: 1 1 220px;
  min-width: 0;
  line-height: 1.45;
}
.discovery-note.ok {
  color: var(--green);
}
.discovery-note.warn {
  color: var(--orange);
}
.selection-pill {
  padding: 4px 9px;
  border-radius: var(--radius-pill);
  color: var(--accent);
  background: color-mix(in srgb, var(--accent-soft) 78%, var(--rome-glass));
  box-shadow: inset 0 1px 0 var(--rome-glass-highlight);
  font-size: 11px;
  white-space: nowrap;
}
.small {
  font-size: 12px;
  line-height: 1.5;
}
.manual {
  display: flex;
  gap: 8px;
}
.glass-row {
  padding: 8px;
  border: 1px solid color-mix(in srgb, var(--rome-glass-border) 78%, var(--hairline));
  border-radius: var(--radius-md);
  background: color-mix(in srgb, var(--rome-glass) 92%, transparent);
  box-shadow: inset 0 1px 0 var(--rome-glass-highlight), 0 8px 20px color-mix(in srgb, var(--accent) 8%, transparent);
  backdrop-filter: var(--glass-blur);
}
.manual :deep(.ctl) {
  flex: 1;
}
.err {
  font-size: 11.5px;
  color: var(--red);
}
.sel {
  display: flex;
  flex-direction: column;
  gap: 6px;
  padding-top: 2px;
}
.selected-help {
  margin: -2px 0 0;
}
.selected-list {
  display: flex;
  flex-wrap: wrap;
  gap: 5px;
  max-height: 120px;
  overflow-y: auto;
}
.selected-row {
  display: flex;
  align-items: center;
  gap: 7px;
  width: 100%;
  min-height: 32px;
  padding: 4px 8px;
  border: 1px solid color-mix(in srgb, var(--rome-glass-border) 62%, transparent);
  border-radius: var(--radius-xs);
  text-align: left;
  background: color-mix(in srgb, var(--rome-glass) 58%, var(--fill-3));
  box-shadow: inset 0 1px 0 color-mix(in srgb, var(--rome-glass-highlight) 68%, transparent);
}
.selected-row:hover {
  border-color: var(--accent-line);
  background: color-mix(in srgb, var(--accent-soft) 72%, var(--rome-glass));
}
.selected-row:focus-visible,
.manual :deep(button):focus-visible,
.disc :deep(button):focus-visible {
  outline: 2px solid var(--focus-ring);
  outline-offset: 2px;
  box-shadow: 0 0 0 3px var(--accent-glow, color-mix(in srgb, var(--focus-ring) 18%, transparent));
}
.model-dot {
  width: 6px;
  height: 6px;
  flex: 0 0 auto;
  border-radius: 50%;
  background: var(--green);
}
.model-real {
  flex: 1;
  min-width: 0;
  font-size: 11.5px;
}
.alias-pill {
  max-width: 42%;
  padding: 3px 7px;
  border-radius: var(--radius-pill);
  color: var(--accent);
  background: color-mix(in srgb, var(--accent-soft) 78%, var(--rome-glass));
  font-size: 10.5px;
}
.alias-pill.neutral {
  color: var(--text-3);
  background: var(--fill-2);
}
.mp :deep(.cl) {
  border-color: color-mix(in srgb, var(--rome-glass-border) 82%, var(--hairline));
  background: color-mix(in srgb, var(--rome-glass) 88%, var(--surface));
  box-shadow: inset 0 1px 0 var(--rome-glass-highlight), 0 8px 20px color-mix(in srgb, var(--accent) 8%, transparent);
}
.mp :deep(.bar) {
  background: color-mix(in srgb, var(--rome-glass) 72%, var(--surface-sunken));
  border-bottom-color: color-mix(in srgb, var(--rome-glass-border) 82%, var(--hairline));
}
.mp :deep(.search) {
  border-color: color-mix(in srgb, var(--rome-glass-border) 86%, var(--border-strong));
  background: color-mix(in srgb, var(--rome-glass) 72%, var(--bg-elev));
}
.mp :deep(.search:focus-within) {
  border-color: var(--focus-ring);
  box-shadow: 0 0 0 3px var(--accent-glow, color-mix(in srgb, var(--focus-ring) 18%, transparent));
}
.mp :deep(.item.on) {
  background: color-mix(in srgb, var(--accent-soft) 72%, var(--rome-glass));
}
.mp :deep(.on .box) {
  background: var(--accent);
  border-color: var(--accent-line);
  box-shadow: 0 3px 8px var(--accent-glow, color-mix(in srgb, var(--accent) 22%, transparent));
}
.mp :deep(.bar) {
  flex-wrap: wrap;
}
.mp :deep(.bar button) {
  min-height: 27px;
  padding-inline: 9px;
  border: 1px solid transparent;
  color: var(--accent);
}
.mp :deep(.bar button:hover) {
  border-color: var(--accent-line);
  background: color-mix(in srgb, var(--accent-soft) 64%, var(--rome-glass));
}
@media (max-width: 520px) {
  .manual {
    flex-direction: column;
  }
  .manual :deep(button) {
    width: 100%;
    justify-content: center;
  }
  .discovery-note {
    flex-basis: 100%;
  }
}
:root[data-theme='dark'] .glass-row {
  background: color-mix(in srgb, var(--rome-glass) 84%, var(--surface-solid));
}
</style>
