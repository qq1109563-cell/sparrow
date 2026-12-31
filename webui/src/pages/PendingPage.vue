<script setup lang="ts">
import { computed } from 'vue'
import { Check } from '@lucide/vue'
import { findNav } from '@/nav'

const props = defineProps<{ navKey: string }>()
const item = computed(() => findNav(props.navKey))
</script>

<template>
  <div v-if="item" class="page">
    <div class="card rome-glass" role="status" aria-live="polite">
      <span class="ic">
        <component :is="item.icon" />
      </span>
      <p class="eyebrow">SPARROW WORKSPACE</p>
      <h2>{{ item.label }}</h2>
      <p class="summary">{{ item.summary }}</p>
      <ul v-if="item.features?.length" class="features">
        <li v-for="f in item.features" :key="f"><Check /> {{ f }}</li>
      </ul>
      <p class="status"><span class="status-dot" aria-hidden="true" />功能正在准备中，稍后会开放</p>
      <RouterLink class="back-link" to="/">返回概览</RouterLink>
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
    radial-gradient(circle at 82% 80%, color-mix(in srgb, var(--accent-glow, var(--accent)) 18%, transparent), transparent 34%);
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
  border: 1px solid var(--border);
  background: color-mix(in srgb, var(--glass-bg) 92%, transparent);
  box-shadow: var(--glass-specular), 0 26px 68px -28px var(--accent-shadow, var(--accent));
  backdrop-filter: blur(30px) saturate(170%);
  -webkit-backdrop-filter: blur(30px) saturate(170%);
  animation: fade-up 0.5s var(--ease-out) both;
}
.card::before {
  position: absolute;
  inset: 0 0 auto;
  height: 1px;
  content: '';
  background: color-mix(in srgb, var(--accent) 22%, transparent);
  pointer-events: none;
}
.ic {
  width: 64px;
  height: 64px;
  margin-bottom: 6px;
  border-radius: 21px;
  display: grid;
  place-items: center;
  color: var(--accent);
  background: var(--accent-soft);
  box-shadow: var(--glass-specular), 0 14px 22px -18px var(--accent-shadow, var(--accent));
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
  border: 1px solid color-mix(in srgb, var(--border) 92%, var(--accent));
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
.back-link {
  display: inline-flex;
  align-items: center;
  min-height: 38px;
  margin-top: 5px;
  padding: 0 16px;
  border: 1px solid color-mix(in srgb, var(--accent) 38%, var(--border));
  border-radius: 999px;
  color: var(--accent);
  background: color-mix(in srgb, var(--accent-soft) 76%, transparent);
  font-size: 12.5px;
  font-weight: 650;
  text-decoration: none;
  transition: transform 0.2s var(--ease-spring), background 0.2s ease, border-color 0.2s ease;
}
.back-link:hover {
  transform: translateY(-1px);
  border-color: var(--accent);
  background: var(--accent-soft);
}
.back-link:focus-visible {
  outline: 2px solid var(--accent);
  outline-offset: 3px;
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
