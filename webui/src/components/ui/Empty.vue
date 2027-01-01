<script setup lang="ts">
import { computed } from 'vue'
import { Inbox } from '@lucide/vue'
import napImg from '@/assets/rome/s_clnap.webp'
import { CHARACTER_THEME_ART } from '@/assets/characters'
import { ui } from '@/stores/ui'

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
      <button v-if="actionLabel" type="button" class="action-btn" @click="handleAction">{{ actionLabel }}</button>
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
  min-height: 192px;
  margin: 8px 0;
  padding: clamp(28px, 5vw, 40px) 20px;
  border-radius: 20px;
  background: var(--rome-glass);
  border: 1px solid color-mix(in srgb, var(--rome-glass-border) 72%, transparent);
  box-shadow: inset 0 1px 0 var(--rome-glass-highlight);
  text-align: center;
}
.icon {
  display: grid;
  place-items: center;
  min-height: 76px;
  margin-bottom: 2px;
}
.nap-wrap {
  width: 76px;
  height: 76px;
  border-radius: 50%;
  background: var(--rome-empty);
  overflow: hidden;
  display: grid;
  place-items: center;
  margin-bottom: 0;
  box-shadow: inset 0 1px 0 var(--rome-glass-highlight), 0 10px 26px color-mix(in srgb, var(--accent) 15%, transparent);
  position: relative;
}
.nap-wrap::after {
  position: absolute;
  inset: -8px;
  content: '';
  border-radius: inherit;
  background: color-mix(in srgb, var(--accent) 10%, transparent);
  filter: blur(12px);
  z-index: -1;
}
.icon :deep(svg) {
  width: 28px;
  height: 28px;
}
:root[data-theme='dark'] .empty {
  border-color: var(--rome-glass-border);
  box-shadow: inset 0 1px 0 var(--rome-glass-highlight), 0 0 26px color-mix(in srgb, var(--accent) 14%, transparent);
}
:root[data-theme='dark'] .nap-wrap {
  border: 1px solid var(--rome-glass-border);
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
  box-shadow: var(--shadow-sm);
}
.nap-minimal::after {
  display: none;
}
.nap-ic {
  color: var(--text-3);
}
.title {
  font-size: 13.5px;
  font-weight: 650;
  color: var(--text);
}
.detail {
  font-size: 12.5px;
  color: var(--text-2);
  max-width: 340px;
}
.actions {
  margin-top: 8px;
}
.action-btn {
  height: 34px;
  min-height: 34px;
  padding: 0 14px;
  border: 1px solid color-mix(in srgb, var(--accent) 48%, var(--rome-glass-border));
  border-radius: var(--radius-md, 12px);
  background: var(--accent);
  color: var(--rome-primary-contrast);
  font: inherit;
  font-size: 12px;
  font-weight: 650;
  cursor: pointer;
  transition: filter 0.2s ease, transform 0.2s var(--ease-out);
}
.action-btn:hover {
  filter: brightness(1.06);
}
.action-btn:active {
  transform: translateY(1px);
}
.action-btn:focus-visible {
  outline: 2px solid var(--focus-ring);
  outline-offset: 2px;
}
@media (max-width: 480px) {
  .empty {
    min-height: 176px;
    padding: 24px 16px;
  }
}
</style>
