<script setup lang="ts">
import { ref } from 'vue'
import { X } from '@lucide/vue'

const props = withDefaults(defineProps<{ modelValue: string[]; placeholder?: string; mono?: boolean; single?: boolean }>(), {
  placeholder: '',
  mono: false,
  single: false,
})
const emit = defineEmits<{ 'update:modelValue': [value: string[]] }>()

const draft = ref('')
const duplicateNotice = ref('')

function commit(): void {
  const parts = draft.value
    .split(props.single ? /\n/ : /[\n,，]/)
    .map((s) => s.trim())
    .filter(Boolean)
  if (!parts.length) return
  const next = props.single ? [parts[parts.length - 1]] : [...props.modelValue]
  let skipped = 0
  if (!props.single) {
    for (const p of parts) {
      if (next.includes(p)) skipped += 1
      else next.push(p)
    }
  }
  emit('update:modelValue', next)
  duplicateNotice.value = skipped ? `已跳过 ${skipped} 个重复标签` : ''
  draft.value = ''
}

function remove(i: number): void {
  const next = [...props.modelValue]
  next.splice(i, 1)
  emit('update:modelValue', next)
}

function onKey(e: KeyboardEvent): void {
  if (e.key === 'Enter' || (!props.single && (e.key === ',' || e.key === '，'))) {
    e.preventDefault()
    commit()
  } else if (e.key === 'Backspace' && !draft.value && props.modelValue.length) {
    remove(props.modelValue.length - 1)
  }
}
</script>

<template>
  <label class="tags" :class="{ mono }">
    <span v-for="(v, i) in modelValue" :key="v" class="tag">
      <span class="tag-text">{{ v }}</span>
      <button type="button" :aria-label="`删除标签 ${v}`" title="删除标签" @click.prevent="remove(i)"><X aria-hidden="true" /></button>
    </span>
    <input
      v-model="draft"
      :placeholder="modelValue.length ? (single ? '' : '继续添加…') : placeholder"
      spellcheck="false"
      @keydown="onKey"
      @blur="commit"
    />
    <span v-if="duplicateNotice" class="duplicate" role="status" aria-live="polite">{{ duplicateNotice }}</span>
  </label>
</template>

<style scoped>
.tags {
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  gap: 4px;
  min-height: 32px;
  padding: 3px 6px;
  border-radius: var(--radius-sm, 8px);
  border: 0.5px solid var(--border);
  background: var(--surface-solid, var(--surface));
  cursor: text;
  min-width: 0;
}
.tags:focus-within {
  border-color: var(--accent);
  box-shadow: 0 0 0 3px var(--accent-soft, transparent);
}
.tag {
  display: inline-flex;
  align-items: center;
  gap: 3px;
  max-width: 100%;
  height: 22px;
  padding: 0 4px 0 7px;
  border-radius: 6px;
  background: var(--fill-2);
  font-size: 12px;
}
.mono .tag,
.mono input {
  font-family: var(--font-mono);
  font-size: 11.5px;
}
.tag-text {
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
}
.tag button {
  display: grid;
  place-items: center;
  width: 16px;
  height: 16px;
  border-radius: 4px;
  color: var(--text-3);
  cursor: pointer;
}
.tag button:hover {
  background: var(--fill);
  color: var(--text);
}
.tag svg {
  width: 11px;
  height: 11px;
}
input {
  flex: 1;
  min-width: 80px;
  height: 24px;
  border: 0;
  outline: 0;
  background: transparent;
  font-size: 12.5px;
  color: var(--text);
}
.tags { border-color: color-mix(in srgb, var(--accent) 22%, var(--border)); background: linear-gradient(135deg, color-mix(in srgb, var(--accent) 5%, var(--surface-solid, var(--surface))), var(--surface-solid, var(--surface))); box-shadow: inset 0 1px 0 color-mix(in srgb, white 45%, transparent); }
.tags:focus-within { border-color: var(--accent); box-shadow: 0 0 0 3px color-mix(in srgb, var(--accent) 16%, transparent), inset 0 1px 0 color-mix(in srgb, white 45%, transparent); }
.tag { border: 0.5px solid color-mix(in srgb, var(--accent) 28%, transparent); background: color-mix(in srgb, var(--accent) 11%, var(--fill-2)); color: var(--text); }
.tag button:hover { background: color-mix(in srgb, var(--accent) 16%, var(--fill)); color: var(--accent); }
.duplicate {
  flex-basis: 100%;
  padding: 1px 3px 2px;
  font-size: 11px;
  color: var(--orange, var(--text-3));
}
.tag button:focus-visible {
  outline: 2px solid var(--accent);
  outline-offset: 1px;
}
:root[data-theme='dark'] .tags {
  border-color: color-mix(in srgb, var(--accent) 38%, var(--hairline));
  background: linear-gradient(135deg, color-mix(in srgb, var(--accent) 10%, var(--surface-solid, var(--surface))), var(--surface-solid, var(--surface)));
}
</style>
