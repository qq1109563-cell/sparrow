<script setup lang="ts">
import { computed, ref, watch } from 'vue'
import { api, enc } from '@/api/client'
import type { Operation } from '@/api/operations'
import { toast } from '@/stores/ui'
import { errorDetail, errorTitle } from '@/utils/errors'
import Btn from '@/components/ui/Btn.vue'
import Modal from '@/components/ui/Modal.vue'
import ModelPicker from './ModelPicker.vue'
import { runOperation, type Channel, type DiscoveryResult, type ModelPair } from './meta'

const props = defineProps<{ open: boolean; channel: Channel }>()
const emit = defineEmits<{ close: []; saved: [channel: Channel] }>()

const models = ref<ModelPair[]>([])
const saving = ref(false)
const pickerKey = ref(0)

watch(
  [() => props.open, () => props.channel.id],
  ([o]) => {
    if (o) {
      models.value = props.channel.models.map((m) => ({ real: m.real, alias: m.alias }))
      pickerKey.value++
    }
  },
  { immediate: true },
)

const dupAlias = computed(() => new Set(models.value.map((m) => m.alias)).size !== models.value.length)
const changed = computed(() => JSON.stringify(models.value) !== JSON.stringify(props.channel.models.map((m) => ({ real: m.real, alias: m.alias }))))

function discover() {
  return runOperation<DiscoveryResult>(() => api.post<Operation>('/channel-model-discoveries', { source: 'existing', channelId: props.channel.id }))
}

async function save(): Promise<void> {
  saving.value = true
  try {
    const res = await api.patch<Channel>(`/channels/${enc(props.channel.id)}`, { models: models.value }, { ifMatch: props.channel.revision })
    toast(`模型列表已更新（${models.value.length} 个）`, 'success')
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
  <Modal :open="open" title="管理模型" :subtitle="channel.name" width="lg" :dismissible="!saving" @close="emit('close')">
    <section class="group" :inert="saving || undefined">
      <div class="group-head">
        <div>
          <p class="group-title">模型路由</p>
          <p class="group-subtitle">选择上游模型，并按需设置下游别名。</p>
        </div>
        <span class="count"><strong>{{ models.length }}</strong> 个已选</span>
      </div>
      <ModelPicker :key="pickerKey" v-model="models" :reset-key="pickerKey" :discover="discover" />
      <p v-if="!models.length" class="err">至少保留一个模型</p>
      <p v-else-if="dupAlias" class="err">别名不能重复</p>
    </section>
    <template #footer>
      <Btn variant="ghost" :disabled="saving" @click="emit('close')">取消</Btn>
      <Btn variant="primary" :loading="saving" :disabled="!models.length || dupAlias || !changed" @click="save">保存（{{ models.length }} 个）</Btn>
    </template>
  </Modal>
</template>

<style scoped>
.err {
  margin-top: 8px;
  font-size: 12px;
  color: var(--red);
}
.group {
  padding: 14px;
  border: 1px solid color-mix(in srgb, var(--rome-glass-border) 78%, var(--hairline));
  border-radius: var(--radius-lg);
  background: color-mix(in srgb, var(--rome-glass) 92%, transparent);
  box-shadow: inset 0 1px 0 var(--rome-glass-highlight), 0 12px 28px color-mix(in srgb, var(--accent) 10%, transparent);
  backdrop-filter: var(--glass-blur);
}
.group-head {
  display: flex;
  align-items: flex-start;
  justify-content: space-between;
  gap: 12px;
  margin-bottom: 12px;
}
.group-title {
  margin: 0;
  font-size: 13px;
  font-weight: 650;
}
.group-subtitle {
  margin: 4px 0 0;
  color: var(--text-3);
  font-size: 12px;
}
.count {
  padding: 4px 8px;
  border-radius: var(--radius-pill);
  color: var(--accent);
  background: color-mix(in srgb, var(--accent-soft) 78%, var(--rome-glass));
  font-size: 11px;
  white-space: nowrap;
}
.count strong {
  font-size: 13px;
  font-weight: 700;
}
.group :deep(.cl) {
  border-color: color-mix(in srgb, var(--rome-glass-border) 82%, var(--hairline));
  background: color-mix(in srgb, var(--rome-glass) 88%, var(--surface));
  box-shadow: inset 0 1px 0 var(--rome-glass-highlight), 0 8px 20px color-mix(in srgb, var(--accent) 8%, transparent);
}
</style>
