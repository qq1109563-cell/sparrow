<script setup lang="ts">
import { computed } from 'vue'
import LiquidGlassLayer from '@/liquid-glass/LiquidGlassLayer.vue'
import type { GlassMaterial } from '@/liquid-glass/surface'

const props = withDefaults(
  defineProps<{
    variant?: 'primary' | 'secondary' | 'ghost' | 'danger'
    size?: 'sm' | 'md' | 'lg'
    loading?: boolean
    disabled?: boolean
    block?: boolean
    icon?: boolean
    type?: 'button' | 'submit'
    glass?: boolean
    material?: GlassMaterial
    pull?: boolean
  }>(),
  { variant: 'secondary', size: 'md', type: 'button', glass: true, pull: true },
)

const useGlass = computed(() => props.glass && props.variant !== 'ghost' && !props.disabled && !props.loading)
const glassMaterial = computed<GlassMaterial>(() => props.material ?? (props.variant === 'secondary' ? 'clear' : 'tinted'))
const glassSurface = computed(() => (glassMaterial.value === 'clear' ? 'hybrid' : 'liquid'))
</script>

<template>
  <button
    :type="type"
    class="btn"
    :class="[`v-${variant}`, `s-${size}`, { block, icon, loading }]"
    :data-glass-host="useGlass ? '' : undefined"
    :disabled="disabled || loading"
    :aria-busy="loading ? 'true' : undefined"
  >
    <LiquidGlassLayer
      v-if="useGlass"
      :material="glassMaterial"
      :surface="glassSurface"
      :pull="pull"
      :disabled="disabled || loading"
    />
    <span v-if="loading" class="spinner" aria-hidden="true" />
    <slot />
  </button>
</template>

<style scoped>
.btn {
  position: relative;
  isolation: isolate;
  display: inline-flex;
  align-items: center;
  justify-content: center;
  gap: 6px;
  height: 36px;
  padding: 0 16px;
  border-radius: 999px;
  border: 1px solid transparent;
  font-size: 13px;
  font-weight: 600;
  letter-spacing: -0.008em;
  white-space: nowrap;
  user-select: none;
  transition:
    background 0.22s var(--ease-out),
    border-color 0.22s var(--ease-out),
    color 0.22s var(--ease-out),
    box-shadow 0.24s var(--ease-out),
    transform 0.28s var(--ease-out),
    opacity 0.2s var(--ease-out);
  will-change: transform;
  touch-action: manipulation;
}
/* Liquid Glass diagonal specular rim (pure CSS, zero dark outline) */
.btn::before {
  content: '';
  position: absolute;
  inset: -1px;
  z-index: 2;
  border-radius: inherit;
  padding: 1px;
  background: linear-gradient(
    135deg,
    rgb(255 255 255 / 88%) 0%,
    rgb(255 255 255 / 18%) 34%,
    rgb(255 255 255 / 4%) 56%,
    rgb(255 255 255 / 62%) 100%
  );
  -webkit-mask: linear-gradient(#000 0 0) content-box, linear-gradient(#000 0 0);
  -webkit-mask-composite: xor;
  mask: linear-gradient(#000 0 0) content-box, linear-gradient(#000 0 0);
  mask-composite: exclude;
  pointer-events: none;
  opacity: 0;
  transition: opacity 0.22s var(--ease-out);
}
.btn::after {
  content: '';
  position: absolute;
  z-index: 0;
  inset: 50% auto auto 50%;
  width: max(100%, 44px);
  height: max(100%, 44px);
  transform: translate(-50%, -50%);
  pointer-events: none;
}
.btn > :not(.lg-canvas) {
  position: relative;
  z-index: 1;
}
.btn:hover:not(:disabled):not([data-glass-ready]) {
  transform: scale(1.02);
}
.btn:active:not(:disabled):not([data-glass-ready]) {
  transform: scale(0.965);
}
.btn:disabled {
  opacity: 0.54;
}
.btn:focus-visible {
  outline: 2px solid var(--accent);
  outline-offset: 2px;
}
.btn :deep(svg) {
  width: 14px;
  height: 14px;
  flex-shrink: 0;
}
.s-sm {
  height: 30px;
  padding: 0 12px;
  font-size: 12px;
}
.s-lg {
  height: 42px;
  padding: 0 20px;
  font-size: 14px;
}
.s-lg :deep(svg) {
  width: 16px;
  height: 16px;
}
.icon {
  width: 36px;
  padding: 0;
}
.icon.s-sm {
  width: 30px;
}
.icon.s-lg {
  width: 42px;
}
.block {
  display: flex;
  width: 100%;
}
/* Tinted Liquid Glass (Primary) */
.v-primary {
  background: color-mix(in srgb, var(--rome-primary-solid) 92%, transparent);
  color: var(--rome-primary-contrast);
  border-color: color-mix(in srgb, var(--rome-primary-solid) 24%, transparent);
  backdrop-filter: blur(14px) saturate(165%);
  -webkit-backdrop-filter: blur(14px) saturate(165%);
  box-shadow:
    inset 0 1px 1.5px rgb(255 255 255 / 42%),
    inset 0 -1px 2px rgb(255 255 255 / 16%),
    0 8px 22px -8px color-mix(in srgb, var(--rome-primary-solid) 52%, transparent),
    0 2px 6px -1px rgb(15 23 42 / 10%);
}
.v-primary::before {
  opacity: 0.92;
  background: linear-gradient(
    135deg,
    rgb(255 255 255 / 68%) 0%,
    rgb(255 255 255 / 14%) 35%,
    rgb(255 255 255 / 6%) 58%,
    rgb(255 255 255 / 48%) 100%
  );
}
.v-primary:hover:not(:disabled) {
  background: color-mix(in srgb, var(--rome-primary-hover) 95%, transparent);
  box-shadow:
    inset 0 1px 2px rgb(255 255 255 / 52%),
    inset 0 -1px 2px rgb(255 255 255 / 20%),
    0 12px 28px -8px color-mix(in srgb, var(--rome-primary-solid) 60%, transparent),
    0 3px 8px -2px rgb(15 23 42 / 12%);
}
.v-primary:hover:not(:disabled)::before {
  opacity: 1;
}
.v-primary:active:not(:disabled) {
  box-shadow:
    inset 0 1px 2px rgb(255 255 255 / 32%),
    0 4px 12px -6px color-mix(in srgb, var(--rome-primary-solid) 44%, transparent);
}
:root[data-theme='dark'] .v-primary {
  box-shadow:
    inset 0 1px 1.5px rgb(255 255 255 / 54%),
    inset 0 -1px 2px rgb(255 255 255 / 18%),
    0 10px 26px -8px color-mix(in srgb, var(--rome-primary-solid) 45%, transparent),
    0 2px 8px rgb(0 0 0 / 35%);
}
/* Clear Liquid Glass (Secondary) */
.v-secondary {
  background: color-mix(in srgb, var(--surface-solid) 68%, transparent);
  color: var(--text);
  border-color: rgb(15 23 42 / 9%);
  font-weight: 500;
  backdrop-filter: blur(16px) saturate(180%);
  -webkit-backdrop-filter: blur(16px) saturate(180%);
  box-shadow:
    inset 0 1px 1.5px rgb(255 255 255 / 92%),
    inset 0 -1px 2px rgb(255 255 255 / 45%),
    0 6px 20px -6px rgb(15 23 42 / 13%),
    0 1px 3px rgb(15 23 42 / 6%);
}
.v-secondary::before {
  opacity: 1;
}
.v-secondary:hover:not(:disabled) {
  background: color-mix(in srgb, var(--surface-solid) 82%, transparent);
  border-color: rgb(15 23 42 / 12%);
  box-shadow:
    inset 0 1px 2px rgb(255 255 255 / 98%),
    inset 0 -1px 2px rgb(255 255 255 / 55%),
    0 10px 26px -6px rgb(15 23 42 / 17%),
    0 2px 6px rgb(15 23 42 / 8%);
}
.v-secondary:active:not(:disabled) {
  background: color-mix(in srgb, var(--surface-solid) 76%, transparent);
  box-shadow:
    inset 0 1px 1.5px rgb(255 255 255 / 80%),
    0 2px 8px -3px rgb(15 23 42 / 12%);
}
:root[data-theme='dark'] .v-secondary {
  background: color-mix(in srgb, var(--surface-raised) 64%, transparent);
  border-color: rgb(255 255 255 / 12%);
  box-shadow:
    inset 0 1px 1px rgb(255 255 255 / 24%),
    inset 0 -1px 2px rgb(255 255 255 / 6%),
    0 8px 24px -6px rgb(0 0 0 / 48%),
    0 1px 3px rgb(0 0 0 / 28%);
}
:root[data-theme='dark'] .v-secondary::before {
  background: linear-gradient(
    135deg,
    rgb(255 255 255 / 38%) 0%,
    rgb(255 255 255 / 8%) 36%,
    rgb(255 255 255 / 2%) 60%,
    rgb(255 255 255 / 24%) 100%
  );
}
:root[data-theme='dark'] .v-secondary:hover:not(:disabled) {
  background: color-mix(in srgb, var(--surface-raised) 78%, transparent);
  border-color: rgb(255 255 255 / 18%);
  box-shadow:
    inset 0 1px 1.5px rgb(255 255 255 / 30%),
    inset 0 -1px 2px rgb(255 255 255 / 8%),
    0 12px 28px -6px rgb(0 0 0 / 56%),
    0 2px 6px rgb(0 0 0 / 34%);
}
/* Ghost */
.v-ghost {
  color: var(--text-2);
  background: transparent;
  border-color: transparent;
  font-weight: 500;
  box-shadow: none;
}
.v-ghost:hover:not(:disabled) {
  background: color-mix(in srgb, var(--surface-solid) 62%, transparent);
  border-color: rgb(15 23 42 / 7%);
  color: var(--text);
  backdrop-filter: blur(12px) saturate(150%);
  -webkit-backdrop-filter: blur(12px) saturate(150%);
  box-shadow:
    inset 0 1px 1px rgb(255 255 255 / 72%),
    0 4px 12px -4px rgb(15 23 42 / 10%);
}
.v-ghost:hover:not(:disabled)::before {
  opacity: 0.72;
}
:root[data-theme='dark'] .v-ghost:hover:not(:disabled) {
  background: color-mix(in srgb, var(--surface-raised) 56%, transparent);
  border-color: rgb(255 255 255 / 10%);
  box-shadow:
    inset 0 1px 1px rgb(255 255 255 / 16%),
    0 4px 14px -4px rgb(0 0 0 / 40%);
}
:root[data-theme='dark'] .v-ghost:hover:not(:disabled)::before {
  opacity: 0.45;
}
/* Tinted Danger Liquid Glass */
.v-danger {
  background: color-mix(in srgb, var(--red) 14%, color-mix(in srgb, var(--surface-solid) 72%, transparent));
  color: color-mix(in srgb, var(--text-red, var(--red)) 76%, var(--text));
  border-color: color-mix(in srgb, var(--red) 28%, transparent);
  backdrop-filter: blur(14px) saturate(160%);
  -webkit-backdrop-filter: blur(14px) saturate(160%);
  box-shadow:
    inset 0 1px 1px rgb(255 255 255 / 70%),
    inset 0 -1px 2px rgb(255 255 255 / 24%),
    0 6px 18px -6px color-mix(in srgb, var(--red) 26%, transparent),
    0 1px 3px rgb(15 23 42 / 6%);
}
.v-danger::before {
  opacity: 0.85;
}
.v-danger:hover:not(:disabled) {
  background: color-mix(in srgb, var(--red) 22%, color-mix(in srgb, var(--surface-solid) 76%, transparent));
  color: color-mix(in srgb, var(--text-red, var(--red)) 76%, var(--text));
  border-color: color-mix(in srgb, var(--red) 44%, transparent);
  box-shadow:
    inset 0 1px 1.5px rgb(255 255 255 / 76%),
    0 10px 24px -6px color-mix(in srgb, var(--red) 34%, transparent);
}
:root[data-theme='dark'] .v-danger {
  background: color-mix(in srgb, var(--red) 18%, color-mix(in srgb, var(--surface-raised) 70%, transparent));
  box-shadow:
    inset 0 1px 1px rgb(255 255 255 / 18%),
    0 8px 20px -6px rgb(0 0 0 / 44%);
}
:root[data-theme='dark'] .v-danger:hover:not(:disabled) {
  background: color-mix(in srgb, var(--red) 25%, color-mix(in srgb, var(--surface-raised) 76%, transparent));
}
:root[data-theme='light'][data-palette='snow'] .v-secondary {
  border-color: rgb(15 23 42 / 12%);
  color: var(--text);
}
:root[data-theme='light'][data-palette='snow'] .v-primary {
  color: var(--rome-primary-contrast);
}
:root[data-theme='light'][data-palette='snow'] .btn:focus-visible {
  outline-color: var(--rome-primary-solid);
  box-shadow: 0 0 0 3px color-mix(in srgb, var(--rome-primary-solid) 24%, transparent);
}
.loading {
  color: transparent !important;
  cursor: wait;
}
.loading :deep(svg) {
  opacity: 0;
}
.spinner {
  position: absolute;
  width: 14px;
  height: 14px;
  border-radius: 50%;
  border: 2px solid var(--text-2);
  border-color: color-mix(in srgb, var(--text-2) 88%, transparent) color-mix(in srgb, var(--text-2) 24%, transparent) color-mix(in srgb, var(--text-2) 24%, transparent);
  animation: spin 0.7s linear infinite;
}
.v-primary .spinner {
  border-color: var(--rome-primary-contrast) color-mix(in srgb, var(--rome-primary-contrast) 24%, transparent) color-mix(in srgb, var(--rome-primary-contrast) 24%, transparent);
}
.v-danger .spinner {
  border-color: var(--text-red, var(--red)) color-mix(in srgb, var(--red) 24%, transparent) color-mix(in srgb, var(--red) 24%, transparent);
}
.v-secondary .spinner,
.v-ghost .spinner {
  border-color: var(--text-2) var(--fill) var(--fill);
}
@media (pointer: coarse) {
  .btn::after {
    pointer-events: auto;
  }
}
@media (prefers-reduced-transparency: reduce) {
  .btn {
    backdrop-filter: none;
    -webkit-backdrop-filter: none;
  }
  .v-primary { background: var(--rome-primary-solid); }
  .v-secondary { background: var(--surface-solid); }
}
@media (prefers-reduced-motion: reduce) {
  .btn,
  .btn::before {
    transition-duration: 0.01ms;
  }
  .btn:hover:not(:disabled),
  .btn:active:not(:disabled) {
    transform: none;
  }
  .spinner {
    animation-duration: 1.2s;
  }
}
</style>
