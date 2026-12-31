<script setup lang="ts">
import { computed, ref } from 'vue'
import { Check, Search } from '@lucide/vue'

const props = withDefaults(
  defineProps<{
    modelValue: string[]
    options: { value: string; label?: string; hint?: string; disabled?: boolean }[]
    searchable?: boolean
    maxHeight?: string
    emptyText?: string
  }>(),
  { searchable: true, maxHeight: '320px', emptyText: '没有可选项' },
)
const emit = defineEmits<{ 'update:modelValue': [value: string[]] }>()

const q = ref('')
const selected = computed(() => new Set(props.modelValue))
const visible = computed(() => {
  const s = q.value.trim().toLowerCase()
  if (!s) return props.options
  return props.options.filter((o) => (o.label || o.value).toLowerCase().includes(s) || o.value.toLowerCase().includes(s))
})

function toggle(value: string): void {
  const next = new Set(selected.value)
  if (next.has(value)) next.delete(value)
  else next.add(value)
  emit('update:modelValue', props.options.map((o) => o.value).filter((v) => next.has(v)))
}
function selectVisible(on: boolean): void {
  const next = new Set(selected.value)
  for (const o of visible.value) if (!o.disabled) on ? next.add(o.value) : next.delete(o.value)
  emit('update:modelValue', props.options.map((o) => o.value).filter((v) => next.has(v)))
}
function invertVisible(): void {
  const next = new Set(selected.value)
  for (const o of visible.value) if (!o.disabled) next.has(o.value) ? next.delete(o.value) : next.add(o.value)
  emit('update:modelValue', props.options.map((o) => o.value).filter((v) => next.has(v)))
}
</script>

<template>
  <div class="cl">
    <div class="bar">
      <div v-if="searchable" class="ctl search">
        <Search />
        <input v-model="q" placeholder="搜索" aria-label="搜索选项" />
      </div>
      <span class="count num">{{ modelValue.length }}/{{ options.length }}</span>
      <button type="button" @click="selectVisible(true)">全选</button>
      <button type="button" @click="selectVisible(false)">清空</button>
      <button type="button" @click="invertVisible">反选</button>
    </div>
    <div class="list" :style="{ maxHeight }">
      <p v-if="!visible.length" class="none">{{ emptyText }}</p>
      <button
        v-for="o in visible"
        :key="o.value"
        type="button"
        class="item"
        :class="{ on: selected.has(o.value) }"
        :disabled="o.disabled"
        :aria-pressed="selected.has(o.value)"
        :title="o.hint ? `${o.label || o.value} · ${o.hint}` : (o.label || o.value)"
        @click="toggle(o.value)"
      >
        <span class="box"><Check v-if="selected.has(o.value)" /></span>
        <span class="text">
          <span class="label">{{ o.label || o.value }}</span>
          <span v-if="o.hint" class="hint">{{ o.hint }}</span>
        </span>
      </button>
    </div>
  </div>
</template>

<style scoped>
.cl {
  border: 1px solid var(--rome-glass-border);
  border-radius: var(--radius-lg);
  background: var(--rome-glass);
  box-shadow: inset 0 1px 0 var(--rome-glass-highlight), var(--shadow-sm);
  -webkit-backdrop-filter: blur(10px) saturate(1.4);
  backdrop-filter: blur(10px) saturate(1.4);
  overflow: hidden;
}
.bar {
  display: flex;
  align-items: center;
  gap: 6px;
  padding: 9px 10px;
  background: color-mix(in srgb, var(--rome-glass) 72%, var(--surface-sunken));
  border-bottom: 1px solid var(--rome-glass-border);
}
.search {
  flex: 1;
  display: flex;
  align-items: center;
  gap: 6px;
  min-width: 100px;
  height: 30px;
  padding: 0 10px;
  border: 1px solid var(--rome-glass-border);
  border-radius: 999px;
  background: var(--rome-glass);
  transition: border-color 0.2s var(--ease-out), box-shadow 0.2s var(--ease-out);
}
.search:focus-within {
  border-color: var(--accent-line);
  box-shadow: 0 0 0 3px color-mix(in srgb, var(--rome-primary-solid) 24%, transparent);
}
.search svg {
  width: 13px;
  height: 13px;
  color: var(--text-3);
}
.search input {
  flex: 1;
  min-width: 0;
  border: 0;
  outline: 0;
  background: none;
  font-size: 12.5px;
}
.count {
  padding: 3px 8px;
  border-radius: 999px;
  background: var(--fill-2);
  font-size: 11px;
  color: var(--text-3);
  margin-left: auto;
}
.bar button {
  padding: 5px 8px;
  border-radius: 999px;
  font-size: 12px;
  color: var(--accent);
  white-space: nowrap;
  transition: background 0.18s var(--ease-out), transform 0.18s var(--ease-spring);
}
.bar button:hover {
  background: color-mix(in srgb, var(--rome-primary-solid) 20%, transparent);
}
.bar button:active {
  transform: scale(0.94);
}
.bar button:focus-visible,
.item:focus-visible,
.search input:focus-visible {
  outline: 2px solid var(--accent-line);
  outline-offset: 2px;
}
.list {
  overflow-y: auto;
  padding: 7px;
}
.item {
  display: flex;
  align-items: center;
  gap: 9px;
  width: 100%;
  min-height: 40px;
  padding: 7px 10px;
  border-radius: var(--radius-sm);
  text-align: left;
  transition: background 0.18s var(--ease-out), transform 0.18s var(--ease-spring);
}
.item:hover:not(:disabled) {
  background: var(--fill-3);
}
.item:active:not(:disabled) {
  transform: scale(0.985);
}
.item.on {
  background: color-mix(in srgb, var(--rome-primary-solid) 18%, transparent);
}
.item:disabled {
  opacity: 0.45;
}
.box {
  width: 19px;
  height: 19px;
  border: 1px solid var(--rome-glass-border);
  border-radius: 6px;
  display: grid;
  place-items: center;
  flex-shrink: 0;
  background: color-mix(in srgb, var(--rome-glass-highlight) 52%, transparent);
  color: var(--rome-primary-contrast);
  transition: background 0.2s var(--ease-out), border-color 0.2s var(--ease-out), transform 0.2s var(--ease-spring);
}
.on .box {
  border-color: transparent;
  background: linear-gradient(145deg, var(--rome-primary-hover), var(--rome-primary-solid));
  box-shadow: inset 0 1px 0 var(--rome-glass-highlight), 0 3px 10px color-mix(in srgb, var(--rome-primary-solid) 24%, transparent);
  transform: scale(1.04);
}
.box svg {
  width: 12px;
  height: 12px;
  stroke-width: 3;
}
.text {
  display: flex;
  flex-direction: column;
  min-width: 0;
}
.label {
  font-size: 12.5px;
  font-family: var(--font-mono);
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
}
.hint {
  font-size: 11px;
  color: var(--text-3);
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
}
.none {
  padding: 22px 16px;
  text-align: center;
  font-size: 12px;
  color: var(--text-3);
}
@media (prefers-reduced-motion: reduce) {
  .search, .bar button, .item, .box { transition: none; }
}
</style>
