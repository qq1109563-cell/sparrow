<script setup lang="ts" generic="T extends string">
import { computed } from 'vue'

const props = defineProps<{
  modelValue: T
  options: { value: T; label: string }[]
  size?: 'sm' | 'md'
}>()
const emit = defineEmits<{ 'update:modelValue': [value: T] }>()

const index = computed(() => Math.max(0, props.options.findIndex((o) => o.value === props.modelValue)))
</script>

<template>
  <div class="seg" :class="size === 'sm' ? 's-sm' : ''" role="tablist" :style="{ '--n': options.length, '--i': index }">
    <span class="thumb" aria-hidden="true" />
    <button
      v-for="opt in options"
      :key="opt.value"
      type="button"
      role="tab"
      :aria-selected="opt.value === modelValue"
      :class="{ on: opt.value === modelValue }"
      @click="emit('update:modelValue', opt.value)"
    >
      {{ opt.label }}
    </button>
  </div>
</template>

<style scoped>
.seg {
  position: relative;
  display: inline-grid;
  grid-template-columns: repeat(var(--n), minmax(0, 1fr));
  padding: 2px;
  border-radius: 999px;
  background: color-mix(in srgb, var(--rome-primary-solid) 12%, var(--fill-2));
  -webkit-backdrop-filter: blur(20px) saturate(170%);
  backdrop-filter: blur(20px) saturate(170%);
  box-shadow: inset 0 0 0 0.5px color-mix(in srgb, var(--rome-primary-solid) 28%, var(--border)), inset 0 1px 0 rgb(255 255 255 / 34%);
  flex-shrink: 0;
}
.thumb {
  position: absolute;
  top: 3px;
  bottom: 3px;
  left: 2px;
  width: calc((100% - 4px) / var(--n));
  transform: translateX(calc(var(--i) * 100%));
  border-radius: 999px;
  background: linear-gradient(180deg, #fff 0%, color-mix(in srgb, var(--rome-primary-solid) 10%, var(--surface-raised)) 100%);
  border: 0.5px solid color-mix(in srgb, var(--rome-primary-solid) 26%, var(--border));
  box-shadow: inset 0 1px 0 rgb(255 255 255 / 88%), 0 2px 5px rgb(74 60 110 / 18%), 0 0 0 0.5px rgb(238 68 128 / 10%);
  transition: transform 0.34s var(--ease-spring), box-shadow 0.2s var(--ease-out);
}
:root[data-theme='dark'] .thumb {
  background: linear-gradient(180deg, color-mix(in srgb, var(--rome-primary-solid) 24%, var(--surface-raised)) 0%, var(--surface-raised) 100%);
  border-color: color-mix(in srgb, var(--rome-primary-solid) 38%, var(--border-strong));
  box-shadow: inset 0 1px 0 rgb(255 255 255 / 18%), 0 2px 6px rgb(10 4 18 / 45%), 0 0 0 0.5px rgb(255 143 180 / 16%);
}
/* One line while there is room; a squeezed control (a phone-width dialog) wraps instead of
   letting the label run out of its segment. */
button {
  position: relative;
  z-index: 1;
  min-width: 0;
  min-height: 27px;
  padding: 3px 13px;
  font-size: 12.5px;
  font-weight: 500;
  line-height: 1.2;
  color: var(--text-2);
  overflow-wrap: anywhere;
  transition: color 0.2s var(--ease-out);
}
button:hover {
  color: var(--text);
}
button.on {
  color: var(--text);
  font-weight: 600;
}
.s-sm button {
  min-height: 23px;
  padding: 2px 10px;
  font-size: 12px;
}
@media (max-width: 480px) {
  button {
    padding: 3px 6px;
    font-size: 12px;
  }
}
</style>
