<script setup lang="ts">
import full from '@/assets/brand/sparrow.png'
import head from '@/assets/brand/sparrow-head.png'

// Small marks (sidebar, top bar) show the head only, which stays readable at 24 px; larger ones the whole bird.
withDefaults(defineProps<{ size?: number }>(), { size: 26 })
</script>

<template>
  <img class="mark" :src="size <= 40 ? head : full" :width="size" :height="size" alt="Sparrow" title="Sparrow" decoding="async" draggable="false" />
</template>

<style scoped>
.mark {
  display: block;
  flex-shrink: 0;
  border: 1px solid var(--rome-glass-border);
  border-radius: 31%;
  object-fit: cover;
  background: var(--rome-glass);
  box-shadow:
    inset 0 1px 0 var(--rome-glass-highlight),
    inset 0 -1px 2px color-mix(in srgb, var(--rome-primary-contrast) 20%, transparent),
    0 8px 18px -10px color-mix(in srgb, var(--rome-title) 52%, transparent),
    0 2px 4px color-mix(in srgb, var(--rome-primary-contrast) 20%, transparent);
  user-select: none;
  image-rendering: auto;
  will-change: transform;
  transition: transform 0.35s var(--ease-spring, cubic-bezier(0.34, 1.56, 0.64, 1)), box-shadow 0.25s ease;
}
.mark:hover {
  transform: translateY(-1px) rotate(-1deg);
  box-shadow:
    inset 0 1px 0 var(--rome-glass-highlight),
    inset 0 -1px 2px color-mix(in srgb, var(--rome-primary-contrast) 20%, transparent),
    0 10px 22px -10px color-mix(in srgb, var(--rome-title) 58%, transparent),
    0 2px 4px color-mix(in srgb, var(--rome-primary-contrast) 20%, transparent);
}
@media (prefers-reduced-motion: reduce) {
  .mark {
    transition: none;
    will-change: auto;
  }
  .mark:hover {
    transform: none;
  }
}
@media (prefers-reduced-transparency: reduce) {
  .mark {
    background: var(--surface-solid);
    box-shadow: var(--shadow-sm);
  }
}
</style>
