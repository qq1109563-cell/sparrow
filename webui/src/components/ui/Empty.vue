<script setup lang="ts">
defineProps<{ title: string; detail?: string }>()
</script>

<template>
  <div class="empty">
    <div class="icon"><slot name="icon" /></div>
    <p class="title">{{ title }}</p>
    <p v-if="detail" class="detail">{{ detail }}</p>
    <div v-if="$slots.default" class="actions"><slot /></div>
  </div>
</template>

<style scoped>
.empty {
  position: relative;
  display: flex;
  flex-direction: column;
  align-items: center;
  justify-content: center;
  gap: 7px;
  min-height: 180px;
  margin: 8px 0;
  padding: 30px 18px;
  border: 0.5px solid color-mix(in srgb, var(--text-1) 8%, transparent);
  border-radius: 22px;
  background: color-mix(in srgb, var(--fill-2) 38%, transparent);
  box-shadow: inset 0 1px 0 color-mix(in srgb, #fff 30%, transparent);
  text-align: center;
}
.empty::before {
  position: absolute;
  inset: 0 18% auto;
  height: 1px;
  content: '';
  background: linear-gradient(90deg, transparent, color-mix(in srgb, #fff 52%, transparent), transparent);
}
.icon :deep(svg) {
  width: 28px;
  height: 28px;
  padding: 10px;
  box-sizing: content-box;
  border-radius: 50%;
  background: color-mix(in srgb, var(--fill-2) 80%, transparent);
  color: var(--text-3);
  margin-bottom: 8px;
}
.title {
  font-size: 13px;
  font-weight: 600;
  color: var(--text-2);
}
.detail {
  font-size: 12px;
  color: var(--text-3);
  max-width: 320px;
}
.actions {
  margin-top: 10px;
}
</style>
