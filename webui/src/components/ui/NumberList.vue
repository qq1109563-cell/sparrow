<script setup lang="ts">
import { ref } from 'vue'
import { Plus, X } from '@lucide/vue'
import NumberInput from '@/components/ui/NumberInput.vue'

// Editor for a short ordered list of numbers (cooldown ladder, retry backoff).
const props = withDefaults(
  defineProps<{
    modelValue: number[]
    min?: number
    max?: number
    integer?: boolean
    unit?: string
    minItems?: number
    maxItems?: number
    /** Label in front of each item, e.g. (i) => `第 ${i + 1} 次`. */
    itemLabel?: (index: number) => string
    /** Optional caption after each item, e.g. “永久” for 0. */
    caption?: (value: number, index: number) => string
    defaultValue?: number
  }>(),
  { minItems: 1, maxItems: 20, defaultValue: 1 },
)
const emit = defineEmits<{ 'update:modelValue': [value: number[]] }>()
const feedback = ref('')

function set(i: number, v: number | null): void {
  if (v === null || !Number.isFinite(v) || (props.integer && !Number.isInteger(v))) return
  if (props.min !== undefined && v < props.min) return
  if (props.max !== undefined && v > props.max) return
  const next = [...props.modelValue]
  next[i] = v
  emit('update:modelValue', next)
}
function remove(i: number): void {
  if (props.modelValue.length <= props.minItems) return
  const next = [...props.modelValue]
  next.splice(i, 1)
  emit('update:modelValue', next)
  feedback.value = `已删除第 ${i + 1} 项`
}
function add(): void {
  if (props.modelValue.length >= props.maxItems) return
  const last = props.modelValue[props.modelValue.length - 1]
  emit('update:modelValue', [...props.modelValue, last ?? props.defaultValue])
  feedback.value = `已添加第 ${props.modelValue.length + 1} 项`
}
</script>

<template>
  <div class="nl">
    <div v-for="(v, i) in modelValue" :key="i" class="item">
      <span class="lab">{{ itemLabel ? itemLabel(i) : `#${i + 1}` }}</span>
      <NumberInput :model-value="v" :min="min" :max="max" :integer="integer" :unit="unit" width="120px" @update:model-value="set(i, $event)" />
      <span v-if="caption" class="cap">{{ caption(v, i) }}</span>
      <button type="button" class="rm" :disabled="modelValue.length <= minItems" :aria-label="`删除第 ${i + 1} 项`" @click="remove(i)"><X /></button>
    </div>
    <button v-if="modelValue.length < maxItems" type="button" class="add" aria-label="添加一项" @click="add"><Plus /> 添加一项</button>
    <p class="sr-status" role="status" aria-live="polite">{{ feedback }}</p>
  </div>
</template>

<style scoped>
.nl {
  position: relative;
  display: flex;
  flex-direction: column;
  gap: 10px;
}
.item {
  display: flex;
  align-items: center;
  flex-wrap: wrap;
  gap: 10px;
  min-height: 42px;
  padding: 3px 8px;
  border-radius: 12px;
  background: color-mix(in srgb, var(--surface-solid) 72%, var(--fill-3));
  border: 0.75px solid color-mix(in srgb, var(--accent-line) 76%, var(--border-strong));
  box-shadow: inset 0 1px 0 color-mix(in srgb, white 22%, transparent), 0 2px 8px color-mix(in srgb, var(--text) 8%, transparent);
}
.lab {
  width: 68px;
  font-size: 12px;
  font-weight: 500;
  color: var(--text-2);
  white-space: nowrap;
}
.cap {
  font-size: 11.5px;
  color: var(--text-3);
  min-width: 0;
}
.rm {
  display: grid;
  place-items: center;
  width: 30px;
  height: 30px;
  margin-left: auto;
  border-radius: 999px;
  color: color-mix(in srgb, var(--accent) 72%, var(--text-2));
  transition: color 0.15s var(--ease-out), background 0.15s var(--ease-out), box-shadow 0.15s var(--ease-out);
}
.rm:hover:not(:disabled) {
  color: var(--red);
  background: var(--accent-soft);
  box-shadow: 0 0 0 3px color-mix(in srgb, var(--accent-soft) 68%, transparent);
}
.rm svg {
  width: 14px;
  height: 14px;
}
.add {
  display: inline-flex;
  align-items: center;
  gap: 6px;
  align-self: flex-start;
  height: 32px;
  padding: 0 11px;
  border-radius: 999px;
  background: color-mix(in srgb, var(--accent-soft) 76%, transparent);
  box-shadow: inset 0 0 0 0.75px color-mix(in srgb, var(--accent) 34%, var(--border-strong));
  font-size: 12px;
  color: var(--accent);
}
.add:hover {
  background: var(--accent-soft);
  box-shadow: inset 0 0 0 0.9px var(--accent);
}
.add svg {
  width: 13px;
  height: 13px;
}
.rm:focus-visible,
.add:focus-visible {
  outline: 2px solid var(--accent);
  outline-offset: 2px;
}
:root[data-theme='dark'] .item {
  background: color-mix(in srgb, var(--surface-solid) 90%, var(--accent-soft));
  border-color: color-mix(in srgb, var(--accent-line) 86%, var(--border-strong));
}
:root[data-theme='dark'] .cap {
  color: color-mix(in srgb, var(--text-2) 82%, white);
}
.sr-status {
  position: absolute;
  width: 1px;
  height: 1px;
  margin: -1px;
  overflow: hidden;
  clip: rect(0, 0, 0, 0);
  white-space: nowrap;
}
</style>
