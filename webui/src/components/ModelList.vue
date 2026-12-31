<script setup lang="ts">
/** The models of one source (OAuth account or API channel): the same rows wherever a source lists its models. */
</script>

<template>
  <ul class="model-list"><slot /></ul>
</template>

<style scoped>
.model-list {
  list-style: none;
  margin: 0;
  padding: 0;
  display: flex;
  flex-direction: column;
  border: 0.5px solid color-mix(in srgb, var(--glass-border) 68%, var(--accent-line));
  border-radius: 18px;
  background: var(--glass-bg);
  box-shadow: var(--glass-specular), var(--shadow-sm);
  backdrop-filter: var(--glass-blur);
  -webkit-backdrop-filter: var(--glass-blur);
  overflow: hidden;
}
@media (prefers-reduced-transparency: reduce) {
  .model-list {
    background: var(--surface-solid);
    backdrop-filter: none;
    -webkit-backdrop-filter: none;
  }
}
:root[data-theme='dark'] .model-list {
  border-color: color-mix(in srgb, var(--glass-border) 82%, var(--accent-line));
}
</style>
