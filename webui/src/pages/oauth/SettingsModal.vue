<script setup lang="ts">
import { computed, watch } from 'vue'
import type { Schemas } from '@/api/client'
import { useResource } from '@/composables/useResource'
import { confirmAction } from '@/stores/dialogs'
import Disclosure from '@/components/ui/Disclosure.vue'
import Field from '@/components/ui/Field.vue'
import Modal from '@/components/ui/Modal.vue'
import NumberInput from '@/components/ui/NumberInput.vue'
import Segmented from '@/components/ui/Segmented.vue'
import SettingsSection from '@/components/ui/SettingsSection.vue'
import Switch from '@/components/ui/Switch.vue'
import { errorTitle } from '@/utils/errors'

type OAuthSettings = Schemas['OAuthSettingsData']

const props = defineProps<{ open: boolean }>()
const emit = defineEmits<{ close: [] }>()

const settings = useResource<OAuthSettings>('/oauth/settings', { immediate: false, successText: 'OAuth 设置已保存' })

watch(
  () => props.open,
  (o) => {
    if (o) {
      settings.load()
    }
  },
  { immediate: true },
)

const s = computed(() => settings.draft.value)

async function close(): Promise<void> {
  if (settings.saving.value) return
  if (settings.dirty.value) {
    const ok = await confirmAction({
      title: '放弃未保存的 OAuth 设置？',
      detail: '当前修改尚未保存，关闭后将丢失这些改动。',
      confirmText: '放弃修改',
      danger: true,
    })
    if (!ok) return
    settings.reset()
  }
  emit('close')
}
</script>

<template>
  <Modal :open="open" title="OAuth 设置" subtitle="对全部 OAuth 账号生效" width="md" :dismissible="!settings.saving.value" @close="close">
    <div class="stack">
      <SettingsSection
        title="额度监控与请求伪装"
        description="定时检查每个账号的官方额度，达到阈值自动暂停，恢复后自动启用。"
        :dirty="settings.dirty.value"
        :saving="settings.saving.value"
        :loading="settings.loading.value && !s"
        :error="settings.error.value ? errorTitle(settings.error.value) : ''"
        @save="settings.save()"
        @reset="settings.reset()"
      >
        <template v-if="s">
          <Field label="额度监控" hint="定时读取账号用量；支持的额度达到阈值时会暂停对应账号或模型池，后续根据可确认的用量和调度状态处理。" inline>
            <Switch v-model="s.quotaMonitor.enabled" label="额度监控" />
          </Field>
          <Disclosure title="高级选项" summary="检查间隔、暂停阈值与请求伪装">
            <Field label="检查间隔" hint="10 ~ 86400 秒。建议不少于 60 秒。" inline>
              <NumberInput v-model="s.quotaMonitor.intervalSeconds" :min="10" :max="86400" integer unit="秒" />
            </Field>
            <Field label="暂停阈值" hint="已用比例达到这个值就暂停账号。" inline>
              <NumberInput v-model="s.quotaMonitor.thresholdPercent" :min="1" :max="100" unit="%" />
            </Field>
            <Field label="CCH 模式" hint="控制是否为普通请求生成校验。" inline>
              <Segmented
                v-model="s.cchMode"
                :options="[
                  { value: 'disabled', label: '关闭' },
                  { value: 'dynamic', label: '动态伪装' },
                ]"
                size="sm"
              />
            </Field>
            <Field label="Antigravity 指纹伪装" hint="请求使用与官方客户端一致的 TLS 指纹。" inline>
              <Switch v-model="s.antigravityTlsFingerprintEnabled" label="Antigravity 指纹伪装" />
            </Field>
          </Disclosure>
        </template>
      </SettingsSection>

    </div>
  </Modal>
</template>

<style scoped>
.stack {
  display: flex;
  flex-direction: column;
  gap: 14px;
}
.stack :deep(.sec) {
  border: 1px solid var(--glass-border);
  border-radius: var(--radius-lg);
  background: var(--glass-bg);
  box-shadow: var(--glass-specular), var(--shadow-sm);
  backdrop-filter: var(--glass-blur);
  -webkit-backdrop-filter: var(--glass-blur);
}
.stack :deep(.sec > *) {
  position: relative;
}
.stack :deep(.sec:hover) {
  box-shadow: var(--glass-specular), var(--shadow-md);
}
.stack :deep(.field),
.stack :deep(.settings-row) {
  min-width: 0;
}
@media (max-width: 560px) {
  .stack { gap: 10px; }
  .stack :deep(.sec) { border-radius: var(--radius-md); }
  .stack :deep(.field) { align-items: stretch; }
}


/* Rome glass alignment. */
:deep(.faint),
.faint { color: var(--text-2); }
:deep(.modal) { border-color: color-mix(in srgb, var(--accent) 24%, var(--glass-border)); }
.stack :deep(.sec) { border-color: color-mix(in srgb, var(--accent) 18%, var(--glass-border)); }
</style>
