<script setup lang="ts">
import { ref } from 'vue'
import { Check, Copy } from '@lucide/vue'

const props = defineProps<{ text: string; display?: string; mono?: boolean }>()
const done = ref(false)

async function copy(): Promise<void> {
  try {
    await navigator.clipboard.writeText(props.text)
  } catch {
    const ta = document.createElement('textarea')
    ta.value = props.text
    document.body.appendChild(ta)
    ta.select()
    document.execCommand('copy')
    ta.remove()
  }
  done.value = true
  window.setTimeout(() => (done.value = false), 1400)
}
</script>

<template>
  <span class="ct">
    <span class="t" :class="{ mono: mono !== false }">{{ display ?? text }}</span>
    <button type="button" class="b" :class="{ done }" :title="done ? '已复制' : '复制'" @click.stop="copy">
      <Check v-if="done" /><Copy v-else />
    </button>
  </span>
</template>

<style scoped>
.ct {
  display: inline-flex;
  align-items: center;
  gap: 4px;
  max-width: 100%;
  min-width: 0;
  padding: 2px 3px 2px 8px;
  border: 0.5px solid transparent;
  border-radius: 999px;
  background: var(--fill-3);
  transition: background 0.2s var(--ease-out), border-color 0.2s var(--ease-out);
}
.ct:hover {
  border-color: var(--border);
  background: var(--fill-2);
}
.t {
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
}
.b {
  display: grid;
  place-items: center;
  width: 24px;
  height: 24px;
  flex-shrink: 0;
  border-radius: 999px;
  color: var(--text-3);
  transition: color 0.18s var(--ease-out), background 0.18s var(--ease-out), transform 0.18s var(--ease-spring);
}
.b:hover {
  color: var(--accent);
  background: var(--accent-soft);
}
.b:active {
  transform: scale(0.88);
}
.b.done {
  color: var(--green);
  background: rgba(52, 199, 89, 0.12);
}
.b svg {
  width: 12px;
  height: 12px;
}
@media (prefers-reduced-motion: reduce) {
  .ct, .b { transition: none; }
}
</style>
