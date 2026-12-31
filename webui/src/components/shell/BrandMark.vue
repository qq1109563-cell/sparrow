<script setup lang="ts">
import full from '@/assets/brand/sparrow.png'
import head from '@/assets/brand/sparrow-head.png'

// Small marks (sidebar, top bar) show the head only, which stays readable at 24 px; larger ones the whole bird.
withDefaults(defineProps<{ size?: number }>(), { size: 26 })
</script>

<template>
  <img class="mark" :src="size <= 40 ? head : full" :width="size" :height="size" alt="Sparrow" title="Sparrow" draggable="false" />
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
}
</style>
