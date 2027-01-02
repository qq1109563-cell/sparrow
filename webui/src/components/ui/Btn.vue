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
  padding: 0 14px;
  border-radius: 10px;
  font-size: 13px;
  font-weight: 500;
  letter-spacing: -0.006em;
  white-space: nowrap;
  user-select: none;
  transition: background 0.16s var(--ease-out), border-color 0.16s var(--ease-out), color 0.16s var(--ease-out), box-shadow 0.16s var(--ease-out), transform 0.14s var(--ease-out), opacity 0.16s var(--ease-out);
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
  transform: translateY(0.5px) scale(0.985);
}
.btn:disabled {
  opacity: 0.56;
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
  padding: 0 10px;
  font-size: 12px;
  border-radius: 8px;
}
.s-lg {
  height: 40px;
  padding: 0 16px;
  font-size: 14px;
  border-radius: 12px;
}
.s-lg :deep(svg) {
  width: 16px;
  height: 16px;
}
.icon {
  width: 34px;
  padding: 0;
}
.icon.s-sm {
  width: 28px;
}
.icon.s-lg {
  width: 40px;
}
.block {
  display: flex;
  width: 100%;
}
.v-primary {
  background: linear-gradient(
    180deg,
    color-mix(in srgb, white 13%, var(--rome-primary-solid)) 0%,
    var(--rome-primary-solid) 48%,
    color-mix(in srgb, black 9%, var(--rome-primary-solid)) 100%
  );
  color: var(--rome-primary-contrast);
  border: 1px solid color-mix(in srgb, black 18%, var(--rome-primary-solid));
  font-weight: 600;
  box-shadow:
    inset 0 1px 0.5px rgb(255 255 255 / 32%),
    inset 0 -1px 0.5px rgb(0 0 0 / 18%),
    0 1px 2px rgb(15 23 42 / 14%),
    0 4px 12px -4px color-mix(in srgb, var(--rome-primary-solid) 44%, transparent);
}
.v-primary:hover:not(:disabled) {
  background: linear-gradient(
    180deg,
    color-mix(in srgb, white 18%, var(--rome-primary-hover)) 0%,
    var(--rome-primary-hover) 52%,
    color-mix(in srgb, black 6%, var(--rome-primary-hover)) 100%
  );
  border-color: color-mix(in srgb, black 22%, var(--rome-primary-hover));
  transform: translateY(-0.5px);
  box-shadow:
    inset 0 1px 0.5px rgb(255 255 255 / 38%),
    inset 0 -1px 0.5px rgb(0 0 0 / 18%),
    0 2px 5px rgb(15 23 42 / 16%),
    0 8px 18px -6px color-mix(in srgb, var(--rome-primary-solid) 52%, transparent);
}
.v-primary:active:not(:disabled) {
  background: linear-gradient(
    180deg,
    color-mix(in srgb, black 6%, var(--rome-primary-solid)) 0%,
    var(--rome-primary-solid) 100%
  );
  box-shadow:
    inset 0 1.5px 3px rgb(0 0 0 / 24%),
    0 1px 1px rgb(15 23 42 / 10%);
}
:root[data-theme='dark'] .v-primary {
  background: linear-gradient(
    180deg,
    color-mix(in srgb, white 16%, var(--rome-primary-solid)) 0%,
    var(--rome-primary-solid) 100%
  );
  border-color: color-mix(in srgb, white 28%, var(--rome-primary-solid));
  box-shadow:
    inset 0 1px 0 rgb(255 255 255 / 42%),
    inset 0 -1px 0 rgb(0 0 0 / 22%),
    0 1px 2px rgb(0 0 0 / 45%),
    0 6px 16px -6px color-mix(in srgb, var(--rome-primary-solid) 42%, transparent);
}
:root[data-theme='dark'] .v-primary:hover:not(:disabled) {
  background: linear-gradient(
    180deg,
    color-mix(in srgb, white 22%, var(--rome-primary-hover)) 0%,
    var(--rome-primary-hover) 100%
  );
  box-shadow:
    inset 0 1px 0 rgb(255 255 255 / 48%),
    inset 0 -1px 0 rgb(0 0 0 / 20%),
    0 2px 6px rgb(0 0 0 / 50%),
    0 8px 20px -6px color-mix(in srgb, var(--rome-primary-solid) 52%, transparent);
}
.v-secondary {
  background: linear-gradient(
    180deg,
    var(--surface-solid) 0%,
    color-mix(in srgb, var(--fill-3) 72%, var(--surface-solid)) 100%
  );
  color: var(--text);
  border: 1px solid color-mix(in srgb, var(--border-strong) 78%, var(--border));
  box-shadow:
    inset 0 1px 0 rgb(255 255 255 / 95%),
    inset 0 -1px 0 rgb(15 23 42 / 5%),
    0 1px 2px rgb(15 23 42 / 7%),
    0 1px 1px rgb(15 23 42 / 4%);
}
.v-secondary:hover:not(:disabled) {
  background: linear-gradient(
    180deg,
    var(--surface-solid) 0%,
    color-mix(in srgb, var(--fill-2) 64%, var(--surface-solid)) 100%
  );
  border-color: var(--border-strong);
  transform: translateY(-0.5px);
  box-shadow:
    inset 0 1px 0 rgb(255 255 255 / 98%),
    inset 0 -1px 0 rgb(15 23 42 / 6%),
    0 3px 8px -2px rgb(15 23 42 / 11%),
    0 1px 2px rgb(15 23 42 / 6%);
}
.v-secondary:active:not(:disabled) {
  background: color-mix(in srgb, var(--fill-3) 90%, var(--surface-solid));
  box-shadow:
    inset 0 1.5px 2.5px rgb(15 23 42 / 9%),
    0 1px 1px rgb(15 23 42 / 3%);
}
:root[data-theme='dark'] .v-secondary {
  background: linear-gradient(
    180deg,
    color-mix(in srgb, white 7%, var(--surface-raised)) 0%,
    var(--surface-raised) 100%
  );
  border-color: var(--border-strong);
  box-shadow:
    inset 0 1px 0 rgb(255 255 255 / 12%),
    inset 0 -1px 0 rgb(0 0 0 / 42%),
    0 1px 2px rgb(0 0 0 / 38%);
}
:root[data-theme='dark'] .v-secondary:hover:not(:disabled) {
  background: linear-gradient(
    180deg,
    color-mix(in srgb, white 11%, var(--surface-raised)) 0%,
    color-mix(in srgb, white 4%, var(--surface-raised)) 100%
  );
  border-color: color-mix(in srgb, white 22%, var(--border-strong));
  box-shadow:
    inset 0 1px 0 rgb(255 255 255 / 16%),
    inset 0 -1px 0 rgb(0 0 0 / 44%),
    0 3px 10px -2px rgb(0 0 0 / 50%);
}
:root[data-theme='dark'] .v-secondary:active:not(:disabled) {
  background: var(--surface-sunken);
  box-shadow: inset 0 1.5px 3px rgb(0 0 0 / 45%);
}
.v-ghost {
  color: var(--text-2);
  background: transparent;
  border: 1px solid transparent;
  box-shadow: none;
}
.v-ghost:hover:not(:disabled) {
  background: color-mix(in srgb, var(--fill-2) 86%, transparent);
  border-color: var(--hairline);
  color: var(--text);
}
.v-ghost:active:not(:disabled) {
  background: var(--fill);
}
.v-danger {
  background: linear-gradient(
    180deg,
    color-mix(in srgb, var(--red) 10%, var(--surface-solid)) 0%,
    color-mix(in srgb, var(--red) 16%, var(--surface-solid)) 100%
  );
  color: color-mix(in srgb, var(--text-red, var(--red)) 76%, var(--text));
  border: 1px solid color-mix(in srgb, var(--red) 34%, var(--border));
  box-shadow:
    inset 0 1px 0 rgb(255 255 255 / 45%),
    0 1px 2px rgb(15 23 42 / 5%);
}
.v-danger:hover:not(:disabled) {
  background: linear-gradient(
    180deg,
    color-mix(in srgb, var(--red) 16%, var(--surface-solid)) 0%,
    color-mix(in srgb, var(--red) 24%, var(--surface-solid)) 100%
  );
  color: color-mix(in srgb, var(--text-red, var(--red)) 76%, var(--text));
  border-color: color-mix(in srgb, var(--red) 52%, var(--border-strong));
  transform: translateY(-0.5px);
  box-shadow:
    inset 0 1px 0 rgb(255 255 255 / 50%),
    0 3px 10px -3px color-mix(in srgb, var(--red) 28%, transparent);
}
:root[data-theme='dark'] .v-danger {
  background: color-mix(in srgb, var(--red) 14%, var(--surface-raised));
  box-shadow:
    inset 0 1px 0 rgb(255 255 255 / 8%),
    0 1px 2px rgb(0 0 0 / 34%);
}
:root[data-theme='dark'] .v-danger:hover:not(:disabled) {
  background: color-mix(in srgb, var(--red) 22%, var(--surface-raised));
}
:root[data-theme='light'][data-palette='snow'] .v-secondary {
  border-color: var(--border-strong);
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
@media (prefers-reduced-motion: reduce) {
  .btn {
    transition-duration: 0.01ms;
  }
  .spinner {
    animation-duration: 1.2s;
  }
}
</style>
