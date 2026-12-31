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
  box-shadow: 0 0 0 2px color-mix(in srgb, var(--tone) 20%, transparent), 0 0 8px color-mix(in srgb, var(--tone) 42%, transparent);
}
.pulse::after {
  content: '';
  position: absolute;
  inset: -3px;
  border-radius: 50%;
  border: 1px solid color-mix(in srgb, var(--tone) 76%, transparent);
  box-shadow: 0 0 6px color-mix(in srgb, var(--tone) 30%, transparent);
  animation: status-dot-pulse 1.9s var(--ease-out) infinite;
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
.t-green { --tone: #096451; }
.t-orange { --tone: #874600; }
.t-red { --tone: #a51f3c; }
.t-blue { --tone: #1d5f91; }
.t-gray { --tone: var(--text-3); }
:root[data-theme='dark'] .t-green { --tone: #7be0c9; }
:root[data-theme='dark'] .t-orange { --tone: #ffd17e; }
:root[data-theme='dark'] .t-red { --tone: #ffabb4; }
:root[data-theme='dark'] .t-blue { --tone: #9cd2f2; }
@media (prefers-reduced-motion: reduce) {
  .pulse::after {
    animation: none;
    opacity: 0.55;
    transform: none;
  }
}
</style>
