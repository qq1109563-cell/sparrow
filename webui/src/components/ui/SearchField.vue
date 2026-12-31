<script setup lang="ts">
import { Search, X } from '@lucide/vue'

defineProps<{ modelValue: string; placeholder?: string; width?: string }>()
const emit = defineEmits<{ 'update:modelValue': [value: string] }>()
</script>

<template>
  <div class="ctl sf" :style="{ width: width || '240px' }">
    <Search class="ic" />
    <input
      :value="modelValue"
      :placeholder="placeholder || '搜索'"
      spellcheck="false"
      @input="emit('update:modelValue', ($event.target as HTMLInputElement).value)"
    />
    <button v-if="modelValue" type="button" class="x" aria-label="清除" @click="emit('update:modelValue', '')"><X /></button>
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
  box-shadow: inset 0 0 0 0.75px color-mix(in srgb, #ecd2dd 56%, var(--border-strong)),
    inset 0 1px 0 color-mix(in srgb, white 30%, transparent), 0 1px 2px rgba(0, 0, 0, 0.04);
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
