<script setup lang="ts">
import { RotateCcw, Save } from '@lucide/vue'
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
const emit = defineEmits<{ save: []; reset: [] }>()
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
    <div class="body">
      <p v-if="error" class="err" role="alert" aria-live="polite">{{ error }}</p>
      <div v-else-if="loading" class="sk"><Skeleton h="16px" /><Skeleton h="16px" w="70%" /><Skeleton h="16px" w="85%" /></div>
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
  border-radius: var(--radius-lg, 20px);
  background: transparent;
  transition: box-shadow 0.2s;
}
.sec.dirty {
  box-shadow: none;
}
.head {
  display: flex;
  flex-wrap: wrap;
  align-items: flex-start;
  justify-content: space-between;
  gap: 6px 10px;
  padding: 0 6px 7px;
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
.desc {
  margin-top: 3px;
  font-size: 12px;
  line-height: 1.4;
  color: var(--text-3);
  max-width: 640px;
}
.actions {
  display: flex;
  align-items: center;
  gap: 6px;
}
.body {
  padding: 2px 14px 8px;
  border: 1px solid var(--rome-glass-border);
  border-radius: var(--radius-lg, 20px);
  background: var(--rome-glass);
  box-shadow: inset 0 1px 0 var(--rome-glass-highlight), var(--shadow-sm);
  -webkit-backdrop-filter: blur(10px) saturate(1.4);
  backdrop-filter: blur(10px) saturate(1.4);
}
.body :deep(.field.inline) {
  margin-inline: -4px;
  padding: 8px 10px;
}
.body :deep(.field.inline:last-child) {
  border-bottom: 0;
}
.body :deep(.disclosure) {
  border: 0;
  border-radius: 0;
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
.sec.dirty .body {
  border-radius: var(--radius-lg, 20px) var(--radius-lg, 20px) 0 0;
  border-color: color-mix(in srgb, var(--accent) 34%, var(--rome-glass-border));
}
.foot {
  position: sticky;
  bottom: 0;
  z-index: 6;
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  justify-content: flex-end;
  gap: 6px;
  padding: 8px 12px;
  border: 1px solid color-mix(in srgb, var(--accent) 34%, var(--rome-glass-border));
  border-top-color: var(--rome-glass-highlight);
  border-radius: 0 0 var(--radius-lg, 20px) var(--radius-lg, 20px);
  background: color-mix(in srgb, var(--accent-soft) 54%, var(--rome-glass));
  box-shadow: inset 0 1px 0 var(--rome-glass-highlight), var(--shadow-sm);
  -webkit-backdrop-filter: blur(10px) saturate(1.4);
  backdrop-filter: blur(10px) saturate(1.4);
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
.err {
  padding: 12px 0;
  font-size: 12.5px;
  color: var(--red);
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
  .foot {
    bottom: calc(var(--tabbar-h) + 12px + env(safe-area-inset-bottom));
    z-index: 6;
  }
}
@media (prefers-reduced-transparency: reduce) {
  .body,
  .foot {
    background: var(--surface-solid);
    backdrop-filter: none;
    -webkit-backdrop-filter: none;
  }
}
</style>
