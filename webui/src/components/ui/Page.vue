<script setup lang="ts">
withDefaults(defineProps<{ title?: string; subtitle?: string; width?: 'narrow' | 'normal' | 'wide' | 'full' }>(), { width: 'wide' })
</script>

<template>
  <div class="page" :class="`w-${width}`">
    <header v-if="title || $slots.actions || $slots.header" class="head">
      <slot name="header">
        <div class="titles">
          <h2>{{ title }}</h2>
          <p v-if="subtitle" class="sub">{{ subtitle }}</p>
        </div>
      </slot>
      <div v-if="$slots.actions" class="actions"><slot name="actions" /></div>
    </header>
    <div v-if="$slots.toolbar" class="toolbar"><slot name="toolbar" /></div>
    <div class="body"><slot /></div>
  </div>
</template>

<style scoped>
.page {
  container-type: inline-size;
  margin: 0 auto;
  width: 100%;
  min-width: 0;
  box-sizing: border-box;
  padding: 24px clamp(20px, 3vw, 48px) 48px;
  display: flex;
  flex-direction: column;
  gap: 18px;
}
.w-narrow { max-width: 900px; }
.w-normal { max-width: 1200px; }
.w-wide { max-width: 1720px; }
.w-full { max-width: none; }
.head {
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  justify-content: space-between;
  gap: 16px 24px;
}
.titles {
  flex: 1 1 420px;
  min-width: 0;
}
h2 {
  font-family: var(--font-rome);
  font-size: 30px;
  font-weight: 400;
  line-height: 1.24;
  letter-spacing: 0;
  color: var(--rome-title);
  -webkit-text-stroke: clamp(2px, 0.35vw, 6px) var(--rome-title-edge);
  paint-order: stroke fill;
  max-width: 100%;
  overflow-wrap: anywhere;
  word-break: normal;
}
.sub {
  margin-top: 7px;
  font-size: 13.5px;
  line-height: 1.5;
  color: var(--text-2);
  max-width: 680px;
}
.actions {
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  gap: 8px;
  flex: 0 1 auto;
  min-width: 0;
}
.toolbar {
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  gap: 12px;
}
.body {
  display: flex;
  flex-direction: column;
  gap: 24px;
  min-width: 0;
}
@media (max-width: 768px) {
  .page {
    padding: 18px 14px 32px;
    gap: 16px;
    min-width: 0;
    box-sizing: border-box;
  }
  h2 {
    font-size: 24px;
    -webkit-text-stroke-width: 3px;
  }
  .sub {
    margin-top: 5px;
    font-size: 13px;
  }
  .body {
    gap: 16px;
  }
}
</style>
