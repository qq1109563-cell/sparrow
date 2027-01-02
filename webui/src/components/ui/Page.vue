<script setup lang="ts">
withDefaults(defineProps<{ title?: string; subtitle?: string; width?: 'narrow' | 'normal' | 'wide' | 'full' }>(), { width: 'wide' })
</script>

<template>
  <div class="page" :class="`w-${width}`">
    <header
      v-if="title || subtitle || $slots.actions || $slots.header"
      class="head"
      :class="{
        'head-title-only': !subtitle && !$slots.actions && !$slots.header,
        'head-no-sub': !subtitle && !$slots.header,
      }"
    >
      <slot name="header">
        <div class="titles">
          <h2 v-if="title">{{ title }}</h2>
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
  font-family: var(--font-display);
  font-size: 21px;
  font-weight: 650;
  line-height: 1.28;
  letter-spacing: -0.02em;
  color: var(--text);
  -webkit-text-stroke: 0;
  text-shadow: none;
  max-width: 100%;
  overflow-wrap: anywhere;
  word-break: normal;
}
.sub {
  margin-top: 6px;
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
  gap: 20px;
  min-width: 0;
}
@media (max-width: 767px) {
  .page {
    padding: 16px 14px 32px;
    gap: 14px;
    min-width: 0;
    box-sizing: border-box;
  }
  .head {
    gap: 10px 12px;
    align-items: flex-start;
  }
  .head-title-only {
    display: none;
  }
  .head-no-sub .titles {
    display: none;
  }
  .titles {
    flex: 1 1 200px;
  }
  .titles h2 {
    display: none;
  }
  .sub {
    margin-top: 0;
    font-size: 13px;
  }
  .body {
    gap: 14px;
  }
}
</style>
