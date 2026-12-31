<script setup lang="ts">
import { onBeforeUnmount, ref, useId } from 'vue'
import { Check, Copy } from '@lucide/vue'
import { toast } from '@/stores/ui'

const props = defineProps<{ text: string; display?: string; mono?: boolean }>()
const emit = defineEmits<{ copied: [] }>()
const done = ref(false)
const copying = ref(false)
const valueId = useId()
let resetTimer: number | undefined

async function copy(): Promise<void> {
  if (copying.value) return
  copying.value = true
  let copied = false
  try {
    try {
      if (navigator.clipboard?.writeText) {
        await navigator.clipboard.writeText(props.text)
        copied = true
      }
    } catch {
      // Fall back below for insecure contexts and browsers without Clipboard API.
    }
    if (!copied) {
      const ta = document.createElement('textarea')
      try {
        ta.value = props.text
        ta.setAttribute('readonly', '')
        ta.style.position = 'fixed'
        ta.style.opacity = '0'
        document.body.appendChild(ta)
        ta.select()
        copied = document.execCommand('copy')
      } catch {
        copied = false
      } finally {
        ta.value = ''
        ta.remove()
      }
    }
  } finally {
    copying.value = false
  }
  if (!copied) {
    done.value = false
    toast('复制失败，请手动选中复制', 'error')
    return
  }
  done.value = true
  emit('copied')
  if (resetTimer !== undefined) window.clearTimeout(resetTimer)
  resetTimer = window.setTimeout(() => {
    done.value = false
    resetTimer = undefined
  }, 1400)
}

onBeforeUnmount(() => {
  if (resetTimer !== undefined) window.clearTimeout(resetTimer)
})
</script>

<template>
  <span class="ct">
    <span :id="valueId" class="t" :class="{ mono: mono !== false }">{{ display ?? text }}</span>
    <button type="button" class="b" :class="{ done }" :disabled="copying" :title="done ? '已复制' : '复制'" :aria-label="done ? '已复制' : '复制文本'" :aria-describedby="valueId" @click.stop="copy">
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
  border: 1px solid transparent;
  border-radius: 999px;
  background: color-mix(in srgb, var(--rome-glass) 76%, transparent);
  transition: background 0.2s var(--ease-out), border-color 0.2s var(--ease-out);
}
.ct:hover {
  border-color: var(--rome-glass-border);
  background: var(--rome-glass);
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
  color: var(--text-green);
  background: color-mix(in srgb, var(--green) 18%, transparent);
}
.b svg {
  width: 12px;
  height: 12px;
}
@media (prefers-reduced-motion: reduce) {
  .ct, .b { transition: none; }
}
</style>
