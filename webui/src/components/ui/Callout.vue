<script setup lang="ts">
withDefaults(
  defineProps<{
    tone?: 'info' | 'success' | 'warning' | 'danger'
    compact?: boolean
  }>(),
  { tone: 'info', compact: false },
)
</script>

<template>
  <div class="callout" :class="[`tone-${tone}`, { compact }]">
    <div class="message"><slot /></div>
    <div v-if="$slots.actions" class="actions"><slot name="actions" /></div>
  </div>
</template>

<style scoped>
.callout {
  --callout-accent: var(--blue);
  --callout-bg: color-mix(in srgb, var(--callout-accent) 10%, var(--surface-solid));
  --callout-border: color-mix(in srgb, var(--callout-accent) 34%, var(--border));
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 12px;
  min-width: 0;
  padding: 12px 14px;
  border: 1px solid var(--callout-border);
  border-radius: 14px;
  background: var(--callout-bg);
  color: var(--text);
}
.tone-success { --callout-accent: var(--green); }
.tone-warning { --callout-accent: var(--orange); }
.tone-danger { --callout-accent: var(--red); }
:global(:root[data-theme='light'][data-palette='snow']) .callout {
  --callout-bg: color-mix(in srgb, var(--callout-accent) 14%, var(--surface-solid));
  --callout-border: color-mix(in srgb, var(--callout-accent) 52%, var(--border));
}
.message {
  min-width: 0;
  color: var(--text);
  font-size: 13px;
  line-height: 1.45;
}
.actions {
  display: flex;
  flex: 0 0 auto;
  align-items: center;
  gap: 8px;
}
.compact { padding-block: 8px; }
@media (max-width: 560px) {
  .callout {
    align-items: flex-start;
    flex-direction: column;
  }
}
@media (prefers-reduced-transparency: reduce) {
  .callout { background: var(--surface-solid); }
}
</style>
