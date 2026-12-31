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
  color: var(--tone);
  background: color-mix(in srgb, var(--tone) 14%, transparent);
  border: 0.5px solid color-mix(in srgb, var(--tone) 28%, transparent);
  box-shadow: inset 0 1px 0 rgba(255, 255, 255, 0.22);
  -webkit-backdrop-filter: blur(14px) saturate(150%);
  backdrop-filter: blur(14px) saturate(150%);
}
.mono {
  font-family: var(--font-mono);
  font-size: 10.5px;
  font-variant-numeric: tabular-nums;
}
.dot {
  width: 5px;
  height: 5px;
  border-radius: 50%;
  background: currentColor;
}
.t-neutral {
  --tone: var(--text-2);
  background: color-mix(in srgb, var(--fill-2) 90%, transparent);
  border-color: var(--border);
}
.t-blue { --tone: #3278ad; }
.t-green { --tone: #147766; }
.t-orange { --tone: #a86612; }
.t-red { --tone: #b9334e; }
.t-purple { --tone: #7056a8; }
.t-teal { --tone: #167e78; }
.t-yellow { --tone: #866300; }
.t-pink { --tone: #bb3c6a; }
:root[data-theme='dark'] .t-blue { --tone: #9cd2f2; }
:root[data-theme='dark'] .t-green { --tone: #7be0c9; }
:root[data-theme='dark'] .t-orange { --tone: #ffd17e; }
:root[data-theme='dark'] .t-red { --tone: #ffabb4; }
:root[data-theme='dark'] .t-purple { --tone: #d0bfff; }
:root[data-theme='dark'] .t-teal { --tone: #8be0d3; }
:root[data-theme='dark'] .t-yellow { --tone: #f4d779; }
:root[data-theme='dark'] .t-pink { --tone: #ff9bbd; }
</style>
