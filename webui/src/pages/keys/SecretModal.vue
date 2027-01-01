<script setup lang="ts">
import { ref, watch } from 'vue'
import { ShieldAlert } from '@lucide/vue'
import Btn from '@/components/ui/Btn.vue'
import CopyText from '@/components/ui/CopyText.vue'
import Modal from '@/components/ui/Modal.vue'
import ConnectSnippetPanel from './ConnectSnippetPanel.vue'
import { confirmAction } from '@/stores/dialogs'

// One-time display of a key secret returned by the server. The parent must drop the secret
// from its state on close so it can never be shown again.

const props = defineProps<{ secret: string | null; name: string; title?: string; note?: string }>()
const emit = defineEmits<{ close: [] }>()
const copied = ref(false)
const closing = ref(false)

watch(
  () => props.secret,
  () => {
    copied.value = false
    closing.value = false
  },
)

function markSnippetCopied(event: MouseEvent): void {
  const target = event.target
  if (target instanceof Element && target.closest('.snippet-copy-button')) copied.value = true
}

async function requestClose(): Promise<void> {
  if (closing.value) return
  if (!copied.value) {
    closing.value = true
    const ok = await confirmAction({
      title: '尚未复制密钥，关闭后无法再次查看，确定关闭吗？',
      confirmText: '确定关闭',
      cancelText: '继续查看',
    })
    closing.value = false
    if (!ok) return
  }
  emit('close')
}
</script>

<template>
  <Modal :open="Boolean(secret)" :title="title || 'API Key 已创建'" :subtitle="name" width="lg" :dismissible="false" @close="requestClose">
    <div class="body">
      <p v-if="note" class="note">{{ note }}</p>
      <div class="box" :class="{ copied }" role="group" aria-label="一次性 API Key 密钥">
        <CopyText :text="secret || ''" class="secret" @copied="copied = true" />
      </div>
      <p class="warn" role="alert"><ShieldAlert /> 请立即复制并妥善保存。关闭后无法再次查看。</p>
      <p class="copy-status" role="status" aria-live="polite">{{ copied ? '已复制' : '点击密钥右侧的复制按钮' }}</p>
      <div @click.capture="markSnippetCopied"><ConnectSnippetPanel :secret="secret" /></div>
    </div>
    <template #footer>
      <Btn :variant="copied ? 'primary' : 'secondary'" :disabled="closing" @click="requestClose">{{ copied ? '我已保存，关闭' : '关闭' }}</Btn>
    </template>
  </Modal>
</template>

<style scoped>
.body {
  display: flex;
  flex-direction: column;
  gap: 12px;
}
.note {
  font-size: 12.5px;
  color: var(--text-2);
  line-height: 1.6;
}
.box {
  padding: 14px 14px 14px 16px;
  border-radius: 16px;
  background: color-mix(in srgb, var(--surface-sunken) 78%, var(--accent-soft));
  box-shadow: inset 0 0 0 0.5px var(--border-strong), 0 6px 18px color-mix(in srgb, var(--accent) 7%, transparent);
}
.body :deep(.snippet-box pre) {
  max-height: none;
  overflow: visible;
}
.box.copied {
  border-color: color-mix(in srgb, var(--green) 70%, var(--rome-glass-border));
  box-shadow: inset 0 0 0 1px color-mix(in srgb, var(--green) 24%, transparent), 0 8px 24px color-mix(in srgb, var(--green) 10%, transparent);
}
.secret {
  width: 100%;
  font-size: 13px;
}
.secret :deep(.t) {
  flex: 1;
  white-space: normal;
  word-break: break-all;
}
.warn {
  display: flex;
  align-items: center;
  gap: 6px;
  font-size: 12.5px;
  color: var(--orange);
}
.copy-status {
  margin: -4px 2px 0;
  color: var(--text-3);
  font-size: 11.5px;
}
.box.copied + .warn {
  color: var(--text-green);
}
.warn svg {
  width: 15px;
  height: 15px;
  flex-shrink: 0;
}
.box {
  border: 1px solid color-mix(in srgb, var(--accent-line) 76%, var(--rome-glass-border));
  background: color-mix(in srgb, var(--rome-glass) 68%, var(--accent-soft));
}
.warn {
  padding: 9px 10px;
  border-radius: 11px;
  background: color-mix(in srgb, var(--orange) 11%, var(--surface));
  box-shadow: inset 0 0 0 1px color-mix(in srgb, var(--orange) 20%, transparent);
}
</style>
