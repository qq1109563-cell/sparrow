<script setup lang="ts">
withDefaults(
  defineProps<{
    tone?: 'neutral' | 'blue' | 'green' | 'orange' | 'red' | 'purple' | 'teal' | 'yellow' | 'pink'
    mono?: boolean
    dot?: boolean
  }>(),
  { tone: 'neutral' },
)
</script>

<template>
  <span class="badge" :class="[`t-${tone}`, { mono }]">
    <i v-if="dot" class="dot" />
    <slot />
  </span>
</template>

<style scoped>
.badge {
  display: inline-flex;
  align-items: center;
  gap: 4px;
  height: 20px;
  padding: 0 8px;
  border-radius: 999px;
  font-size: 11px;
  font-weight: 550;
  line-height: 1;
  white-space: nowrap;
  color: var(--badge-fg, var(--tone));
  background: color-mix(in srgb, var(--tone) 14%, transparent);
  border: 0.5px solid color-mix(in srgb, var(--tone) 28%, transparent);
  box-shadow: var(--glass-specular);
  -webkit-backdrop-filter: blur(14px) saturate(150%);
  backdrop-filter: blur(14px) saturate(150%);
}
.mono {
  font-family: var(--font-mono);
  font-size: 10.5px;
  font-variant-numeric: tabular-nums;
}
.dot {
  flex: 0 0 5px;
  width: 5px;
  height: 5px;
  border-radius: 50%;
  background: currentColor;
  align-self: center;
}
.t-neutral {
  --tone: var(--text-2);
  background: color-mix(in srgb, var(--fill-2) 90%, transparent);
  border-color: var(--border);
}
.t-blue { --tone: var(--blue); --badge-fg: color-mix(in srgb, var(--blue) 52%, var(--text)); }
.t-green { --tone: var(--text-green); }
.t-orange { --tone: var(--text-orange); }
.t-red { --tone: var(--text-red); }
.t-purple { --tone: var(--purple); --badge-fg: color-mix(in srgb, var(--purple) 52%, var(--text)); }
.t-teal { --tone: var(--teal); --badge-fg: color-mix(in srgb, var(--teal) 54%, var(--text)); }
.t-yellow { --tone: var(--text-orange); }
.t-pink { --tone: var(--accent); }
:root[data-theme='dark'] .t-blue,
:root[data-theme='dark'] .t-purple,
:root[data-theme='dark'] .t-teal {
  --badge-fg: var(--tone);
}
</style>
