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
  height: 28px;
  padding: 0 11px;
  border-radius: 999px;
  font-size: 12.5px;
  font-weight: 500;
  white-space: nowrap;
  user-select: none;
  -webkit-backdrop-filter: blur(18px) saturate(170%);
  backdrop-filter: blur(18px) saturate(170%);
  transition: background 0.2s var(--ease-out), color 0.2s var(--ease-out), box-shadow 0.2s var(--ease-out), transform 0.2s var(--ease-spring), opacity 0.2s var(--ease-out);
}
.btn:active:not(:disabled) {
  transform: scale(0.97);
}
.btn:disabled {
  opacity: 0.45;
}
.btn :deep(svg) {
  width: 14px;
  height: 14px;
  flex-shrink: 0;
}
.s-sm {
  height: 24px;
  padding: 0 8px;
  font-size: 12px;
  border-radius: 999px;
}
.s-lg {
  height: 40px;
  padding: 0 18px;
  font-size: 14px;
  border-radius: 999px;
}
.s-lg :deep(svg) {
  width: 17px;
  height: 17px;
}
.icon {
  width: 28px;
  padding: 0;
}
.icon.s-sm {
  width: 24px;
}
.block {
  display: flex;
  width: 100%;
}
.v-primary {
  background: linear-gradient(180deg, color-mix(in srgb, var(--blue) 88%, white 12%) 0%, var(--blue) 100%);
  color: #fff;
  box-shadow: inset 0 1px 0 rgba(255, 255, 255, 0.28), inset 0 -0.5px 0 rgba(0, 0, 0, 0.12), 0 2px 5px rgba(0, 122, 255, 0.22);
}
.v-primary:hover:not(:disabled) {
  filter: brightness(1.06);
  box-shadow: inset 0 1px 0 rgba(255, 255, 255, 0.32), inset 0 -0.5px 0 rgba(0, 0, 0, 0.12), 0 4px 10px rgba(0, 122, 255, 0.24);
}
.v-secondary {
  background: color-mix(in srgb, var(--fill-2) 88%, transparent);
  color: var(--text);
  box-shadow: inset 0 0 0 0.5px color-mix(in srgb, white 42%, var(--border)), inset 0 1px 0 rgba(255, 255, 255, 0.24), 0 1px 2px rgba(0, 0, 0, 0.05);
}
.v-secondary:hover:not(:disabled) {
  background: color-mix(in srgb, var(--fill) 88%, transparent);
}
.v-ghost {
  color: var(--text-2);
  background: color-mix(in srgb, var(--fill-2) 52%, transparent);
  box-shadow: inset 0 0 0 0.5px color-mix(in srgb, white 34%, var(--border));
}
.v-ghost:hover:not(:disabled) {
  background: color-mix(in srgb, var(--fill-2) 88%, transparent);
  color: var(--text);
}
.v-danger {
  background: linear-gradient(180deg, color-mix(in srgb, var(--red) 12%, transparent), color-mix(in srgb, var(--red) 18%, transparent));
  color: var(--red);
  box-shadow: inset 0 0 0 0.5px color-mix(in srgb, var(--red) 28%, transparent), inset 0 1px 0 rgba(255, 255, 255, 0.2);
}
.v-danger:hover:not(:disabled) {
  background: color-mix(in srgb, var(--red) 24%, transparent);
}
.loading {
  color: transparent !important;
}
.loading :deep(svg) {
  opacity: 0;
}
.spinner {
  position: absolute;
  width: 14px;
  height: 14px;
  border-radius: 50%;
  border: 2px solid currentColor;
  border-color: rgba(255, 255, 255, 0.9) rgba(255, 255, 255, 0.25) rgba(255, 255, 255, 0.25);
  animation: spin 0.7s linear infinite;
}
.v-secondary .spinner,
.v-ghost .spinner {
  border-color: var(--text-2) var(--fill) var(--fill);
}
</style>
