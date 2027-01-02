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
    glass?: boolean
    material?: string
    pull?: boolean
  }>(),
  { variant: 'secondary', size: 'md', type: 'button', glass: false, pull: false },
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
  display: inline-flex;
  align-items: center;
  justify-content: center;
  gap: 6px;
  height: 36px;
  padding: 0 15px;
  border-radius: 10px;
  border: 1px solid transparent;
  font-size: 13px;
  font-weight: 560;
  letter-spacing: -0.01em;
  line-height: 1;
  white-space: nowrap;
  user-select: none;
  cursor: pointer;
  transition:
    background-color 0.16s var(--ease-out),
    border-color 0.16s var(--ease-out),
    color 0.16s var(--ease-out),
    box-shadow 0.16s var(--ease-out),
    transform 0.14s var(--ease-out),
    opacity 0.16s var(--ease-out);
  touch-action: manipulation;
  -webkit-tap-highlight-color: transparent;
}
.btn::after {
  content: '';
  position: absolute;
  inset: 50% auto auto 50%;
  width: max(100%, 44px);
  height: max(100%, 44px);
  transform: translate(-50%, -50%);
  pointer-events: none;
}
.btn:active:not(:disabled) {
  transform: scale(0.985);
}
.btn:disabled {
  opacity: 0.5;
  cursor: not-allowed;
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
  padding: 0 11px;
  border-radius: 8px;
  font-size: 12px;
}
.s-lg {
  height: 42px;
  padding: 0 18px;
  border-radius: 11px;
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

/* Primary — crisp Linear / Apple HIG precision solid */
.v-primary {
  background: var(--rome-primary-solid);
  color: var(--rome-primary-contrast);
  border-color: color-mix(in srgb, var(--rome-primary-solid) 84%, rgb(0 0 0 / 22%));
  font-weight: 600;
  box-shadow:
    inset 0 1px 0 rgb(255 255 255 / 18%),
    0 1px 2px rgb(15 23 42 / 14%),
    0 2px 6px -2px color-mix(in srgb, var(--rome-primary-solid) 32%, transparent);
}
.v-primary:hover:not(:disabled) {
  background: var(--rome-primary-hover);
  border-color: color-mix(in srgb, var(--rome-primary-hover) 82%, rgb(0 0 0 / 26%));
  box-shadow:
    inset 0 1px 0 rgb(255 255 255 / 22%),
    0 2px 4px rgb(15 23 42 / 14%),
    0 4px 10px -3px color-mix(in srgb, var(--rome-primary-solid) 36%, transparent);
}
.v-primary:active:not(:disabled) {
  background: color-mix(in srgb, var(--rome-primary-hover) 92%, rgb(0 0 0 / 12%));
  box-shadow: inset 0 1px 2px rgb(0 0 0 / 18%);
}
:root[data-theme='dark'] .v-primary {
  border-color: color-mix(in srgb, var(--rome-primary-solid) 72%, rgb(255 255 255 / 14%));
  box-shadow:
    inset 0 1px 0 rgb(255 255 255 / 20%),
    0 1px 2px rgb(0 0 0 / 36%);
}
:root[data-theme='dark'] .v-primary:hover:not(:disabled) {
  box-shadow:
    inset 0 1px 0 rgb(255 255 255 / 24%),
    0 3px 10px -3px color-mix(in srgb, var(--rome-primary-solid) 42%, transparent);
}

/* Secondary — elevated crisp white / dark surface with hairline border */
.v-secondary {
  background: var(--surface-solid);
  color: var(--text);
  border-color: var(--border-strong);
  font-weight: 540;
  box-shadow:
    0 1px 2px rgb(15 23 42 / 6%),
    inset 0 -1px 0 rgb(15 23 42 / 3%);
}
.v-secondary:hover:not(:disabled) {
  background: color-mix(in srgb, var(--surface-solid) 92%, var(--fill-2));
  border-color: color-mix(in srgb, var(--text) 22%, transparent);
  box-shadow: 0 2px 5px rgb(15 23 42 / 8%);
}
.v-secondary:active:not(:disabled) {
  background: var(--fill);
  box-shadow: none;
}
:root[data-theme='dark'] .v-secondary {
  background: var(--surface-raised);
  border-color: rgb(255 255 255 / 14%);
  box-shadow:
    inset 0 1px 0 rgb(255 255 255 / 6%),
    0 1px 2px rgb(0 0 0 / 32%);
}
:root[data-theme='dark'] .v-secondary:hover:not(:disabled) {
  background: color-mix(in srgb, var(--surface-raised) 88%, rgb(255 255 255 / 12%));
  border-color: rgb(255 255 255 / 22%);
  box-shadow:
    inset 0 1px 0 rgb(255 255 255 / 9%),
    0 2px 6px rgb(0 0 0 / 38%);
}
:root[data-theme='dark'] .v-secondary:active:not(:disabled) {
  background: color-mix(in srgb, var(--surface-raised) 94%, rgb(0 0 0 / 12%));
  box-shadow: none;
}

/* Ghost — clean quiet action */
.v-ghost {
  color: var(--text-2);
  background: transparent;
  border-color: transparent;
  font-weight: 520;
  box-shadow: none;
}
.v-ghost:hover:not(:disabled) {
  background: var(--fill);
  color: var(--text);
}
.v-ghost:active:not(:disabled) {
  background: var(--fill-2);
}

/* Danger — crisp red tint with hairline */
.v-danger {
  background: color-mix(in srgb, var(--red) 9%, var(--surface-solid));
  color: var(--text-red, var(--red));
  border-color: color-mix(in srgb, var(--red) 28%, transparent);
  font-weight: 560;
  box-shadow: 0 1px 2px rgb(15 23 42 / 5%);
}
.v-danger:hover:not(:disabled) {
  background: color-mix(in srgb, var(--red) 15%, var(--surface-solid));
  border-color: color-mix(in srgb, var(--red) 42%, transparent);
}
.v-danger:active:not(:disabled) {
  background: color-mix(in srgb, var(--red) 20%, var(--surface-solid));
  box-shadow: none;
}
:root[data-theme='dark'] .v-danger {
  background: color-mix(in srgb, var(--red) 14%, var(--surface-raised));
  border-color: color-mix(in srgb, var(--red) 34%, transparent);
  box-shadow: 0 1px 2px rgb(0 0 0 / 28%);
}
:root[data-theme='dark'] .v-danger:hover:not(:disabled) {
  background: color-mix(in srgb, var(--red) 22%, var(--surface-raised));
  border-color: color-mix(in srgb, var(--red) 48%, transparent);
}

:root[data-theme='light'][data-palette='snow'] .v-secondary {
  border-color: #cbd5e1;
  color: var(--text);
}
:root[data-theme='light'][data-palette='snow'] .v-primary {
  color: var(--rome-primary-contrast);
}
:root[data-theme='light'][data-palette='snow'] .btn:focus-visible {
  outline-color: var(--rome-primary-solid);
  box-shadow: 0 0 0 3px color-mix(in srgb, var(--rome-primary-solid) 22%, transparent);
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
  .btn:active:not(:disabled) {
    transform: none;
  }
  .spinner {
    animation-duration: 1.2s;
  }
}
</style>
