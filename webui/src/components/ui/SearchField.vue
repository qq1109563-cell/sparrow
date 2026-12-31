<script setup lang="ts">
import { computed, useAttrs } from 'vue'
import { Search, X } from '@lucide/vue'

defineOptions({ inheritAttrs: false })

const props = defineProps<{ modelValue: string; placeholder?: string; width?: string }>()
const emit = defineEmits<{ 'update:modelValue': [value: string] }>()
const attrs = useAttrs()

const ariaLabel = computed(() =>
  typeof attrs['aria-label'] === 'string'
    ? attrs['aria-label']
    : typeof attrs['aria-labelledby'] === 'string'
      ? undefined
      : props.placeholder || '搜索',
)
const ariaLabelledby = computed(() => (typeof attrs['aria-labelledby'] === 'string' ? attrs['aria-labelledby'] : undefined))
const ariaDescribedby = computed(() => (typeof attrs['aria-describedby'] === 'string' ? attrs['aria-describedby'] : undefined))

function onKeydown(e: KeyboardEvent): void {
  if (e.key === 'Escape' && !e.isComposing && e.keyCode !== 229 && props.modelValue) {
    e.preventDefault()
    e.stopPropagation()
    emit('update:modelValue', '')
  }
}
</script>

<template>
  <div class="ctl sf" :class="attrs.class" role="search" :style="[{ width: width || '240px' }, attrs.style as any]">
    <Search class="ic" />
    <input
      data-search-field
      :value="modelValue"
      :placeholder="placeholder || '搜索'"
      :aria-label="ariaLabel"
      :aria-labelledby="ariaLabelledby"
      :aria-describedby="ariaDescribedby"
      spellcheck="false"
      @keydown="onKeydown"
      @input="emit('update:modelValue', ($event.target as HTMLInputElement).value)"
    />
    <button v-if="modelValue" type="button" class="x" aria-label="清除搜索内容" title="清除搜索内容" @click="emit('update:modelValue', '')"><X /></button>
  </div>
</template>

<style scoped>
.sf {
  display: flex;
  align-items: center;
  gap: 7px;
  height: 36px;
  padding: 0 7px 0 13px;
  border-radius: 999px;
  background: color-mix(in srgb, var(--surface-solid) 88%, var(--surface-sunken));
  box-shadow: inset 0 0 0 0.75px color-mix(in srgb, var(--accent-line) 78%, var(--border-strong)),
    inset 0 1px 0 color-mix(in srgb, white 30%, transparent), 0 1px 2px rgba(0, 0, 0, 0.04);
}
.sf:focus-within {
  background: color-mix(in srgb, var(--surface-solid) 94%, var(--accent-soft));
  box-shadow: inset 0 0 0 0.9px var(--accent), inset 0 1px 0 color-mix(in srgb, white 34%, transparent), 0 0 0 3px color-mix(in srgb, var(--accent-soft) 72%, transparent), 0 5px 18px color-mix(in srgb, var(--accent) 12%, transparent);
}
.ic {
  width: 13px;
  height: 13px;
  color: color-mix(in srgb, var(--accent) 72%, var(--text-2));
  flex-shrink: 0;
}
input {
  flex: 1;
  min-width: 0;
  border: 0;
  outline: 0;
  background: none;
  font-size: 12.5px;
  color: inherit;
}
.x {
  display: grid;
  place-items: center;
  flex: 0 0 24px;
  width: 24px;
  height: 24px;
  border-radius: 999px;
  color: color-mix(in srgb, var(--accent) 72%, var(--text-2));
  transition: color 0.15s var(--ease-out), background 0.15s var(--ease-out);
}
.x:hover {
  color: var(--accent);
  background: var(--accent-soft);
}
.x:focus-visible {
  outline: 2px solid var(--accent);
  outline-offset: 2px;
}
.x svg {
  width: 13px;
  height: 13px;
}
@media (max-width: 767px) {
  .sf {
    width: 100% !important;
  }
  input {
    font-size: 16px;
  }
}
</style>
