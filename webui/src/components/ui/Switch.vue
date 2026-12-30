<script setup lang="ts">
defineProps<{ modelValue: boolean | null | undefined; disabled?: boolean; loading?: boolean; label?: string }>()
const emit = defineEmits<{ 'update:modelValue': [value: boolean] }>()
</script>

<template>
  <button
    type="button"
    role="switch"
    class="switch"
    :class="{ on: modelValue, loading }"
    :aria-checked="Boolean(modelValue)"
    :aria-label="label"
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
  background: color-mix(in srgb, var(--fill) 96%, transparent);
  box-shadow: inset 0 0 0 0.5px var(--border), inset 0 1px 2px rgba(0, 0, 0, 0.08);
  transition: background 0.24s var(--ease-out), box-shadow 0.24s var(--ease-out), transform 0.2s var(--ease-spring);
}
.switch.on {
  background: var(--green);
  box-shadow: inset 0 0 0 0.5px color-mix(in srgb, var(--green) 72%, black), inset 0 1px 0 rgba(255, 255, 255, 0.2), 0 1px 3px color-mix(in srgb, var(--green) 24%, transparent);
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
  width: 22px;
  height: 22px;
  border-radius: 50%;
  background: #fff;
  box-shadow: 0 1px 3px rgba(0, 0, 0, 0.24), 0 0 0 0.5px rgba(0, 0, 0, 0.08);
  transition: transform 0.3s var(--ease-spring), box-shadow 0.2s var(--ease-out);
}
.on .knob {
  transform: translateX(18px);
}
.switch:not(.on):active:not(:disabled) .knob {
  transform: scaleX(1.14) translateX(-1px);
}
.switch.on:active:not(:disabled) .knob {
  transform: translateX(18px) scaleX(1.14);
}
.loading .knob {
  animation: pulse 0.9s ease-in-out infinite;
}
@keyframes pulse {
  50% {
    opacity: 0.6;
  }
}
</style>
