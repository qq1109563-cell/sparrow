<script setup lang="ts">
import { computed, ref, watch } from 'vue'
import { api, enc } from '@/api/client'
import { toast } from '@/stores/ui'
import { errorDetail, errorTitle } from '@/utils/errors'
import Btn from '@/components/ui/Btn.vue'
import CheckList from '@/components/ui/CheckList.vue'
import Modal from '@/components/ui/Modal.vue'
import Skeleton from '@/components/ui/Skeleton.vue'
import { loadModelOptions, type ApiKey } from './meta'

const props = defineProps<{ open: boolean; k: ApiKey }>()
const emit = defineEmits<{ close: []; saved: [key: ApiKey] }>()

const options = ref<{ value: string; hint?: string }[] | null>(null)
const loadError = ref('')
const selected = ref<string[]>([])
const saving = ref(false)
const listKey = ref(0)

watch(
  () => props.open,
  async (o) => {
    if (!o) return
    listKey.value += 1
    selected.value = [...props.k.allowedModels]
    options.value = null
    loadError.value = ''
    try {
      options.value = await loadModelOptions()
    } catch (err) {
      loadError.value = errorTitle(err)
      options.value = []
    }
  },
)

const allOptions = computed(() => {
  const base = options.value || []
  const known = new Set(base.map((o) => o.value))
  const missing = props.k.allowedModels.filter((m) => !known.has(m)).map((m) => ({ value: m, hint: '当前不可用（已保留）' }))
  return [...missing, ...base]
})

async function save(): Promise<void> {
  saving.value = true
  try {
    const res = await api.patch<ApiKey>(`/api-keys/${enc(props.k.keyId)}`, { allowedModels: selected.value }, { ifMatch: props.k.revision })
    toast(selected.value.length ? `已允许 ${selected.value.length} 个模型` : '已设为不限制模型', 'success')
    emit('saved', res.data)
    emit('close')
  } catch (err) {
    toast(errorTitle(err), 'error', errorDetail(err), 7000)
  } finally {
    saving.value = false
  }
}
</script>

<template>
  <Modal :open="open" title="允许使用的模型" :subtitle="k.name" width="md" :dismissible="!saving" @close="emit('close')">
    <p class="lead">勾选这个 Key 能调用的模型。<b>一个都不选表示不限制</b>。图片、视频接口还需要单独开启对应权限。</p>
    <p v-if="loadError" class="c-red small">模型列表加载失败：{{ loadError }}</p>
    <Skeleton v-if="!options" h="260px" r="10px" />
    <CheckList v-else :key="listKey" v-model="selected" :options="allOptions" max-height="340px" empty-text="当前没有可用模型，请先添加渠道或 OAuth 账号" />
    <template #footer>
      <Btn variant="ghost" :disabled="saving" @click="emit('close')">取消</Btn>
      <Btn variant="primary" :loading="saving" :disabled="!options" @click="save">{{ selected.length ? `保存（${selected.length} 个）` : '保存（不限制）' }}</Btn>
    </template>
  </Modal>
</template>

<style scoped>
.lead {
  margin-bottom: 10px;
  font-size: 12.5px;
  line-height: 1.6;
  color: var(--text-2);
}
.lead b { color: var(--text); }
.small {
  font-size: 12px;
  margin-bottom: 8px;
}
.lead {
  padding: 10px 12px;
  border-radius: 12px;
  background: color-mix(in srgb, var(--accent-soft) 58%, var(--surface));
}
:deep(.cl) { border-color: color-mix(in srgb, var(--accent-line) 52%, var(--rome-glass-border)); background: color-mix(in srgb, var(--rome-glass) 78%, var(--surface-sunken)); }
:deep(.cl .bar) { flex-wrap: wrap; background: color-mix(in srgb, var(--rome-glass) 82%, var(--surface-sunken)); }
:deep(.cl .count) { color: var(--text); background: color-mix(in srgb, var(--accent) 18%, var(--rome-glass)); border: 1px solid color-mix(in srgb, var(--accent-line) 56%, var(--rome-glass-border)); font-weight: 650; }
:deep(.cl .bar button) { color: var(--text-2); background: color-mix(in srgb, var(--rome-glass-highlight) 36%, transparent); }
:deep(.cl .bar button:hover) { color: var(--accent); background: color-mix(in srgb, var(--accent) 16%, var(--rome-glass)); }
:deep(.cl .item) { border: 1px solid transparent; }
:deep(.cl .item:hover:not(:disabled)) { border-color: color-mix(in srgb, var(--accent-line) 36%, transparent); background: color-mix(in srgb, var(--accent-soft) 72%, var(--rome-glass)); }
:deep(.cl .item:focus-visible) { outline: 2px solid var(--accent); outline-offset: -2px; box-shadow: 0 0 0 3px color-mix(in srgb, var(--accent) 20%, transparent); }
@media (max-width: 560px) { :deep(.cl .bar button) { flex: 1 1 auto; } }
</style>
