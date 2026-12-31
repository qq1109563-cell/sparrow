<script lang="ts">
let numberInputId = 0
</script>

<script setup lang="ts">
import { computed, ref, useAttrs, watch } from 'vue'

defineOptions({ inheritAttrs: false })

const props = defineProps<{
  modelValue: number | null | undefined
  min?: number
  max?: number
  step?: number
  unit?: string
  nullable?: boolean
  placeholder?: string
  disabled?: boolean
  integer?: boolean
  width?: string
}>()
const emit = defineEmits<{ 'update:modelValue': [value: number | null] }>()
const attrs = useAttrs()
const inputId = `number-input-${++numberInputId}`
const errorId = `${inputId}-error`

const resolvedId = computed(() => (typeof attrs.id === 'string' && attrs.id ? attrs.id : inputId))
const resolvedAriaLabel = computed(() =>
  typeof attrs['aria-label'] === 'string'
    ? attrs['aria-label']
    : typeof attrs['aria-labelledby'] === 'string'
      ? undefined
      : props.unit
        ? `数值（${props.unit}）`
        : undefined,
)
const resolvedAriaLabelledby = computed(() => (typeof attrs['aria-labelledby'] === 'string' ? attrs['aria-labelledby'] : undefined))
const resolvedAriaDescribedby = computed(() => {
  const parts = [typeof attrs['aria-describedby'] === 'string' ? attrs['aria-describedby'] : '', invalid.value ? errorId : ''].filter(Boolean)
  return parts.length ? parts.join(' ') : undefined
})
const resolvedName = computed(() => (typeof attrs.name === 'string' ? attrs.name : undefined))
const resolvedAutocomplete = computed(() => (typeof attrs.autocomplete === 'string' ? attrs.autocomplete : undefined))

const text = ref(props.modelValue === null || props.modelValue === undefined ? '' : String(props.modelValue))
const invalid = ref(false)

watch(
  () => props.modelValue,
  (v) => {
    const cur = text.value.trim() === '' ? null : Number(text.value)
    if (cur !== v) {
      text.value = v === null || v === undefined ? '' : String(v)
      invalid.value = false
    }
  },
)

function commit(raw: string): void {
  text.value = raw
  const s = raw.trim()
  if (s === '') {
    invalid.value = !props.nullable
    if (props.nullable) emit('update:modelValue', null)
    return
  }
  const n = Number(s)
  const stepBase = props.min ?? 0
  const stepAligned =
    props.step === undefined || props.step <= 0 ||
    Math.abs((n - stepBase) / props.step - Math.round((n - stepBase) / props.step)) < 1e-9
  const bad =
    !Number.isFinite(n) ||
    (props.integer && !Number.isInteger(n)) ||
    !stepAligned ||
    (props.min !== undefined && n < props.min) ||
    (props.max !== undefined && n > props.max)
  invalid.value = bad
  if (!bad) emit('update:modelValue', n)
}
</script>

<template>
  <div class="ctl wrap" :class="[attrs.class, { invalid, disabled }]" :style="{ width: width || '140px' }">
    <input
      :id="resolvedId"
      :name="resolvedName"
      :autocomplete="resolvedAutocomplete"
      :value="text"
      :inputmode="integer ? 'numeric' : 'decimal'"
      :step="step"
      :min="min"
      :max="max"
      :placeholder="placeholder ?? (nullable ? '不限' : '')"
      :disabled="disabled"
      :aria-invalid="invalid"
      :aria-describedby="resolvedAriaDescribedby"
      :aria-labelledby="resolvedAriaLabelledby"
      :aria-label="resolvedAriaLabel"
      @input="commit(($event.target as HTMLInputElement).value)"
    />
    <span v-if="unit" class="unit">{{ unit }}</span>
  </div>
  <p v-if="invalid" :id="errorId" class="err" role="alert">
    {{ integer ? '需要整数' : '需要数字' }}<template v-if="step !== undefined && step > 0">，步长 {{ step }}</template><template v-if="min !== undefined || max !== undefined">，范围 {{ min ?? '-∞' }} ~ {{ max ?? '∞' }}</template>
  </p>
</template>

<style scoped>
.wrap {
  display: flex;
  align-items: center;
  gap: 8px;
  padding-left: 12px;
  padding-right: 8px;
}
input {
  flex: 1;
  min-width: 0;
  height: 100%;
  border: 0;
  outline: 0;
  background: none;
  font-family: var(--font-mono);
  font-size: 12.5px;
  font-variant-numeric: tabular-nums;
  color: inherit;
  text-align: right;
}
.unit {
  flex: 0 0 auto;
  font-size: 11.5px;
  font-weight: 500;
  color: color-mix(in srgb, var(--accent) 66%, var(--text-2));
  white-space: nowrap;
}
.err {
  margin-top: 5px;
  padding-left: 2px;
  font-size: 11.5px;
  line-height: 1.45;
  color: color-mix(in srgb, var(--red) 78%, var(--text-2));
}
@media (max-width: 767px) {
  input {
    font-size: 16px;
  }
}
</style>
