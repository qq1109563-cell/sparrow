<script setup lang="ts">
import { computed } from 'vue'
import { ChevronLeft, ChevronRight } from '@lucide/vue'

const props = defineProps<{ page: number; pageSize: number; total: number; disabled?: boolean }>()
const emit = defineEmits<{ 'update:page': [page: number] }>()
const pages = computed(() => Math.max(1, Math.ceil(props.total / props.pageSize)))
</script>

<template>
  <div v-if="pages > 1" class="pager">
    <span class="info">共 {{ total }} 条 · 第 {{ page }}/{{ pages }} 页</span>
    <div class="actions">
      <button type="button" :disabled="disabled || page <= 1" aria-label="上一页" @click="emit('update:page', page - 1)"><ChevronLeft /></button>
      <button type="button" :disabled="disabled || page >= pages" aria-label="下一页" @click="emit('update:page', page + 1)"><ChevronRight /></button>
    </div>
  </div>
</template>

<style scoped>
.pager {
  display: flex;
  align-items: center;
  justify-content: flex-end;
  gap: 10px;
  padding: 10px 0 0;
}
.info {
  margin-right: auto;
  padding: 5px 10px;
  border-radius: 999px;
  background: color-mix(in srgb, var(--rome-glass) 72%, var(--surface-sunken));
  font-size: 12px;
  color: var(--text-3);
  font-variant-numeric: tabular-nums;
}
.actions {
  display: inline-flex;
  gap: 3px;
  padding: 3px;
  border: 1px solid var(--rome-glass-border);
  border-radius: 999px;
  background: var(--rome-glass);
  box-shadow: inset 0 1px 0 var(--rome-glass-highlight), var(--shadow-sm);
  backdrop-filter: blur(18px) saturate(150%);
  -webkit-backdrop-filter: blur(18px) saturate(150%);
}
button {
  display: grid;
  place-items: center;
  width: 32px;
  height: 28px;
  border-radius: 999px;
  background: transparent;
  color: var(--text-2);
  transition: color 0.18s var(--ease-out), background 0.18s var(--ease-out), transform 0.2s var(--ease-spring);
}
button:hover:not(:disabled) {
  background: color-mix(in srgb, var(--rome-primary-solid) 14%, transparent);
  color: var(--text);
}
button:active:not(:disabled) {
  transform: scale(0.86);
  background: color-mix(in srgb, var(--rome-primary-solid) 20%, transparent);
  color: var(--accent);
}
button:disabled {
  color: var(--text-3);
  background: color-mix(in srgb, var(--surface-sunken) 72%, transparent);
  opacity: 0.72;
  cursor: not-allowed;
}
button:focus-visible {
  outline: 2px solid var(--accent-line);
  outline-offset: 2px;
  z-index: 1;
}
button svg {
  width: 15px;
  height: 15px;
}
@media (prefers-reduced-motion: reduce) {
  button { transition: none; }
}
@media (max-width: 420px) {
  .pager { gap: 6px; }
  .info {
    padding-inline: 8px;
    font-size: 11px;
    white-space: nowrap;
  }
  .actions { gap: 1px; padding: 2px; }
  button { width: 29px; height: 27px; }
}
</style>
