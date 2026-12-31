<script setup lang="ts">
defineProps<{ modelValue: string | null | undefined; rows?: number; placeholder?: string; mono?: boolean; disabled?: boolean; invalid?: boolean }>()
const emit = defineEmits<{ 'update:modelValue': [value: string] }>()
</script>

<template>
  <textarea
    class="ctl area"
    :class="{ mono, disabled, invalid }"
    :value="modelValue ?? ''"
    :rows="rows || 4"
    :placeholder="placeholder"
    :disabled="disabled"
    spellcheck="false"
    @input="emit('update:modelValue', ($event.target as HTMLTextAreaElement).value)"
  />
</template>

<style scoped>
.area {
  height: auto;
  min-height: 96px;
  max-height: min(480px, 60dvh);
  padding: 10px 12px;
  line-height: 1.5;
  resize: vertical;
  overflow-y: auto;
  scrollbar-width: thin;
  scrollbar-color: color-mix(in srgb, var(--rome-primary-solid) 48%, var(--border-strong)) transparent;
  -webkit-text-size-adjust: 100%;
}
.area:hover {
  box-shadow: inset 0 0 0 0.85px color-mix(in srgb, var(--rome-primary-solid) 52%, var(--border-strong)),
    inset 0 1px 0 color-mix(in srgb, white 34%, transparent),
    0 3px 8px color-mix(in srgb, var(--rome-primary-solid) 10%, transparent);
}
.area.mono {
  tab-size: 2;
  font-variant-ligatures: none;
  white-space: pre-wrap;
  overflow-wrap: anywhere;
}
.area::-webkit-scrollbar {
  width: 8px;
}
.area::-webkit-scrollbar-thumb {
  border: 2px solid transparent;
  border-radius: 999px;
  background: color-mix(in srgb, var(--rome-primary-solid) 48%, var(--border-strong));
  background-clip: padding-box;
}
.area::-webkit-scrollbar-thumb:hover {
  background: color-mix(in srgb, var(--rome-primary-solid) 70%, var(--border-strong));
  background-clip: padding-box;
}
:root[data-theme='dark'] .area::placeholder {
  color: color-mix(in srgb, var(--text-3) 92%, white);
  opacity: 1;
}
@media (max-width: 767px) {
  .area {
    font-size: 16px;
    min-height: 112px;
  }
}
</style>
