<script setup lang="ts">
import { computed, ref, watch } from 'vue'
import { api, ApiError, enc, type Schemas } from '@/api/client'
import { toast } from '@/stores/ui'
import { confirmAction } from '@/stores/dialogs'
import { errorDetail, errorTitle } from '@/utils/errors'
import Modal from '@/components/ui/Modal.vue'
import Btn from '@/components/ui/Btn.vue'
import CheckList from '@/components/ui/CheckList.vue'
import Skeleton from '@/components/ui/Skeleton.vue'
import OrderEditor from './OrderEditor.vue'

// Pick several models, sort the union of their channels once and save it to all of them
// (bulkReplaceModelChannelOrders). The server keeps only the channels each model supports.

type OrderData = Schemas['OrderData']

const props = defineProps<{
  open: boolean
  models: { value: string; hint?: string }[]
  globalOrder: string[]
  revision: string
  initial?: string[]
}>()
const emit = defineEmits<{ close: []; saved: [revision: string] }>()

const step = ref<1 | 2>(1)
const selected = ref<string[]>([])
const union = ref<string[]>([])
const draft = ref<string[]>([])
const editor = ref<InstanceType<typeof OrderEditor> | null>(null)
const loading = ref(false)
const saving = ref(false)
const rev = ref('')
const loadError = ref('')

watch(
  () => props.open,
  (o) => {
    loadSeq++
    loading.value = false
    if (!o) return
    step.value = 1
    selected.value = [...(props.initial || [])]
    union.value = []
    rev.value = props.revision
    loadError.value = ''
  },
)

let loadSeq = 0

async function next(): Promise<void> {
  const mine = ++loadSeq
  const chosen = [...selected.value]
  loadError.value = ''
  loading.value = true
  step.value = 2
  try {
    const orders = await Promise.all(
      chosen.map((m) => api.get<OrderData>(`/load-balancing/model-orders/${enc(m)}`).then((r) => r.data).catch(() => null)),
    )
    if (mine !== loadSeq || !props.open || step.value !== 2) return
    const set = new Set<string>()
    for (const o of orders) if (o) o.order.forEach((k) => set.add(k))
    const rank = new Map(props.globalOrder.map((k, i) => [k, i]))
    union.value = [...set].sort((a, b) => (rank.get(a) ?? 1e6) - (rank.get(b) ?? 1e6))
    draft.value = [...union.value]
    const r = orders.find((o) => o)?.revision
    if (r) rev.value = r
  } catch (err) {
    if (mine !== loadSeq || !props.open) return
    step.value = 1
    loadError.value = errorTitle(err)
  } finally {
    if (mine === loadSeq) loading.value = false
  }
}

async function save(): Promise<void> {
  saving.value = true
  try {
    const res = await api.put<Schemas['BulkOrderData']>('/load-balancing/model-orders', { modelIds: selected.value, order: draft.value }, { ifMatch: rev.value })
    toast(`已保存 ${selected.value.length} 个模型的专属顺序`, 'success')
    emit('saved', res.data.revision)
  } catch (err) {
    if (err instanceof ApiError && err.code === 'REVISION_CONFLICT') toast('负载均衡配置已在别处被修改', 'warning', '请关闭后刷新再试。', 7000)
    else toast(errorTitle(err), 'error', errorDetail(err), 7000)
  } finally {
    saving.value = false
  }
}

const options = computed(() => props.models.map((m) => ({ value: m.value, label: m.value, hint: m.hint })))

const dirty = computed(() => step.value === 2 && Boolean(editor.value?.dirty))
async function confirmDiscard(): Promise<boolean> {
  if (!dirty.value) return true
  return confirmAction({ title: '放弃未保存的顺序？', detail: '第 2 步的渠道顺序调整还没有保存。', confirmText: '放弃', danger: true })
}
async function closeModal(): Promise<void> {
  if (await confirmDiscard()) {
    loadSeq++
    loading.value = false
    emit('close')
  }
}
async function previousStep(): Promise<void> {
  if (await confirmDiscard()) {
    loadSeq++
    loading.value = false
    step.value = 1
  }
}
</script>

<template>
  <Modal :open="open" :title="step === 1 ? '批量设置模型专属顺序 · 选择模型' : `批量设置 · 已选 ${selected.length} 个模型`" width="lg" @close="closeModal">
    <div v-if="step === 1" class="body">
      <div class="steps"><span class="step active"><b>01</b> 选择模型</span><span class="step-line" /><span class="step"><b>02</b> 调整顺序</span></div>
      <p class="explain">选好模型后，会把这些模型可用的渠道合在一起排序，一次保存到所有所选模型。保存时每个模型只保留它真正支持的渠道。</p>
      <p v-if="loadError" class="form-error" role="alert">{{ loadError }}</p>
      <CheckList v-model="selected" :options="options" max-height="380px" empty-text="没有可选的模型" />
    </div>
    <div v-else class="body">
      <div class="steps"><span class="step done"><b>01</b> 已选模型</span><span class="step-line active" /><span class="step active"><b>02</b> 调整顺序</span></div>
      <p class="explain">拖动或用箭头调整顺序。越靠前越优先使用。</p>
      <div v-if="loading" class="sk"><Skeleton v-for="i in 5" :key="i" h="36px" r="8px" /></div>
      <OrderEditor ref="editor" v-else :order="union" hide-footer empty-text="所选模型没有可用的渠道。" @change="(o: string[]) => (draft = o)" />
    </div>
    <template #footer>
      <template v-if="step === 1">
        <Btn variant="ghost" @click="closeModal">取消</Btn>
        <Btn variant="primary" :disabled="!selected.length" @click="next">下一步（{{ selected.length }}）</Btn>
      </template>
      <template v-else>
        <Btn variant="ghost" :disabled="saving" @click="previousStep">上一步</Btn>
        <Btn variant="primary" :loading="saving" :disabled="loading || !draft.length" @click="save">保存到 {{ selected.length }} 个模型</Btn>
      </template>
    </template>
  </Modal>
</template>

<style scoped>
.body {
  display: flex;
  flex-direction: column;
  gap: 12px;
  container-type: inline-size;
  padding: 2px;
}
.steps {
  display: flex;
  align-items: center;
  gap: 8px;
  padding: 2px 0 4px;
}
.step {
  display: inline-flex;
  align-items: center;
  gap: 6px;
  color: var(--text-3);
  font-size: 11.5px;
  font-weight: 600;
}
.step b {
  display: grid;
  place-items: center;
  width: 24px;
  height: 24px;
  border-radius: 9px;
  color: var(--text-2);
  background: var(--fill-2);
  font-family: var(--font-mono);
  font-size: 10px;
}
.step.active {
  color: var(--accent);
}
.step.active b,
.step.done b {
  color: var(--rome-primary-contrast);
  background: var(--rome-primary-solid);
}
.step-line {
  flex: 1;
  height: 1px;
  background: var(--hairline);
}
.step-line.active {
  background: color-mix(in srgb, var(--accent) 45%, var(--hairline));
}
.explain {
  font-size: 12.5px;
  color: var(--text-2);
  line-height: 1.6;
}
.form-error {
  margin: 0;
  padding: 9px 11px;
  border: 1px solid color-mix(in srgb, var(--red) 32%, var(--hairline));
  border-radius: 12px;
  color: var(--red);
  background: color-mix(in srgb, var(--red) 10%, var(--surface-raised));
  font-size: 12px;
  line-height: 1.5;
}
.sk {
  display: flex;
  flex-direction: column;
  gap: 6px;
}
@media (max-width: 560px) {
  .body {
    gap: 10px;
  }
  .steps {
    gap: 5px;
  }
  .step {
    min-width: 0;
    flex: 1;
    font-size: 11px;
  }
  .step b {
    flex-shrink: 0;
    width: 22px;
    height: 22px;
  }
  .step-line {
    flex: 0 1 24px;
  }
  .explain {
    font-size: 12px;
  }
}
@media (prefers-reduced-transparency: reduce) {
  .form-error {
    background: var(--surface-raised);
  }
}
</style>
