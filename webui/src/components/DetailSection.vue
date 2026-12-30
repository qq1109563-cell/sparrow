<script setup lang="ts">
defineProps<{ title: string; note?: string }>()
</script>

<template>
  <section class="ds">
    <header>
      <p class="t">{{ title }}<span v-if="note" class="n">{{ note }}</span></p>
      <div v-if="$slots.actions" class="a"><slot name="actions" /></div>
    </header>
    <slot />
  </section>
</template>

<style scoped>
.ds {
  display: flex;
  flex-direction: column;
  gap: 10px;
  padding: 12px 14px;
  border: 0.5px solid color-mix(in srgb, var(--glass-border) 74%, var(--border));
  border-radius: 18px;
  background: var(--glass-bg);
  box-shadow: var(--glass-specular), var(--shadow-sm);
  backdrop-filter: var(--glass-blur);
  -webkit-backdrop-filter: var(--glass-blur);
}
header {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 8px;
}
.t {
  font-size: 12px;
  font-weight: 650;
  letter-spacing: -0.01em;
}
.n {
  margin-left: 6px;
  font-weight: 400;
  color: var(--text-3);
}
.a {
  display: flex;
  gap: 6px;
  align-items: center;
}
</style>
