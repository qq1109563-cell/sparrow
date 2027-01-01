<script setup lang="ts">
defineProps<{
  title?: string
  subtitle?: string
  flush?: boolean
  interactive?: boolean
}>()
</script>

<template>
  <section class="card" :class="{ flush, interactive }">
    <header v-if="title || $slots.header || $slots.actions" class="card-head">
      <slot name="header">
        <div class="card-titles">
          <h3 class="card-title">
            <slot name="icon" />
            <span>{{ title }}</span>
          </h3>
          <p v-if="subtitle" class="card-sub">{{ subtitle }}</p>
        </div>
      </slot>
      <div v-if="$slots.actions" class="card-actions"><slot name="actions" /></div>
    </header>
    <div class="card-body"><slot /></div>
  </section>
</template>

<style scoped>
.card {
  position: relative;
  isolation: isolate;
  display: flex;
  flex-direction: column;
  min-width: 0;
  height: 100%;
  background: var(--rome-glass);
  border: 1px solid var(--rome-glass-border);
  border-radius: 20px;
  box-shadow: inset 0 1px 0 var(--rome-glass-highlight), var(--shadow-sm);
  -webkit-backdrop-filter: blur(10px) saturate(1.4);
  backdrop-filter: blur(10px) saturate(1.4);
}
.card::before {
  position: absolute;
  z-index: 0;
  inset: 0 0 auto;
  height: 1px;
  background: linear-gradient(90deg, transparent 6%, var(--rome-glass-highlight) 50%, transparent 94%);
  border-radius: inherit;
  content: '';
  pointer-events: none;
}
.card-head,
.card-body {
  position: relative;
  z-index: 1;
}
.card.interactive {
  cursor: pointer;
  transition: transform 0.22s var(--ease-out), background 0.22s ease, border-color 0.22s ease, box-shadow 0.22s ease;
}
.card.interactive:hover {
  transform: translateY(-2px);
  background: color-mix(in srgb, var(--surface-hover) 82%, transparent);
  border-color: color-mix(in srgb, var(--border-strong) 80%, transparent);
  box-shadow: var(--glass-specular), var(--shadow-md);
}
.card.interactive:active {
  transform: translateY(0) scale(0.995);
}
.card.interactive:focus-visible {
  outline: 2px solid var(--focus-ring);
  outline-offset: 2px;
}
:root[data-theme='dark'] .card {
  border-color: color-mix(in srgb, var(--glass-border) 100%, transparent);
  box-shadow: inset 0 1px 0 var(--rome-glass-highlight), var(--shadow-md);
}
:global(:root[data-theme='light'][data-palette='snow']) .card {
  border: 1px solid var(--border);
  box-shadow: var(--shadow-sm), 0 8px 24px color-mix(in srgb, var(--border) 28%, transparent);
}
@media (prefers-reduced-transparency: reduce) {
  .card {
    background: var(--surface-solid);
    -webkit-backdrop-filter: none;
    backdrop-filter: none;
  }
}
.card-head {
  display: flex;
  flex-wrap: wrap;
  align-items: flex-start;
  justify-content: space-between;
  gap: 8px 12px;
  padding: 14px 20px 0;
}
/* The titles give way first, so the actions stay in the top-right corner; they only wrap below on narrow screens. */
.card-titles {
  flex: 1 1 200px;
  min-width: 0;
}
.card-title {
  display: flex;
  align-items: center;
  gap: 8px;
  font-size: 14px;
  font-weight: 650;
  letter-spacing: -0.01em;
}
.card-title :deep(svg) {
  width: 16px;
  height: 16px;
  color: var(--text-2);
}
.card-sub {
  margin-top: 3px;
  font-size: 13px;
  line-height: 1.5;
  color: var(--text-3);
}
.card-actions {
  display: flex;
  align-items: center;
  gap: 6px;
  flex-shrink: 0;
}
.card-body {
  padding: 12px 20px 18px;
  flex: 1;
  min-height: 0;
  display: flex;
  flex-direction: column;
}
.card.flush .card-body {
  padding: 0;
}
.card.flush .card-head {
  padding-bottom: 12px;
}
@media (max-width: 768px) {
  .card-head {
    padding-inline: 16px;
  }
  .card-body {
    padding-inline: 16px;
  }
}
@media (prefers-reduced-motion: reduce) {
  .card.interactive {
    transition: background 0.15s ease, border-color 0.15s ease, box-shadow 0.15s ease;
  }
  .card.interactive:hover {
    transform: none;
  }
}
</style>
