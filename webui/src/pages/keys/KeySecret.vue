<script setup lang="ts">
import { ref, watch } from 'vue'
import { Check, Copy, Eye, EyeOff } from '@lucide/vue'

// The full downstream key with a one-click copy button. Until the backend returns `secret`,
// only the masked hint is available and copying is disabled.
const props = defineProps<{ secret: string | null; masked: string; size?: 'sm' | 'md' }>()
const done = ref(false)
const revealed = ref(false)
watch(() => props.secret, () => {
  revealed.value = false
  done.value = false
})

function toggleReveal(): void {
  if (!props.secret) return
  revealed.value = !revealed.value
}

async function copy(): Promise<void> {
  if (!props.secret) return
  let copied = false
  try {
    await navigator.clipboard.writeText(props.secret)
    copied = true
  } catch {
    let ta: HTMLTextAreaElement | null = null
    try {
      ta = document.createElement('textarea')
      ta.value = props.secret
      ta.setAttribute('readonly', '')
      ta.style.position = 'fixed'
      ta.style.opacity = '0'
      document.body.appendChild(ta)
      ta.select()
      copied = document.execCommand('copy')
    } catch {
      copied = false
    } finally {
      if (ta) {
        ta.value = ''
        ta.remove()
      }
    }
  }
  if (!copied) return
  done.value = true
  window.setTimeout(() => (done.value = false), 1400)
}
</script>

<template>
  <div class="ks" :class="[size === 'md' ? 'md' : 'sm', { missing: !secret }]" @click.stop>
    <code class="v" :class="{ 'pm-blur': Boolean(secret) && !revealed }" :title="secret ? (revealed ? secret : '点击显示完整密钥') : '后端尚未返回完整密钥'">{{ secret && revealed ? secret : masked }}</code>
    <button type="button" class="b reveal" :disabled="!secret" :aria-pressed="revealed" :aria-label="secret ? (revealed ? '隐藏完整 Key' : '显示完整 Key') : '后端尚未返回完整密钥，暂时无法显示'" :title="secret ? (revealed ? '隐藏完整 Key' : '显示完整 Key') : '后端尚未返回完整密钥，暂时无法显示'" @click.stop="toggleReveal" @keydown.stop>
      <EyeOff v-if="revealed" /><Eye v-else />
      <span v-if="size === 'md'">{{ revealed ? '隐藏' : '显示' }}</span>
    </button>
    <button type="button" class="b copy" :class="{ done }" :disabled="!secret" :aria-label="secret ? (done ? '已复制完整 Key' : '复制完整 Key') : '后端尚未返回完整密钥，暂时无法复制'" :title="secret ? (done ? '已复制' : '复制完整 Key') : '后端尚未返回完整密钥，暂时无法复制'" @click.stop="copy" @keydown.stop>
      <Check v-if="done" /><Copy v-else />
      <span v-if="size === 'md'">{{ done ? '已复制' : '复制' }}</span>
    </button>
  </div>
</template>

<style scoped>
.ks {
  display: flex;
  align-items: center;
  gap: 6px;
  min-width: 0;
  padding: 4px 4px 4px 11px;
  border-radius: 11px;
  background: color-mix(in srgb, var(--surface-sunken) 78%, var(--accent-soft));
  box-shadow: inset 0 0 0 0.5px var(--border-strong), 0 1px 0 color-mix(in srgb, var(--text-inverse) 38%, transparent);
  cursor: default;
  transition: box-shadow 0.18s ease, background 0.18s ease;
}
.ks:hover {
  background: color-mix(in srgb, var(--accent-soft) 62%, var(--surface-sunken));
  box-shadow: inset 0 0 0 0.5px var(--accent-line), 0 3px 10px color-mix(in srgb, var(--accent) 9%, transparent);
}
.v {
  flex: 1;
  min-width: 0;
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
  font-size: 11.5px;
  color: var(--text);
  user-select: all;
}
.md {
  padding: 6px 6px 6px 13px;
  border-radius: 14px;
  background: color-mix(in srgb, var(--surface-sunken) 74%, var(--accent-soft));
}
.md .v {
  font-size: 12.5px;
  white-space: normal;
  word-break: break-all;
}
.missing .v {
  color: var(--text-3);
  user-select: text;
}
.b {
  display: inline-flex;
  align-items: center;
  justify-content: center;
  gap: 4px;
  min-width: 28px;
  height: 28px;
  padding: 0 6px;
  border-radius: 8px;
  flex-shrink: 0;
  font-size: 12px;
  color: var(--accent);
  background: var(--accent-soft);
  transition: transform 0.16s var(--ease-spring), background 0.16s ease, color 0.16s ease;
}
.reveal {
  color: var(--text-2);
  background: color-mix(in srgb, var(--surface-raised) 72%, transparent);
  border-color: color-mix(in srgb, var(--border-strong) 70%, transparent);
}
.reveal:hover:not(:disabled) {
  color: var(--text);
  background: var(--fill-2);
}
.b:hover:not(:disabled) {
  transform: translateY(-1px) scale(1.03);
  background: color-mix(in srgb, var(--accent) 17%, transparent);
}
.md .b {
  height: 30px;
  padding: 0 10px;
}
.b:disabled {
  color: var(--text-3);
  background: var(--fill-2);
}
.b.done {
  color: var(--green);
  background: color-mix(in srgb, var(--green) 14%, transparent);
  animation: copied-pop 0.28s var(--ease-spring);
}
.b svg {
  width: 13px;
  height: 13px;
}
.b:focus-visible {
  outline: 2px solid color-mix(in srgb, var(--accent) 78%, white);
  outline-offset: 2px;
}
@keyframes copied-pop {
  0% { transform: scale(0.86); }
  70% { transform: scale(1.08); }
  100% { transform: scale(1); }
}
@media (prefers-reduced-motion: reduce) {
  .b { transition: none; }
  .b.done { animation: none; }
}

/* Key material is deliberately distinct from surrounding content. */
.ks {
  background: color-mix(in srgb, var(--rome-glass) 74%, var(--accent-soft));
  border: 1px solid color-mix(in srgb, var(--accent-line) 78%, var(--rome-glass-border));
  box-shadow: inset 0 1px 0 var(--rome-glass-highlight), 0 8px 20px -18px color-mix(in srgb, var(--accent) 70%, transparent);
}
.ks:hover {
  background: color-mix(in srgb, var(--accent-soft) 72%, var(--surface-sunken));
  border-color: var(--accent);
}
.v {
  font-family: var(--font-mono);
  letter-spacing: 0.015em;
}
.b {
  color: var(--accent);
  background: color-mix(in srgb, var(--accent) 17%, transparent);
  border: 1px solid color-mix(in srgb, var(--accent) 25%, transparent);
}
.b.done {
  color: var(--text-green);
  background: color-mix(in srgb, var(--green) 15%, transparent);
  border-color: color-mix(in srgb, var(--green) 30%, transparent);
}

:root[data-theme='dark'] .ks {
  background: color-mix(in srgb, var(--rome-glass) 88%, var(--surface-sunken));
  border-color: color-mix(in srgb, var(--accent-line) 66%, var(--rome-glass-border));
}
:root[data-theme='dark'] .v {
  color: var(--text);
}
</style>
