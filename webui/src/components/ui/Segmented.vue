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
  background: color-mix(in srgb, var(--fill-2) 84%, transparent);
  -webkit-backdrop-filter: blur(20px) saturate(170%);
  backdrop-filter: blur(20px) saturate(170%);
  box-shadow: inset 0 0 0 0.5px color-mix(in srgb, white 36%, var(--border)), inset 0 1px 0 rgba(255, 255, 255, 0.22);
  flex-shrink: 0;
}
.thumb {
  position: absolute;
  top: 2px;
  bottom: 2px;
  left: 2px;
  width: calc((100% - 4px) / var(--n));
  transform: translateX(calc(var(--i) * 100%));
  border-radius: 999px;
  background: linear-gradient(180deg, #fff 0%, var(--surface-raised) 100%);
  box-shadow: inset 0 1px 0 rgba(255, 255, 255, 0.8), 0 1px 3px rgba(0, 0, 0, 0.14), 0 0 0 0.5px rgba(0, 0, 0, 0.06);
  transition: transform 0.34s var(--ease-spring), box-shadow 0.2s var(--ease-out);
}
:root[data-theme='dark'] .thumb {
  background: linear-gradient(180deg, #707075 0%, #5c5c61 100%);
  box-shadow: inset 0 1px 0 rgba(255, 255, 255, 0.18), 0 1px 4px rgba(0, 0, 0, 0.38), 0 0 0 0.5px rgba(255, 255, 255, 0.08);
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
