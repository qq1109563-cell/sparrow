<script setup lang="ts">
import { RotateCcw, Save, TriangleAlert } from '@lucide/vue'
import Btn from './Btn.vue'
import Skeleton from './Skeleton.vue'

defineProps<{
  title: string
  description?: string
  dirty?: boolean
  saving?: boolean
  loading?: boolean
  error?: string
}>()
const emit = defineEmits<{ save: []; reset: []; retry: [] }>()
</script>

<template>
  <section class="sec" :class="{ dirty }">
    <header class="head">
      <div class="titles">
        <h3>{{ title }}</h3>
        <p v-if="description" class="desc">{{ description }}</p>
      </div>
      <div v-if="$slots.actions" class="actions"><slot name="actions" /></div>
    </header>
    <div v-if="error" class="error-bar" role="alert" aria-live="polite">
      <TriangleAlert class="error-icon" aria-hidden="true" />
      <span class="error-message">{{ error }}</span>
      <Btn variant="ghost" size="sm" type="button" @click="emit('retry')">重试</Btn>
    </div>
    <div v-if="!error" class="body">
      <div v-if="loading" class="sk"><Skeleton h="16px" /><Skeleton h="16px" w="70%" /><Skeleton h="16px" w="85%" /></div>
      <slot v-else />
    </div>
    <Transition name="bar">
      <footer v-if="dirty" class="foot">
        <span class="note">有未保存的修改</span>
        <Btn variant="ghost" size="sm" :disabled="saving" @click="emit('reset')"><RotateCcw /> 还原</Btn>
        <Btn variant="primary" size="sm" :loading="saving" @click="emit('save')"><Save /> 保存</Btn>
      </footer>
    </Transition>
  </section>
</template>

<style scoped>
.sec {
  min-width: 0;
  border: 1px solid var(--border);
  border-radius: 16px;
  background: var(--rome-glass);
  box-shadow: inset 0 1px 0 var(--rome-glass-highlight), 0 1px 2px rgb(15 23 42 / 5%), 0 6px 20px -12px rgb(15 23 42 / 14%);
  -webkit-backdrop-filter: blur(10px) saturate(1.4);
  backdrop-filter: blur(10px) saturate(1.4);
  transition: border-color 0.2s var(--ease-out), box-shadow 0.2s var(--ease-out);
}
.sec.dirty {
  border-color: color-mix(in srgb, var(--accent) 34%, var(--border));
  box-shadow: inset 3px 0 0 var(--accent), inset 0 1px 0 var(--rome-glass-highlight), 0 1px 2px rgb(15 23 42 / 5%), 0 6px 20px -12px rgb(15 23 42 / 14%);
}
:root[data-theme='dark'] .sec {
  border-color: var(--border);
  box-shadow: inset 0 1px 0 var(--rome-glass-highlight), 0 1px 2px rgb(0 0 0 / 28%), 0 10px 26px -14px rgb(0 0 0 / 52%);
}
:root[data-theme='dark'] .sec.dirty {
  border-color: color-mix(in srgb, var(--accent) 38%, var(--border));
  box-shadow: inset 3px 0 0 var(--accent), inset 0 1px 0 var(--rome-glass-highlight), 0 1px 2px rgb(0 0 0 / 28%), 0 10px 26px -14px rgb(0 0 0 / 52%);
}
.head {
  display: flex;
  flex-wrap: wrap;
  align-items: flex-start;
  justify-content: space-between;
  gap: 6px 10px;
  padding: 14px 20px 8px;
}
.titles {
  min-width: 0;
}
h3 {
  font-size: 11px;
  font-weight: 650;
  line-height: 1.3;
  letter-spacing: 0.065em;
  text-transform: uppercase;
  color: var(--text-3);
}
.sec.dirty h3::before {
  display: inline-block;
  width: 6px;
  height: 6px;
  margin: 0 7px 1px 0;
  border-radius: 50%;
  background: var(--accent);
  box-shadow: 0 0 0 3px color-mix(in srgb, var(--accent) 16%, transparent);
  content: '';
}
.desc {
  margin-top: 3px;
  font-size: 12px;
  line-height: 1.45;
  color: var(--text-3);
  max-width: 640px;
}
.actions {
  display: flex;
  align-items: center;
  gap: 6px;
}
.body {
  padding: 2px 20px 14px;
}
.body :deep(.field.inline) {
  margin-inline: -4px;
  padding: 9px 10px;
}
.body :deep(.field.inline:last-child) {
  border-bottom: 0;
}
.body :deep(.disclosure) {
  border: 0;
  border-radius: 12px;
  background: transparent;
  box-shadow: none;
  -webkit-backdrop-filter: none;
  backdrop-filter: none;
}
.body :deep(.disclosure .trigger) {
  padding-inline: 0;
}
.body :deep(.disclosure .content) {
  padding-inline: 0;
}
.foot {
  position: sticky;
  bottom: 0;
  z-index: 6;
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  justify-content: flex-end;
  gap: 8px;
  padding: 10px 20px;
  border-top: 1px solid var(--hairline);
  border-radius: 0 0 16px 16px;
  background: color-mix(in srgb, var(--surface-solid) 86%, transparent);
  box-shadow: 0 -4px 12px -8px rgb(15 23 42 / 14%);
  -webkit-backdrop-filter: blur(12px) saturate(1.3);
  backdrop-filter: blur(12px) saturate(1.3);
}
:root[data-theme='dark'] .foot {
  background: color-mix(in srgb, var(--surface-solid) 88%, transparent);
  box-shadow: 0 -4px 14px -8px rgb(0 0 0 / 48%);
}
.note {
  display: inline-flex;
  align-items: center;
  gap: 7px;
  margin-right: auto;
  font-size: 12px;
  font-weight: 600;
  color: var(--accent);
}
.note::before {
  width: 6px;
  height: 6px;
  flex: 0 0 auto;
  border-radius: var(--radius-pill, 999px);
  background: var(--accent);
  box-shadow: 0 0 0 3px color-mix(in srgb, var(--accent) 14%, transparent);
  content: '';
}
.error-bar {
  display: flex;
  align-items: center;
  gap: 8px;
  margin: 4px 20px 0;
  padding: 8px 10px;
  border: 1px solid color-mix(in srgb, var(--red) 28%, var(--border));
  border-radius: 10px;
  background: color-mix(in srgb, var(--red) 8%, transparent);
  color: var(--text);
  font-size: 12.5px;
}
.error-icon {
  width: 15px;
  height: 15px;
  flex: 0 0 auto;
  color: var(--red);
}
.error-message {
  min-width: 0;
  flex: 1;
  color: color-mix(in srgb, var(--red) 76%, var(--text));
}
.error-bar :deep(.btn) {
  flex: 0 0 auto;
}
.sk {
  display: flex;
  flex-direction: column;
  gap: 10px;
  padding: 8px 0;
}
.bar-enter-active,
.bar-leave-active {
  transition: opacity 0.2s, transform 0.2s var(--ease-out);
}
.bar-enter-from,
.bar-leave-to {
  opacity: 0;
  transform: translateY(6px);
}
@media (max-width: 767px) {
  .head,
  .body,
  .foot {
    padding-inline: 16px;
  }
  .error-bar {
    margin-inline: 16px;
  }
  .foot {
    bottom: calc(var(--tabbar-h) + 12px + env(safe-area-inset-bottom));
    z-index: 6;
  }
}
@media (prefers-reduced-transparency: reduce) {
  .sec,
  .foot {
    background: var(--surface-solid);
    backdrop-filter: none;
    -webkit-backdrop-filter: none;
  }
}
:root[data-theme='light'][data-palette='snow'] .sec {
  border-color: var(--border-strong);
  background: var(--surface-solid);
  box-shadow: 0 1px 2px rgb(15 23 42 / 6%), 0 6px 18px -10px rgb(15 23 42 / 12%);
}
:root[data-theme='light'][data-palette='snow'] .sec.dirty {
  border-color: color-mix(in srgb, var(--accent) 68%, var(--border-strong));
  box-shadow: inset 3px 0 0 var(--accent), 0 1px 2px rgb(15 23 42 / 6%), 0 6px 18px -10px color-mix(in srgb, var(--accent) 14%, transparent);
}
:root[data-theme='light'][data-palette='snow'] .foot {
  border-top-color: var(--border);
  background: var(--surface-solid);
  -webkit-backdrop-filter: none;
  backdrop-filter: none;
}
</style>
