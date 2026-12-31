<script setup lang="ts">
import { computed, ref, useId } from 'vue'
import { ChevronDown } from '@lucide/vue'

const props = withDefaults(
  defineProps<{
    title?: string
    summary?: string
    count?: number
    embedded?: boolean
    defaultOpen?: boolean
    open?: boolean
  }>(),
  {
    title: '高级选项',
    embedded: false,
    defaultOpen: false,
    open: undefined,
  },
)

const emit = defineEmits<{ 'update:open': [value: boolean] }>()

const disclosureId = useId()
const contentId = disclosureId + '-content'
const buttonId = disclosureId + '-button'
const internalOpen = ref(props.defaultOpen)
const isOpen = computed(() => props.open ?? internalOpen.value)

function toggle() {
  const nextOpen = !isOpen.value
  if (props.open === undefined) internalOpen.value = nextOpen
  emit('update:open', nextOpen)
}
</script>

<template>
  <section class="disclosure" :class="{ open: isOpen, embedded }">
    <button
      :id="buttonId"
      type="button"
      class="trigger"
      :aria-expanded="isOpen"
      :aria-controls="contentId"
      @click="toggle"
    >
      <span class="heading">
        <span class="title">{{ title }}</span>
        <span v-if="summary && !isOpen" class="summary">{{ summary }}</span>
      </span>
      <span class="meta">
        <span v-if="typeof count === 'number'" class="count" :aria-label="count + ' 项'">{{ count }}</span>
        <ChevronDown class="chevron" aria-hidden="true" />
      </span>
    </button>
    <Transition name="disclosure">
      <div v-show="isOpen" :id="contentId" class="content" role="region" :aria-labelledby="buttonId">
        <slot />
      </div>
    </Transition>
  </section>
</template>

<style scoped>
.disclosure {
  min-width: 0;
  overflow: hidden;
  border: 1px solid var(--rome-glass-border);
  border-radius: var(--radius-md, 16px);
  background: var(--rome-glass);
  box-shadow: inset 0 1px 0 var(--rome-glass-highlight), var(--shadow-sm);
  -webkit-backdrop-filter: blur(12px) saturate(1.35);
  backdrop-filter: blur(12px) saturate(1.35);
}
.trigger {
  display: flex;
  width: 100%;
  min-height: 54px;
  align-items: center;
  justify-content: space-between;
  gap: 14px;
  padding: 11px 14px;
  border: 0;
  border-radius: inherit;
  background: transparent;
  color: var(--text);
  text-align: left;
  cursor: pointer;
  transition: background 0.2s var(--ease-out), color 0.2s var(--ease-out);
}
.trigger:hover {
  background: color-mix(in srgb, var(--surface-hover) 68%, transparent);
}
.trigger:focus-visible {
  outline: 2px solid var(--focus-ring);
  outline-offset: -3px;
}
.heading {
  display: flex;
  min-width: 0;
  flex: 1 1 auto;
  flex-wrap: wrap;
  align-items: baseline;
  gap: 3px 10px;
}
.title {
  min-width: 0;
  font-size: 13px;
  font-weight: 650;
  letter-spacing: -0.01em;
}
.summary {
  min-width: 0;
  overflow: hidden;
  color: var(--text-3);
  font-size: 11.5px;
  line-height: 1.4;
  text-overflow: ellipsis;
  white-space: nowrap;
}
.meta {
  display: inline-flex;
  flex: 0 0 auto;
  align-items: center;
  gap: 8px;
  color: var(--text-2);
}
.count {
  min-width: 1.25em;
  color: var(--text-3);
  font-size: 11.5px;
  font-variant-numeric: tabular-nums;
  font-weight: 600;
  line-height: 1.2;
  text-align: center;
}
.disclosure.embedded {
  border: 0;
  border-radius: 0;
  background: transparent;
  box-shadow: none;
  -webkit-backdrop-filter: none;
  backdrop-filter: none;
}
.disclosure.embedded .trigger {
  padding-inline: 0;
}
.disclosure.embedded .content {
  padding-inline: 0;
}
.chevron {
  width: 17px;
  height: 17px;
  flex: 0 0 auto;
  color: var(--text-3);
  transition: transform 0.24s var(--ease-out), color 0.2s var(--ease-out);
}
.open .chevron {
  color: var(--accent);
  transform: rotate(180deg);
}
.content {
  padding: 12px 14px 14px;
  border-top: 1px solid var(--hairline);
  color: var(--text);
}
.disclosure-enter-active,
.disclosure-leave-active {
  transition: opacity 0.2s var(--ease-out), transform 0.2s var(--ease-out);
}
.disclosure-enter-from,
.disclosure-leave-to {
  opacity: 0;
  transform: translateY(-4px);
}
@media (prefers-reduced-motion: reduce) {
  .trigger,
  .chevron,
  .disclosure-enter-active,
  .disclosure-leave-active {
    transition-duration: 0.01ms;
  }
}
@media (prefers-reduced-transparency: reduce) {
  .disclosure {
    background: var(--surface-solid);
    -webkit-backdrop-filter: none;
    backdrop-filter: none;
  }
}
@media (max-width: 560px) {
  .trigger {
    min-height: 50px;
    padding-inline: 12px;
  }
  .content {
    padding: 10px 12px 12px;
  }
}
</style>
