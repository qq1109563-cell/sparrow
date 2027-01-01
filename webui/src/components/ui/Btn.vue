<script setup lang="ts">
withDefaults(
  defineProps<{
    variant?: 'primary' | 'secondary' | 'ghost' | 'danger'
    size?: 'sm' | 'md' | 'lg'
    loading?: boolean
    disabled?: boolean
    block?: boolean
    icon?: boolean
    type?: 'button' | 'submit'
  }>(),
  { variant: 'secondary', size: 'md', type: 'button' },
)
</script>

<template>
  <button
    :type="type"
    class="btn"
    :class="[`v-${variant}`, `s-${size}`, { block, icon, loading }]"
    :disabled="disabled || loading"
    :aria-busy="loading ? 'true' : undefined"
  >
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
  height: 34px;
  padding: 0 11px;
  border-radius: 12px;
  font-size: 12.5px;
  font-weight: 500;
  white-space: nowrap;
  user-select: none;
  -webkit-backdrop-filter: blur(18px) saturate(170%);
  backdrop-filter: blur(18px) saturate(170%);
  transition: background 0.2s var(--ease-out), color 0.2s var(--ease-out), box-shadow 0.2s var(--ease-out), transform 0.2s var(--ease-spring), opacity 0.2s var(--ease-out);
  will-change: transform;
  touch-action: manipulation;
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
.btn > * {
  position: relative;
  z-index: 1;
}
.btn:active:not(:disabled) {
  transform: scale(0.965);
}
.btn:disabled {
  opacity: 0.58;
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
  height: 28px;
  padding: 0 8px;
  font-size: 12px;
  border-radius: 12px;
}
.s-lg {
  height: 42px;
  padding: 0 18px;
  font-size: 14px;
  border-radius: 12px;
}
.s-lg :deep(svg) {
  width: 17px;
  height: 17px;
}
.icon {
  width: 34px;
  padding: 0;
}
.icon.s-sm {
  width: 28px;
}
.block {
  display: flex;
  width: 100%;
}
.v-primary {
  background: var(--rome-primary-solid);
  color: var(--rome-primary-contrast);
  font-weight: 650;
  box-shadow: var(--glass-specular), 0 4px 12px -4px color-mix(in srgb, var(--accent) 38%, transparent);
}
.v-primary:hover:not(:disabled) {
  background: var(--rome-primary-hover);
  box-shadow: var(--glass-specular), 0 6px 16px -4px color-mix(in srgb, var(--accent) 48%, transparent);
}
.v-secondary {
  background: color-mix(in srgb, var(--fill-2) 88%, transparent);
  color: var(--text);
  border: 0.5px solid color-mix(in srgb, var(--rome-primary-solid) 22%, var(--border));
  box-shadow: var(--glass-specular), var(--shadow-sm);
}
.v-secondary:hover:not(:disabled) {
  background: color-mix(in srgb, var(--rome-primary-solid) 18%, var(--fill-2));
  border-color: color-mix(in srgb, var(--rome-primary-solid) 42%, var(--border-strong));
  box-shadow: var(--glass-specular), 0 4px 10px -5px color-mix(in srgb, var(--accent) 32%, transparent);
}
.v-ghost {
  color: var(--text-2);
  background: color-mix(in srgb, var(--rome-primary-solid) 7%, transparent);
  border: 0.5px solid color-mix(in srgb, var(--rome-primary-solid) 24%, var(--border));
  box-shadow: var(--glass-specular);
}
.v-ghost:hover:not(:disabled) {
  background: color-mix(in srgb, var(--rome-primary-solid) 16%, var(--fill-2));
  color: var(--text);
  border-color: color-mix(in srgb, var(--rome-primary-solid) 40%, var(--border-strong));
}
.v-danger {
  background: linear-gradient(180deg, color-mix(in srgb, var(--red) 12%, transparent), color-mix(in srgb, var(--red) 18%, transparent));
  color: color-mix(in srgb, var(--text-red, var(--red)) 76%, var(--text));
  border: 0.5px solid color-mix(in srgb, var(--red) 38%, var(--border));
  box-shadow: var(--glass-specular);
}
.v-danger:hover:not(:disabled) {
  background: color-mix(in srgb, var(--red) 24%, transparent);
  color: color-mix(in srgb, var(--text-red, var(--red)) 76%, var(--text));
  border-color: color-mix(in srgb, var(--red) 58%, var(--border-strong));
  box-shadow: var(--glass-specular), 0 4px 10px -5px color-mix(in srgb, var(--red) 32%, transparent);
}
:root[data-theme='light'][data-palette='snow'] .v-secondary {
  border: 1px solid var(--border);
  color: var(--text);
}
:root[data-theme='light'][data-palette='snow'] .v-primary {
  color: var(--rome-primary-contrast);
}
:root[data-theme='light'][data-palette='snow'] .btn:focus-visible {
  outline-color: var(--rome-primary-solid);
  box-shadow: 0 0 0 3px color-mix(in srgb, var(--rome-primary-solid) 28%, transparent);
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
@media (prefers-reduced-motion: reduce) {
  .btn {
    transition-duration: 0.01ms;
  }
  .spinner {
    animation-duration: 1.2s;
  }
}
</style>
