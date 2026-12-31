<script setup lang="ts">
import { computed } from 'vue'
import { Check } from '@lucide/vue'
import { findNav } from '@/nav'

const props = defineProps<{ navKey: string }>()
const item = computed(() => findNav(props.navKey))
</script>

<template>
  <div v-if="item" class="page">
    <div class="card rome-glass">
      <span class="ic" :style="{ color: item.tint, background: `color-mix(in srgb, ${item.tint} 14%, transparent)` }">
        <component :is="item.icon" />
      </span>
      <p class="eyebrow">SPARROW WORKSPACE</p>
      <h2>{{ item.label }}</h2>
      <p class="summary">{{ item.summary }}</p>
      <ul v-if="item.features?.length" class="features">
        <li v-for="f in item.features" :key="f"><Check /> {{ f }}</li>
      </ul>
      <p class="status"><span class="status-dot" />正在准备中</p>
    </div>
  </div>
</template>

<style scoped>
.page {
  min-height: 100%;
  display: flex;
  align-items: center;
  justify-content: center;
  padding: 42px 16px;
  background:
    radial-gradient(circle at 18% 18%, color-mix(in srgb, var(--accent) 12%, transparent), transparent 36%),
    radial-gradient(circle at 82% 80%, color-mix(in srgb, var(--purple) 11%, transparent), transparent 34%);
}
.card {
  position: relative;
  overflow: hidden;
  width: min(540px, 100%);
  display: flex;
  flex-direction: column;
  align-items: center;
  text-align: center;
  gap: 11px;
  padding: 48px 38px 38px;
  border-radius: 28px;
  border: 1px solid var(--rome-glass-border);
  background: color-mix(in srgb, var(--rome-glass) 92%, transparent);
  box-shadow: inset 0 1px 0 var(--rome-glass-highlight), 0 26px 68px -28px rgb(74 60 110 / 46%);
  backdrop-filter: blur(30px) saturate(170%);
  -webkit-backdrop-filter: blur(30px) saturate(170%);
  animation: fade-up 0.5s var(--ease-out) both;
}
.card::before {
  position: absolute;
  inset: 0 0 auto;
  height: 1px;
  content: '';
  background: var(--rome-glass-highlight);
  pointer-events: none;
}
.ic {
  width: 64px;
  height: 64px;
  margin-bottom: 6px;
  border-radius: 21px;
  display: grid;
  place-items: center;
  box-shadow: inset 0 1px 0 rgba(255, 255, 255, 0.7), 0 14px 22px -18px currentColor;
}
.ic svg {
  width: 30px;
  height: 30px;
}
.eyebrow {
  color: var(--accent);
  font-size: 10px;
  font-weight: 700;
  letter-spacing: 0.16em;
}
h2 {
  margin-top: 1px;
  font-family: var(--font-display);
  font-size: 26px;
  font-weight: 750;
  letter-spacing: -0.03em;
  color: var(--text);
}
.summary {
  color: var(--text-2);
  line-height: 1.7;
}
.features {
  list-style: none;
  margin: 10px 0 0;
  padding: 0;
  display: flex;
  flex-direction: column;
  gap: 8px;
  text-align: left;
  width: 100%;
  margin-top: 14px;
  padding: 16px 18px;
  border: 1px solid color-mix(in srgb, var(--rome-glass-border) 92%, var(--accent));
  border-radius: 17px;
  background: color-mix(in srgb, var(--surface-sunken) 78%, transparent);
}
.features li {
  display: flex;
  align-items: flex-start;
  gap: 8px;
  font-size: 13px;
}
.features svg {
  width: 15px;
  height: 15px;
  margin-top: 2px;
  color: var(--green);
  flex-shrink: 0;
}
.status {
  display: inline-flex;
  align-items: center;
  gap: 7px;
  margin-top: 10px;
  color: var(--text-2);
  font-size: 12px;
}
.status-dot {
  width: 7px;
  height: 7px;
  border-radius: 50%;
  background: var(--accent);
  box-shadow: 0 0 0 4px var(--accent-soft);
}
:root[data-theme='dark'] .page {
  background:
    radial-gradient(circle at 18% 18%, color-mix(in srgb, var(--accent) 18%, transparent), transparent 38%),
    radial-gradient(circle at 82% 80%, color-mix(in srgb, var(--purple) 18%, transparent), transparent 36%);
}
:root[data-theme='dark'] .card {
  border-color: color-mix(in srgb, var(--rome-glass-border) 88%, var(--accent));
  background: color-mix(in srgb, #24172f 88%, var(--rome-glass));
  box-shadow: inset 0 1px 0 rgb(255 255 255 / 14%), 0 26px 68px -28px rgb(0 0 0 / 68%);
}
:root[data-theme='dark'] .summary,
:root[data-theme='dark'] .status {
  color: color-mix(in srgb, var(--text-2) 88%, white);
}
:root[data-theme='dark'] .features {
  border-color: color-mix(in srgb, var(--rome-glass-border) 82%, var(--accent));
  background: color-mix(in srgb, #160f22 72%, transparent);
}
@media (prefers-reduced-motion: reduce) {
  .card {
    animation: none;
  }
}
@media (max-width: 520px) {
  .card {
    padding: 38px 22px 30px;
  }
}
</style>
