<script setup lang="ts">
import { openModel } from '@/links'

/**
 * One model of a source. `off` greys the row out (disabled here or in the model center);
 * `meta` is the limits line; problem badges go into #badges, controls into #side, extra lines into the default slot.
 */
defineProps<{ id: string; off?: boolean; meta?: string; metaTitle?: string }>()
</script>

<template>
  <li class="row" :class="{ off }">
    <div class="main">
      <p class="line">
        <button type="button" class="mid mono truncate" :title="`查看模型 ${id}`" @click="openModel(id)">{{ id }}</button>
        <slot name="badges" />
      </p>
      <p class="meta truncate" :title="metaTitle">{{ meta || '暂无元数据' }}</p>
      <slot />
    </div>
    <div v-if="$slots.side" class="side"><slot name="side" /></div>
  </li>
</template>

<style scoped>
.row {
  display: flex;
  align-items: center;
  gap: 10px;
  min-height: 44px;
  padding: 7px 11px;
  border-bottom: 0.5px solid var(--hairline);
  transition: background 0.18s var(--ease-out), box-shadow 0.18s var(--ease-out);
  min-width: 0;
}
.row:last-child {
  border-bottom: 0;
}
.row:hover {
  background: color-mix(in srgb, var(--accent-soft) 54%, var(--glass-bg));
  box-shadow: inset 3px 0 0 color-mix(in srgb, var(--accent) 58%, transparent);
}
.row:focus-within {
  background: color-mix(in srgb, var(--accent-soft) 62%, var(--glass-bg));
  box-shadow: inset 3px 0 0 var(--accent);
}
.row.off .main {
  opacity: 0.62;
}
.main {
  flex: 1;
  min-width: 0;
  display: flex;
  flex-direction: column;
  gap: 1px;
}
.line {
  display: flex;
  align-items: center;
  gap: 6px;
  min-width: 0;
  flex-wrap: wrap;
}
.mid {
  font-size: 12.5px;
  font-weight: 600;
  color: var(--text);
  text-align: left;
  max-width: 100%;
  min-width: 0;
  overflow-wrap: anywhere;
  white-space: normal;
  line-height: 1.3;
}
.mid:hover {
  color: var(--accent);
  text-decoration: none;
}
.meta,
.main :slotted(.sub) {
  font-size: 11px;
  color: color-mix(in srgb, var(--text-2) 78%, var(--text-3));
  overflow-wrap: anywhere;
}
.side {
  display: flex;
  align-items: center;
  gap: 6px;
  flex-shrink: 0;
}
@media (max-width: 560px) {
  .row {
    align-items: flex-start;
    padding-inline: 9px;
  }
  .line {
    align-items: flex-start;
  }
  .side {
    align-self: center;
  }
}
@media (prefers-reduced-transparency: reduce) {
  .row:hover, .row:focus-within {
    background: var(--fill-2);
  }
}
:root[data-theme='dark'] .meta,
:root[data-theme='dark'] .main :slotted(.sub) {
  color: color-mix(in srgb, var(--text-2) 90%, var(--text-3));
}
</style>
