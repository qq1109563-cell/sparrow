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
      <p v-if="error" class="err">{{ error }}</p>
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
  gap: 8px 12px;
  padding: 0 8px 9px;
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
  margin-top: 5px;
  font-size: 12px;
  line-height: 1.5;
  color: var(--text-3);
  max-width: 640px;
}
.actions {
  display: flex;
  align-items: center;
  gap: 6px;
}
.body {
  padding: 4px 18px 12px;
  border: 0.5px solid color-mix(in srgb, var(--border) 82%, transparent);
  border-radius: var(--radius-lg, 20px);
  background: color-mix(in srgb, var(--surface) 80%, transparent);
  box-shadow: 0 0.5px 1px rgba(0, 0, 0, 0.035), 0 10px 26px -20px rgba(0, 0, 0, 0.28),
    var(--glass-specular);
  -webkit-backdrop-filter: blur(18px) saturate(1.08);
  backdrop-filter: blur(18px) saturate(1.08);
}
.body :deep(.field.inline) {
  margin-inline: -6px;
  padding-inline: 12px;
}
.body :deep(.field.inline:last-child) {
  border-bottom: 0;
}
.sec.dirty .body {
  border-radius: var(--radius-lg, 20px) var(--radius-lg, 20px) 0 0;
}
.foot {
  position: sticky;
  bottom: 0;
  display: flex;
  align-items: center;
  justify-content: flex-end;
  gap: 8px;
  padding: 10px 14px;
  border-top: 0.5px solid var(--hairline);
  border: 0.5px solid color-mix(in srgb, var(--border) 82%, transparent);
  border-top-color: var(--hairline);
  border-radius: 0 0 var(--radius-lg, 20px) var(--radius-lg, 20px);
  background: color-mix(in srgb, var(--surface) 84%, transparent);
  box-shadow: var(--glass-specular);
  -webkit-backdrop-filter: blur(18px) saturate(1.08);
  backdrop-filter: blur(18px) saturate(1.08);
}
.note {
  margin-right: auto;
  font-size: 12px;
  color: var(--accent);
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
</style>
