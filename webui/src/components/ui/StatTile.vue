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
  gap: 9px;
  padding: 18px 20px 16px;
  overflow: hidden;
  background: var(--rome-glass);
  border: 1px solid var(--rome-glass-border);
  border-radius: var(--radius-lg, 20px);
  box-shadow: inset 0 1px 0 var(--rome-glass-highlight), var(--shadow-sm);
  -webkit-backdrop-filter: blur(10px) saturate(1.4);
  backdrop-filter: blur(10px) saturate(1.4);
}
.tile.interactive {
  cursor: pointer;
  transition: transform 180ms var(--ease-spring, cubic-bezier(.2, .8, .2, 1)), box-shadow 180ms ease, border-color 180ms ease;
}
.tile.interactive:hover {
  transform: translateY(-2px);
  border-color: color-mix(in srgb, var(--c) 28%, var(--rome-glass-border));
  box-shadow: inset 0 1px 0 var(--rome-glass-highlight), 0 10px 24px color-mix(in srgb, var(--c) 12%, transparent);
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
  background: linear-gradient(145deg, color-mix(in srgb, var(--c) 19%, transparent), color-mix(in srgb, var(--c) 8%, transparent));
  color: var(--c);
  box-shadow: inset 0 1px 0 rgb(255 255 255 / 30%), 0 4px 10px color-mix(in srgb, var(--c) 12%, transparent);
}
.ic :deep(svg) {
  width: 16px;
  height: 16px;
}
.label {
  flex: 1 0 auto;
  max-width: calc(100% - 36px);
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
  font-size: 13px;
  color: var(--text-2);
}
.delta {
  flex-shrink: 0;
  margin-left: auto;
  font-size: 12px;
  font-weight: 500;
  font-variant-numeric: tabular-nums;
  white-space: nowrap;
  color: var(--text-3);
  cursor: default;
}
.delta.good {
  color: var(--green);
}
.delta.bad {
  color: var(--red);
}
.value {
  position: relative;
  z-index: 1;
  font-size: 28px;
  font-weight: 750;
  line-height: 1.15;
  letter-spacing: -0.03em;
  font-variant-numeric: tabular-nums lining-nums;
  font-feature-settings: 'tnum' 1, 'lnum' 1;
  white-space: nowrap;
}
.value small {
  margin-left: 2px;
  font-size: 13px;
  font-weight: 500;
  letter-spacing: -0.01em;
  color: var(--text-3);
}
.v-green { color: var(--green); }
.v-red { color: var(--red); }
.v-orange { color: var(--orange); }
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
  font-size: 12.5px;
}
.dense .value {
  font-size: 23px;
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
