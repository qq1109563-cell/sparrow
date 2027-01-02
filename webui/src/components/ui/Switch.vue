<script setup lang="ts">
import { computed, onMounted, ref, useAttrs } from 'vue'

defineOptions({ inheritAttrs: false })
let fieldLabelSequence = 0

const props = defineProps<{ modelValue: boolean | null | undefined; disabled?: boolean; loading?: boolean; label?: string }>()
const emit = defineEmits<{ 'update:modelValue': [value: boolean] }>()
const attrs = useAttrs()
const control = ref<HTMLButtonElement | null>(null)
const fieldLabelId = ref<string>()

const accessibleLabel = computed(() => props.label || (typeof attrs['aria-label'] === 'string' ? attrs['aria-label'] : undefined))
const labelledBy = computed(() => (typeof attrs['aria-labelledby'] === 'string' ? attrs['aria-labelledby'] : undefined) || fieldLabelId.value)

onMounted(() => {
  if (accessibleLabel.value || attrs['aria-labelledby'] || !control.value) return
  const fieldLabel = control.value.closest('.field')?.querySelector<HTMLElement>('.label')
  if (!fieldLabel) return
  if (!fieldLabel.id) fieldLabel.id = `switch-field-label-${++fieldLabelSequence}`
  fieldLabelId.value = fieldLabel.id
})
</script>

<template>
  <button
    ref="control"
    v-bind="attrs"
    type="button"
    role="switch"
    class="switch"
    :class="{ on: modelValue, loading }"
    :aria-checked="Boolean(modelValue)"
    :aria-disabled="Boolean(disabled || loading)"
    :aria-label="accessibleLabel"
    :aria-labelledby="labelledBy"
    :disabled="disabled || loading"
    @click="emit('update:modelValue', !modelValue)"
  >
    <span class="knob" />
  </button>
</template>

<style scoped>
.switch {
  position: relative;
  width: 44px;
  height: 26px;
  flex-shrink: 0;
  border-radius: 999px;
  background: color-mix(in srgb, var(--fill-2) 85%, var(--border));
  border: 1px solid var(--border-strong);
  box-shadow: inset 0 1px 2px rgb(15 23 42 / 8%);
  transition: background 0.22s var(--ease-out), border-color 0.22s var(--ease-out), box-shadow 0.22s var(--ease-out), transform 0.2s var(--ease-spring);
  min-width: 44px;
  min-height: 26px;
  touch-action: manipulation;
}
.switch:focus-visible {
  outline: 2px solid var(--accent);
  outline-offset: 2px;
  box-shadow: 0 0 0 4px color-mix(in srgb, var(--accent) 16%, transparent);
}
.switch.on {
  background: var(--green);
  border-color: transparent;
  box-shadow: inset 0 1px 2px rgb(15 23 42 / 14%);
}
.switch:active:not(:disabled) {
  transform: scale(0.98);
}
.switch:disabled {
  opacity: 0.5;
}
.knob {
  position: absolute;
  top: 2px;
  left: 2px;
  width: 20px;
  height: 20px;
  border-radius: 50%;
  background: var(--surface-solid);
  box-shadow: 0 1px 3px rgb(15 23 42 / 26%), 0 0.5px 1px rgb(15 23 42 / 14%);
  transition: transform 0.28s var(--ease-spring), box-shadow 0.2s var(--ease-out);
}
:root[data-theme='dark'] .knob {
  background: rgb(248 250 252 / 96%);
  box-shadow: 0 1px 4px rgb(0 0 0 / 42%), 0 0.5px 1px rgb(0 0 0 / 26%);
}
.on .knob {
  transform: translateX(18px);
}
.switch:not(.on):active:not(:disabled) .knob {
  transform: scaleX(1.12) translateX(-1px);
}
.switch.on:active:not(:disabled) .knob {
  transform: translateX(18px) scaleX(1.12);
}
.loading .knob {
  animation: pulse 0.9s ease-in-out infinite;
}
@keyframes pulse {
  50% {
    opacity: 0.6;
  }
}
@media (prefers-reduced-motion: reduce) {
  .switch,
  .knob {
    transition-duration: 0.01ms;
  }
  .loading .knob {
    animation: none;
  }
}
@media (pointer: coarse), (max-width: 768px) {
  .switch::after {
    content: '';
    position: absolute;
    inset: -9px;
    pointer-events: auto;
  }
}
</style>
