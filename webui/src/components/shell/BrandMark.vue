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
  border: 1px solid var(--glass-border, rgba(255, 255, 255, 0.28));
  border-radius: 31%;
  object-fit: cover;
  background: var(--glass-bg, rgba(255, 255, 255, 0.12));
  box-shadow:
    inset 0 1px 0 rgba(255, 255, 255, 0.34),
    inset 0 -1px 2px rgba(0, 0, 0, 0.12),
    0 8px 16px -9px rgba(0, 0, 0, 0.5),
    0 1px 2px rgba(0, 0, 0, 0.18);
  user-select: none;
}
</style>
