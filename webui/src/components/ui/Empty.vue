<script setup lang="ts">
import { computed } from 'vue'
import { Inbox } from '@lucide/vue'
import napImg from '@/assets/rome/s_clnap.webp'
import { CHARACTER_THEME_ART } from '@/assets/characters'
import { ui } from '@/stores/ui'
import LiquidGlassLayer from '@/liquid-glass/LiquidGlassLayer.vue'

const props = defineProps<{
  title: string
  detail?: string
  actionLabel?: string
  onAction?: () => void
}>()
const emit = defineEmits<{ action: [] }>()

const emptyThumb = computed(() => {
  if (ui.character === 'rome') return napImg
  return CHARACTER_THEME_ART[ui.character]?.thumb ?? null
})

function handleAction() {
  props.onAction?.()
  emit('action')
}
</script>

<template>
  <div class="empty">
    <div class="icon">
      <slot name="icon">
        <div class="nap-wrap" :class="{ 'nap-minimal': !emptyThumb }" aria-hidden="true">
          <img v-if="emptyThumb" :src="emptyThumb" alt="" width="76" height="76" class="nap-img" loading="lazy" decoding="async" />
          <Inbox v-else class="nap-ic" />
        </div>
      </slot>
    </div>
    <p class="title">{{ title }}</p>
    <p v-if="detail" class="detail">{{ detail }}</p>
    <div v-if="$slots.actions || $slots.default || actionLabel" class="actions">
      <slot name="actions"><slot /></slot>
      <button v-if="actionLabel" type="button" class="action-btn" data-glass-host @click="handleAction">
        <LiquidGlassLayer material="tinted" :pull="true" />
        <span>{{ actionLabel }}</span>
      </button>
    </div>
  </div>
</template>

<style scoped>
.empty {
  position: relative;
  display: flex;
  flex-direction: column;
  align-items: center;
  justify-content: center;
  gap: 10px;
  min-height: 184px;
  margin: 8px 0;
  padding: clamp(24px, 4.5vw, 36px) 20px;
  border-radius: 14px;
  background: color-mix(in srgb, var(--surface-sunken) 55%, transparent);
  border: 1px dashed var(--border-strong);
  text-align: center;
}
.icon {
  display: grid;
  place-items: center;
  min-height: 72px;
  margin-bottom: 2px;
}
.nap-wrap {
  width: 72px;
  height: 72px;
  border-radius: 50%;
  background: var(--rome-empty);
  border: 1px solid var(--border);
  overflow: hidden;
  display: grid;
  place-items: center;
  margin-bottom: 0;
  position: relative;
}
.icon :deep(svg) {
  width: 26px;
  height: 26px;
}
:root[data-theme='dark'] .empty {
  background: color-mix(in srgb, var(--surface-sunken) 48%, transparent);
  border-color: var(--border);
}
:root[data-theme='dark'] .nap-wrap {
  border-color: var(--border);
}
.nap-img {
  width: 100%;
  height: 100%;
  object-fit: cover;
  object-position: top center;
}
.nap-minimal {
  border: 1px solid var(--border);
  background: var(--surface-solid);
}
.nap-ic {
  color: var(--text-3);
}
.title {
  font-size: 13.5px;
  font-weight: 600;
  color: var(--text);
}
.detail {
  font-size: 12.5px;
  line-height: 1.5;
  color: var(--text-2);
  max-width: 340px;
}
.actions {
  margin-top: 6px;
}
.action-btn {
  position: relative;
  isolation: isolate;
  display: inline-flex;
  align-items: center;
  justify-content: center;
  height: 38px;
  min-height: 38px;
  padding: 0 20px;
  border: 1px solid color-mix(in srgb, var(--rome-primary-solid) 24%, transparent);
  border-radius: 999px;
  background: color-mix(in srgb, var(--rome-primary-solid) 92%, transparent);
  color: var(--rome-primary-contrast);
  backdrop-filter: blur(14px) saturate(165%);
  -webkit-backdrop-filter: blur(14px) saturate(165%);
  box-shadow:
    inset 0 1px 1.5px rgb(255 255 255 / 42%),
    inset 0 -1px 2px rgb(255 255 255 / 16%),
    0 8px 22px -8px color-mix(in srgb, var(--rome-primary-solid) 52%, transparent),
    0 2px 6px -1px rgb(15 23 42 / 10%);
  font: inherit;
  font-size: 13px;
  font-weight: 600;
  cursor: pointer;
  transition: background 0.22s var(--ease-out), box-shadow 0.24s var(--ease-out), transform 0.28s var(--ease-out);
}
.action-btn > :not(.lg-canvas) {
  position: relative;
  z-index: 1;
}
.action-btn::before {
  content: '';
  position: absolute;
  inset: -1px;
  border-radius: inherit;
  padding: 1px;
  background: linear-gradient(
    135deg,
    rgb(255 255 255 / 68%) 0%,
    rgb(255 255 255 / 14%) 35%,
    rgb(255 255 255 / 6%) 58%,
    rgb(255 255 255 / 48%) 100%
  );
  -webkit-mask: linear-gradient(#000 0 0) content-box, linear-gradient(#000 0 0);
  -webkit-mask-composite: xor;
  mask: linear-gradient(#000 0 0) content-box, linear-gradient(#000 0 0);
  mask-composite: exclude;
  pointer-events: none;
}
.action-btn:hover:not([data-glass-ready]) {
  background: color-mix(in srgb, var(--rome-primary-hover) 95%, transparent);
  transform: scale(1.02);
  box-shadow:
    inset 0 1px 2px rgb(255 255 255 / 52%),
    inset 0 -1px 2px rgb(255 255 255 / 20%),
    0 12px 28px -8px color-mix(in srgb, var(--rome-primary-solid) 60%, transparent),
    0 3px 8px -2px rgb(15 23 42 / 12%);
}
.action-btn:active:not([data-glass-ready]) {
  transform: scale(0.965);
}
.action-btn:focus-visible {
  outline: 2px solid var(--focus-ring);
  outline-offset: 2px;
}
@media (max-width: 480px) {
  .empty {
    min-height: 168px;
    padding: 22px 16px;
  }
}
</style>
