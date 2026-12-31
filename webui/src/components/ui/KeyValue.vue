<script setup lang="ts">
defineProps<{
  items: { label: string; value?: string | number | null; mono?: boolean; tone?: 'green' | 'red' | 'orange' | 'blue'; full?: boolean; private?: boolean }[]
  columns?: 1 | 2 | 3
}>()
</script>

<template>
  <dl class="kv" :style="{ '--cols': columns || 2 }">
    <div v-for="(it, i) in items" :key="i" class="item" :class="{ full: it.full }">
      <dt>{{ it.label }}</dt>
      <dd :class="[{ mono: it.mono }, it.tone ? `c-${it.tone}` : '']" :data-private="it.private ? '' : undefined">
        <slot :name="`v${i}`" :item="it">{{ it.value === null || it.value === undefined || it.value === '' ? '—' : it.value }}</slot>
      </dd>
    </div>
  </dl>
</template>

<style scoped>
.kv {
  display: grid;
  grid-template-columns: repeat(var(--cols), minmax(0, 1fr));
  gap: 0 18px;
  margin: 0;
  padding: 4px 14px;
  border: 1px solid var(--rome-glass-border);
  border-radius: var(--radius-lg, 20px);
  background: var(--rome-glass);
  box-shadow: inset 0 1px 0 var(--rome-glass-highlight), var(--shadow-sm);
  -webkit-backdrop-filter: blur(10px) saturate(1.4);
  backdrop-filter: blur(10px) saturate(1.4);
}
.item {
  display: grid;
  grid-template-columns: minmax(72px, auto) minmax(0, 1fr);
  align-items: baseline;
  gap: 12px;
  min-width: 0;
  min-height: 40px;
  padding: 10px 0;
  border-bottom: 1px solid var(--rome-glass-border);
}
.item.full {
  grid-column: 1 / -1;
}
dt {
  min-width: 0;
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
  font-size: 12px;
  color: var(--text-2);
}
dd {
  min-width: 0;
  margin: 2px 0 0;
  font-size: 12.5px;
  line-height: 1.4;
  text-align: right;
  overflow-wrap: anywhere;
  word-break: break-word;
  color: var(--text);
}
dd.mono {
  font-family: var(--font-mono);
  font-variant-numeric: tabular-nums;
  font-size: 11.5px;
  letter-spacing: -0.015em;
}
@media (max-width: 640px) {
  .kv {
    grid-template-columns: minmax(0, 1fr);
  }
  .item {
    grid-template-columns: minmax(0, 1fr);
    gap: 4px;
  }
  dd {
    text-align: left;
  }
}
@media (prefers-reduced-transparency: reduce) {
  .kv {
    background: var(--surface-solid);
    -webkit-backdrop-filter: none;
    backdrop-filter: none;
  }
}
</style>
