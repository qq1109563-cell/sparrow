<script setup lang="ts">
import { ref, useId } from 'vue'

const props = withDefaults(defineProps<{
  title: string
  note?: string
  collapsible?: boolean
  defaultOpen?: boolean
}>(), {
  collapsible: false,
  defaultOpen: true,
})

const open = ref(props.defaultOpen)
const contentId = `detail-section-${useId()}`
</script>

<template>
  <section class="ds">
    <header :class="{ collapsible: props.collapsible }">
      <button
        v-if="props.collapsible"
        type="button"
        class="trigger"
        :aria-expanded="open"
        :aria-controls="contentId"
        :aria-label="`${title}${open ? '，收起' : '，展开'}`"
        @click="open = !open"
      >
        <span class="t">{{ title }}<span v-if="note" class="n">{{ note }}</span></span>
        <span class="chevron" aria-hidden="true" />
      </button>
      <p v-else class="t">{{ title }}<span v-if="note" class="n">{{ note }}</span></p>
      <div v-if="$slots.actions" class="a"><slot name="actions" /></div>
    </header>
    <div v-if="props.collapsible" v-show="open" :id="contentId" class="body">
      <slot />
    </div>
    <slot v-else />
  </section>
</template>

<style scoped>
.ds {
  display: flex;
  flex-direction: column;
  gap: 10px;
  padding: 12px 14px;
  border: 0.5px solid color-mix(in srgb, var(--glass-border) 70%, var(--accent-line));
  border-radius: 18px;
  background: var(--glass-bg);
  box-shadow: var(--glass-specular), var(--shadow-sm);
  backdrop-filter: var(--glass-blur);
  -webkit-backdrop-filter: var(--glass-blur);
  min-width: 0;
}
header {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 8px;
  padding-bottom: 8px;
  border-bottom: 0.5px solid color-mix(in srgb, var(--hairline) 82%, transparent);
}
header.collapsible {
  align-items: center;
}
.trigger {
  display: flex;
  align-items: center;
  gap: 7px;
  flex: 1;
  min-width: 0;
  text-align: left;
}
.trigger:focus-visible {
  outline: 2px solid var(--accent);
  outline-offset: 3px;
  border-radius: 7px;
}
.chevron {
  width: 7px;
  height: 7px;
  flex: 0 0 auto;
  border-right: 1.5px solid var(--text-2);
  border-bottom: 1.5px solid var(--text-2);
  transform: rotate(-45deg);
  transition: transform 0.18s var(--ease-out);
}
.trigger[aria-expanded='true'] .chevron {
  transform: rotate(45deg);
}
.body {
  display: flex;
  flex-direction: column;
  gap: 10px;
  min-width: 0;
}
.t {
  font-size: 12px;
  font-weight: 650;
  letter-spacing: -0.01em;
  color: var(--text);
}
.n {
  margin-left: 6px;
  font-weight: 400;
  color: color-mix(in srgb, var(--text-2) 84%, var(--text-3));
}
.a {
  display: flex;
  gap: 6px;
  align-items: center;
}
@media (prefers-reduced-transparency: reduce) {
  .ds {
    background: var(--surface-solid);
    backdrop-filter: none;
    -webkit-backdrop-filter: none;
  }
}
:root[data-theme='dark'] .ds {
  border-color: color-mix(in srgb, var(--glass-border) 82%, var(--accent-line));
}
@media (prefers-reduced-motion: no-preference) {
  .ds {
    transition: border-color 0.2s var(--ease-out), box-shadow 0.2s var(--ease-out);
  }
  .ds:hover {
    border-color: color-mix(in srgb, var(--accent-line) 72%, var(--glass-border));
    box-shadow: var(--glass-specular), 0 8px 22px -16px color-mix(in srgb, var(--accent) 28%, transparent);
  }
}
</style>
