<script setup lang="ts">
defineProps<{ w?: string; h?: string; r?: string }>()
</script>

<template>
  <span class="sk" aria-hidden="true" role="presentation" :style="{ width: w || '100%', height: h || '12px', borderRadius: r || '6px' }" />
</template>

<style scoped>
/* Stays invisible for fast loads, then breathes slowly in sync with every other placeholder. */
.sk {
  position: relative;
  display: block;
  overflow: hidden;
  background: color-mix(in srgb, var(--rome-empty) 78%, var(--fill-2));
  opacity: 0;
  box-shadow: inset 0 1px 0 color-mix(in srgb, #fff 20%, transparent);
  animation:
    sk-in 0.35s ease-out 0.3s forwards,
    sk-breathe 2.4s ease-in-out 0.65s infinite alternate;
}
.sk::before {
  position: absolute;
  inset: 0;
  content: '';
  background: color-mix(in srgb, #fff 70%, var(--rome-empty));
  opacity: 0.42;
}
:root[data-theme='dark'] .sk {
  background: color-mix(in srgb, #3a2947 82%, var(--fill-2));
}
:root[data-theme='dark'] .sk::before {
  background: #4c3659;
  opacity: 0.3;
}
.sk::after {
  position: absolute;
  inset: 0;
  content: '';
  background: linear-gradient(105deg, transparent 20%, color-mix(in srgb, #fff 18%, transparent) 48%, transparent 75%);
  transform: translateX(-120%);
  animation: sk-shimmer 2.2s ease-in-out 0.65s infinite;
}
@keyframes sk-in {
  to {
    opacity: 0.85;
  }
}
@keyframes sk-breathe {
  from {
    opacity: 0.85;
  }
  to {
    opacity: 0.45;
  }
}
@keyframes sk-shimmer {
  to {
    transform: translateX(120%);
  }
}
@media (prefers-reduced-motion: reduce) {
  .sk,
  .sk::after {
    animation: none;
  }
  .sk {
    opacity: 0.85;
  }
  .sk::after {
    display: none;
  }
}
</style>
