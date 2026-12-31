<script setup lang="ts">
defineProps<{ title?: string; note?: string }>()
</script>

<template>
  <section class="sb">
    <header v-if="title || $slots.actions" class="sbh">
      <p class="sbt">{{ title }}<span v-if="note" class="sbn">{{ note }}</span></p>
      <div v-if="$slots.actions" class="sba"><slot name="actions" /></div>
    </header>
    <slot />
    <footer v-if="$slots.footer" class="sbf"><slot name="footer" /></footer>
  </section>
</template>

<style scoped>
.sb {
  display: flex;
  flex-direction: column;
  gap: 8px;
  padding: 11px 12px;
  border: 0.5px solid color-mix(in srgb, var(--glass-border) 68%, var(--accent-line));
  border-radius: 18px;
  background: var(--glass-bg);
  box-shadow: var(--glass-specular), var(--shadow-sm);
  backdrop-filter: var(--glass-blur);
  -webkit-backdrop-filter: var(--glass-blur);
  min-width: 0;
  font-variant-numeric: tabular-nums;
}
.sbh {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 8px;
  min-height: 20px;
}
.sbt {
  font-size: 11.5px;
  line-height: 1.35;
  font-weight: 600;
  color: var(--text);
}
.sbn {
  margin-left: 6px;
  font-size: 10.5px;
  line-height: 1.3;
  font-weight: 400;
  color: color-mix(in srgb, var(--text-2) 78%, var(--text-3));
}
.sba {
  display: flex;
  gap: 4px;
  margin-right: -6px;
}
.sbf {
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  justify-content: flex-end;
  gap: 6px;
  padding-top: 7px;
  border-top: 0.5px solid var(--hairline);
}
@media (prefers-reduced-transparency: reduce) {
  .sb {
    background: var(--surface-solid);
    backdrop-filter: none;
    -webkit-backdrop-filter: none;
  }
}
:root[data-theme='dark'] .sbn {
  color: color-mix(in srgb, var(--text-2) 90%, var(--text-3));
}
</style>
