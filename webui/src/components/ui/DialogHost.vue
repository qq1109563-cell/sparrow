<script setup lang="ts">
import { computed, nextTick, ref, watch } from 'vue'
import { dialogs, settleDialog } from '@/stores/dialogs'
import Modal from './Modal.vue'
import Btn from './Btn.vue'

const text = ref('')
const input = ref<HTMLInputElement | HTMLTextAreaElement | null>(null)
const cur = computed(() => dialogs.current)
const confirmHintId = `dialog-confirm-hint-${Math.random().toString(36).slice(2)}`

watch(cur, async (c) => {
  if (!c) return
  text.value = c.kind === 'prompt' ? c.opts.initial || '' : ''
  await nextTick()
  input.value?.focus()
})

const invalid = computed(() => {
  const c = cur.value
  if (!c) return null
  if (c.kind === 'confirm') return c.opts.requireText && text.value.trim() !== c.opts.requireText ? '' : null
  return c.opts.validate ? c.opts.validate(text.value) : text.value.trim() ? null : ''
})

function ok(): void {
  const c = cur.value
  if (!c || invalid.value !== null) return
  settleDialog(c.kind === 'confirm' ? true : text.value)
}

function onFieldKeydown(event: KeyboardEvent, multiline = false): void {
  if (event.key !== 'Enter' || event.isComposing || event.keyCode === 229 || (multiline && !event.ctrlKey && !event.metaKey)) return
  event.preventDefault()
  ok()
}
</script>

<template>
  <Modal :open="Boolean(cur)" :title="cur?.opts.title" width="sm" :layer="95" @close="settleDialog(cur?.kind === 'confirm' ? false : null)">
    <template v-if="cur">
      <p v-if="cur.opts.detail" class="detail">{{ cur.opts.detail }}</p>
      <template v-if="cur.kind === 'confirm' && cur.opts.requireText">
        <p :id="confirmHintId" class="label">请输入 <b class="mono">{{ cur.opts.requireText }}</b> 以确认</p>
        <input ref="input" v-model="text" class="field mono" :aria-describedby="confirmHintId" @keydown="onFieldKeydown" />
      </template>
      <template v-if="cur.kind === 'prompt'">
        <p v-if="cur.opts.label" class="label">{{ cur.opts.label }}</p>
        <textarea v-if="cur.opts.multiline" ref="input" v-model="text" class="field area" :class="{ mono: cur.opts.mono }" :placeholder="cur.opts.placeholder" rows="6" @keydown="(event) => onFieldKeydown(event, true)" />
        <input v-else ref="input" v-model="text" class="field" :class="{ mono: cur.opts.mono }" :placeholder="cur.opts.placeholder" @keydown="onFieldKeydown" />
        <p v-if="invalid" class="err">{{ invalid }}</p>
      </template>
    </template>
    <template #footer>
      <Btn variant="ghost" @click="settleDialog(cur?.kind === 'confirm' ? false : null)">{{ (cur?.kind === 'confirm' && cur.opts.cancelText) || '取消' }}</Btn>
      <Btn :variant="cur?.kind === 'confirm' && cur.opts.danger ? 'danger' : 'primary'" :disabled="invalid !== null" @click="ok">
        {{ cur?.opts.confirmText || '确定' }}
      </Btn>
    </template>
  </Modal>
</template>

<style scoped>
.detail {
  margin: 2px 0 14px;
  padding: 11px 12px;
  border: 0.5px solid color-mix(in srgb, var(--text-1) 8%, transparent);
  border-radius: 14px;
  background: color-mix(in srgb, var(--rome-glass) 72%, var(--fill-2));
  box-shadow: inset 0 1px 0 var(--rome-glass-highlight);
  font-size: 13px;
  line-height: 1.6;
  color: var(--text-2);
  white-space: pre-line;
  max-height: min(32dvh, 260px);
  overflow: auto;
  overscroll-behavior: contain;
  -webkit-overflow-scrolling: touch;
  scrollbar-gutter: stable;
}
.label {
  margin: 12px 0 6px;
  font-size: 12.5px;
  color: var(--text-2);
}
.field {
  width: 100%;
  height: 32px;
  padding: 0 10px;
  border: 0.5px solid color-mix(in srgb, var(--text-1) 11%, transparent);
  outline: 0;
  border-radius: 16px;
  background: color-mix(in srgb, var(--surface-sunken) 72%, transparent);
  box-shadow: inset 0 1px 0 color-mix(in srgb, var(--rome-glass-highlight) 42%, transparent), 0 1px 2px color-mix(in srgb, var(--text-1) 7%, transparent);
  font-size: 13px;
  transition: box-shadow 0.2s var(--ease-out), border-color 0.2s var(--ease-out), background 0.2s var(--ease-out);
}
.field::placeholder {
  color: var(--text-3);
}
.field:focus {
  border-color: color-mix(in srgb, var(--accent) 65%, transparent);
  background: color-mix(in srgb, var(--surface-sunken) 92%, transparent);
  box-shadow: inset 0 1px 0 color-mix(in srgb, var(--rome-glass-highlight) 40%, transparent), 0 0 0 4px color-mix(in srgb, var(--accent) 18%, transparent);
}
.area {
  height: auto;
  padding: 8px 10px;
  resize: vertical;
}
.err {
  margin-top: 6px;
  font-size: 12px;
  color: var(--red);
}
</style>
