<script setup lang="ts">
withDefaults(
  defineProps<{
    tone?: 'green' | 'orange' | 'red' | 'blue' | 'gray'
    pulse?: boolean
    size?: number
  }>(),
  { tone: 'green', size: 7 },
)
</script>

<template>
  <span class="sd" :class="[`t-${tone}`, { pulse }]" :style="{ width: `${size}px`, height: `${size}px` }" />
</template>

<style scoped>
.sd {
  position: relative;
  display: inline-block;
  flex-shrink: 0;
  border-radius: 50%;
  background: var(--tone);
  box-shadow: 0 0 0 2px color-mix(in srgb, var(--tone) 18%, transparent), 0 0 7px color-mix(in srgb, var(--tone) 38%, transparent);
}
.pulse::after {
  content: '';
  position: absolute;
  inset: -2px;
  border-radius: 50%;
  border: 1px solid color-mix(in srgb, var(--tone) 72%, transparent);
  animation: status-dot-pulse 1.8s var(--ease-out) infinite;
  pointer-events: none;
}
@keyframes status-dot-pulse {
  0% {
    transform: scale(0.8);
    opacity: 0.72;
  }
  70%,
  100% {
    transform: scale(1.9);
    opacity: 0;
  }
}
.t-green { --tone: #147766; }
.t-orange { --tone: #a86612; }
.t-red { --tone: #b9334e; }
.t-blue { --tone: #3278ad; }
.t-gray { --tone: var(--text-3); }
:root[data-theme='dark'] .t-green { --tone: #7be0c9; }
:root[data-theme='dark'] .t-orange { --tone: #ffd17e; }
:root[data-theme='dark'] .t-red { --tone: #ffabb4; }
:root[data-theme='dark'] .t-blue { --tone: #9cd2f2; }
</style>
