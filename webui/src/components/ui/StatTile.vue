<script setup lang="ts">
import { computed, getCurrentInstance, type Component } from 'vue'
import Spark from './Spark.vue'

export type Tone = 'blue' | 'green' | 'orange' | 'red' | 'purple' | 'teal' | 'cyan' | 'indigo' | 'pink'

withDefaults(
  defineProps<{
    label: string
    value?: string | number | null
    unit?: string
    sub?: string
    icon?: Component
    tone?: Tone
    valueTone?: 'green' | 'red' | 'orange' | ''
    spark?: number[]
    /** Change against the previous period, shown top right (see utils/compare). */
    delta?: { text: string; tone: 'flat' | 'up' | 'down' | 'good' | 'bad'; title?: string } | null
    loading?: boolean
    dense?: boolean
  }>(),
  { value: null, unit: '', sub: '', icon: undefined, tone: 'blue', valueTone: '', spark: undefined, delta: null, loading: false, dense: false },
)
const emit = defineEmits<{ click: [] }>()
const instance = getCurrentInstance()
const interactive = computed(() => Boolean(instance?.vnode.props?.onClick))
function onKeyActivate(): void {
  if (interactive.value) emit('click')
}
</script>

<template>
  <div
    class="tile"
    :class="[`t-${tone}`, { dense, interactive }]"
    :role="interactive ? 'button' : undefined"
    :tabindex="interactive ? 0 : undefined"
    @click="emit('click')"
    @keydown.enter.prevent="onKeyActivate"
    @keydown.space.prevent="onKeyActivate"
  >
    <div class="head">
      <span v-if="icon" class="ic"><component :is="icon" /></span>
      <span class="label">{{ label }}</span>
      <span v-if="delta" class="delta" :class="delta.tone" :title="delta.title">{{ delta.text }}</span>
      <slot name="extra" />
    </div>
    <div class="value num" :class="valueTone ? `v-${valueTone}` : ''">
      <span v-if="loading && (value === null || value === undefined)" class="ph" />
      <template v-else>{{ value ?? '—' }}<small v-if="unit">{{ unit }}</small></template>
    </div>
    <p class="sub"><slot name="sub">{{ sub || '\u00a0' }}</slot></p>
    <Spark v-if="spark && spark.length > 1" class="trend" :values="spark" color="var(--c)" :height="dense ? 22 : 28" />
  </div>
</template>

<style scoped>
.tile {
  --c: var(--accent);
  position: relative;
  min-width: 0;
  min-height: 120px;
  display: flex;
  flex-direction: column;
  gap: 8px;
  padding: 16px 18px 15px;
  overflow: hidden;
  background: var(--rome-glass);
  border: 1px solid var(--border);
  border-radius: 16px;
  box-shadow: inset 0 1px 0 var(--rome-glass-highlight), 0 1px 2px rgb(15 23 42 / 5%), 0 6px 20px -12px rgb(15 23 42 / 14%);
  -webkit-backdrop-filter: blur(10px) saturate(1.4);
  backdrop-filter: blur(10px) saturate(1.4);
}
:root[data-theme='dark'] .tile {
  border-color: var(--border);
  box-shadow: inset 0 1px 0 var(--rome-glass-highlight), 0 1px 2px rgb(0 0 0 / 28%), 0 10px 26px -14px rgb(0 0 0 / 52%);
}
:root[data-theme='light'][data-palette='snow'] .tile {
  background: var(--surface-solid);
  border-color: var(--border);
  box-shadow: 0 1px 2px rgb(15 23 42 / 6%), 0 6px 18px -10px rgb(15 23 42 / 12%);
}
.tile.interactive {
  cursor: pointer;
  transition: transform 180ms var(--ease-out), box-shadow 180ms ease, border-color 180ms ease;
}
.tile.interactive:hover {
  transform: translateY(-1.5px);
  border-color: var(--border-strong);
  box-shadow: inset 0 1px 0 var(--rome-glass-highlight), 0 4px 12px -4px rgb(15 23 42 / 10%), 0 12px 26px -14px rgb(15 23 42 / 18%);
}
.tile.interactive:active {
  transform: translateY(0) scale(.99);
}
.tile.interactive:focus-visible {
  outline: 2px solid var(--focus-ring);
  outline-offset: 2px;
}
.t-blue, .t-cyan { --c: var(--rome-primary-solid); }
.t-green { --c: var(--green); }
.t-orange { --c: var(--orange); }
.t-red { --c: var(--red); }
.t-purple { --c: var(--purple); }
.t-teal { --c: var(--teal); }
.t-cyan { --c: var(--rome-primary-solid); }
.t-indigo { --c: var(--indigo); }
.t-pink { --c: var(--accent); }
/* The label is never squeezed by the change: on a narrow tile the change wraps to its own line. */
.head {
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  gap: 2px 8px;
  min-width: 0;
}
.ic {
  display: grid;
  place-items: center;
  width: 28px;
  height: 28px;
  flex-shrink: 0;
  border-radius: 8px;
  background: color-mix(in srgb, var(--c) 10%, transparent);
  border: 1px solid color-mix(in srgb, var(--c) 18%, transparent);
  color: var(--c);
}
.ic :deep(svg) {
  width: 15px;
  height: 15px;
}
.label {
  flex: 1 0 auto;
  max-width: calc(100% - 36px);
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
  font-size: 12.5px;
  font-weight: 500;
  color: var(--text-2);
}
.delta {
  flex-shrink: 0;
  margin-left: auto;
  font-size: 11.5px;
  font-weight: 550;
  font-variant-numeric: tabular-nums;
  white-space: nowrap;
  color: var(--text-3);
  cursor: default;
}
.delta.good {
  color: var(--text-green, var(--green));
}
.delta.bad {
  color: var(--text-red, var(--red));
}
.value {
  position: relative;
  z-index: 1;
  font-size: 28px;
  font-weight: 700;
  line-height: 1.15;
  letter-spacing: -0.025em;
  font-variant-numeric: tabular-nums lining-nums;
  font-feature-settings: 'tnum' 1, 'lnum' 1;
  white-space: nowrap;
}
.value small {
  margin-left: 3px;
  font-size: 12.5px;
  font-weight: 500;
  letter-spacing: -0.005em;
  color: var(--text-3);
}
.v-green { color: var(--text-green, var(--green)); }
.v-red { color: var(--text-red, var(--red)); }
.v-orange { color: var(--text-orange, var(--orange)); }
.ph {
  display: inline-block;
  width: 72px;
  height: 22px;
  border-radius: 6px;
  background: var(--fill-2);
  vertical-align: middle;
}
.sub {
  position: relative;
  z-index: 1;
  font-size: 12px;
  line-height: 1.45;
  color: var(--text-3);
  display: -webkit-box;
  -webkit-box-orient: vertical;
  -webkit-line-clamp: 2;
  overflow: hidden;
}
:root[data-theme='dark'] .sub {
  color: color-mix(in srgb, var(--text-2) 82%, var(--text-3));
}
.trend {
  margin-top: auto;
  padding-top: 2px;
}
.dense {
  min-height: 98px;
  gap: 6px;
  padding: 14px 16px 12px;
}
.dense .ic {
  width: 24px;
  height: 24px;
  border-radius: 7px;
}
.dense .ic :deep(svg) {
  width: 14px;
  height: 14px;
}
.dense .label {
  font-size: 12px;
}
.dense .value {
  font-size: 23px;
}
@media (prefers-reduced-transparency: reduce) {
  .tile {
    background: var(--surface-solid);
    -webkit-backdrop-filter: none;
    backdrop-filter: none;
  }
}
@media (prefers-reduced-motion: reduce) {
  .tile.interactive {
    transition: none;
  }
  .tile.interactive:hover,
  .tile.interactive:active {
    transform: none;
  }
}
</style>
