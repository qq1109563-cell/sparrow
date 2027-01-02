<script setup lang="ts" generic="T extends string">
import { computed, nextTick, ref, useAttrs } from 'vue'

defineOptions({ inheritAttrs: false })

const props = defineProps<{
  modelValue: T
  options: { value: T; label: string }[]
  size?: 'sm' | 'md'
}>()
const emit = defineEmits<{ 'update:modelValue': [value: T] }>()
const attrs = useAttrs()
const optionRefs = ref<Array<HTMLButtonElement | null>>([])

const index = computed(() => Math.max(0, props.options.findIndex((o) => o.value === props.modelValue)))
const optionCount = computed(() => Math.max(1, props.options.length))

function focusOption(nextIndex: number): void {
  optionRefs.value[nextIndex]?.focus()
}

function selectOption(nextIndex: number, moveFocus = false): void {
  const option = props.options[nextIndex]
  if (!option) return
  emit('update:modelValue', option.value)
  if (moveFocus) nextTick(() => focusOption(nextIndex))
}

function onKeydown(event: KeyboardEvent, currentIndex: number): void {
  const key = event.key
  if (!['ArrowLeft', 'ArrowRight', 'Home', 'End'].includes(key)) return
  event.preventDefault()
  const count = props.options.length
  if (!count) return

  let nextIndex = currentIndex
  if (key === 'Home') nextIndex = 0
  else if (key === 'End') nextIndex = count - 1
  else nextIndex = (currentIndex + (key === 'ArrowRight' ? 1 : -1) + count) % count
  selectOption(nextIndex, true)
}
</script>

<template>
  <div
    v-bind="attrs"
    class="seg"
    :class="size === 'sm' ? 's-sm' : ''"
    role="radiogroup"
    aria-orientation="horizontal"
    :style="{ '--n': optionCount, '--i': index }"
  >
    <span class="thumb" aria-hidden="true" />
    <button
      v-for="opt in options"
      :key="opt.value"
      :ref="(el) => { optionRefs[options.indexOf(opt)] = el as HTMLButtonElement }"
      type="button"
      role="radio"
      :aria-checked="opt.value === modelValue"
      :tabindex="options.indexOf(opt) === index ? 0 : -1"
      :class="{ on: opt.value === modelValue }"
      @click="selectOption(options.indexOf(opt))"
      @keydown="onKeydown($event, options.indexOf(opt))"
    >
      {{ opt.label }}
    </button>
  </div>
</template>

<style scoped>
.seg {
  position: relative;
  display: inline-grid;
  grid-template-columns: repeat(var(--n), minmax(0, 1fr));
  padding: 2.5px;
  border-radius: 11px;
  background: color-mix(in srgb, var(--surface-sunken) 88%, transparent);
  border: 1px solid var(--hairline);
  box-shadow: inset 0 1px 2px rgb(15 23 42 / 5%);
  flex-shrink: 0;
  height: 34px;
}
.thumb {
  position: absolute;
  top: 2.5px;
  bottom: 2.5px;
  left: 2.5px;
  width: calc((100% - 5px) / var(--n));
  transform: translateX(calc(var(--i) * 100%));
  border-radius: 8.5px;
  background: color-mix(in srgb, var(--surface-solid) 94%, transparent);
  box-shadow:
    inset 0 1px 0 rgb(255 255 255 / 86%),
    0 2px 6px -1px rgb(15 23 42 / 11%),
    0 0 0 0.5px var(--border);
  transition: transform 0.28s var(--ease-spring), box-shadow 0.2s var(--ease-out);
}
:root[data-theme='dark'] .seg {
  box-shadow: inset 0 1px 2px rgb(0 0 0 / 28%);
}
:root[data-theme='dark'] .thumb {
  background: color-mix(in srgb, var(--surface-raised) 92%, transparent);
  box-shadow:
    inset 0 1px 0 rgb(255 255 255 / 14%),
    0 2px 8px -1px rgb(0 0 0 / 42%),
    0 0 0 0.5px var(--border);
}
/* One line while there is room; a squeezed control (a phone-width dialog) wraps instead of
   letting the label run out of its segment. */
button {
  position: relative;
  z-index: 1;
  min-width: 0;
  min-height: 28px;
  padding: 2px 12px;
  border-radius: 7px;
  font-size: 12.5px;
  font-weight: 500;
  line-height: 1.2;
  color: var(--text-2);
  overflow-wrap: anywhere;
  transition: color 0.18s var(--ease-out);
  touch-action: manipulation;
}
button:focus-visible {
  outline: 2px solid color-mix(in srgb, var(--accent) 78%, var(--surface-solid));
  outline-offset: -2px;
  z-index: 2;
}
button:hover {
  color: var(--text);
}
button.on {
  color: var(--text);
  font-weight: 600;
}
.s-sm {
  height: 28px;
  border-radius: 8px;
}
.s-sm .thumb {
  border-radius: 6px;
}
.s-sm button {
  min-height: 22px;
  padding: 2px 10px;
  border-radius: 5px;
  font-size: 12px;
}
@media (max-width: 480px) {
  button {
    padding: 3px 6px;
    font-size: 12px;
  }
}
@media (pointer: coarse), (max-width: 768px) {
  button::after {
    content: '';
    position: absolute;
    top: 50%;
    left: 50%;
    width: max(100%, 44px);
    height: 44px;
    transform: translate(-50%, -50%);
    pointer-events: auto;
  }
}
</style>
