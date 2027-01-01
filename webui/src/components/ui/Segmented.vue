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
  padding: 2px;
  border-radius: 999px;
  background: color-mix(in srgb, var(--rome-primary-solid) 12%, var(--fill-2));
  -webkit-backdrop-filter: blur(20px) saturate(170%);
  backdrop-filter: blur(20px) saturate(170%);
  box-shadow: inset 0 0 0 0.5px color-mix(in srgb, var(--accent) 28%, var(--border)), var(--glass-specular);
  flex-shrink: 0;
  height: 34px;
}
.thumb {
  position: absolute;
  top: 3px;
  bottom: 3px;
  left: 2px;
  width: calc((100% - 4px) / var(--n));
  transform: translateX(calc(var(--i) * 100%));
  border-radius: 999px;
  background: linear-gradient(180deg, color-mix(in srgb, var(--accent) 12%, var(--surface-raised)) 0%, var(--surface-raised) 100%);
  border: 0.5px solid color-mix(in srgb, var(--accent) 26%, var(--border));
  box-shadow: var(--glass-specular), var(--shadow-sm), 0 0 0 0.5px color-mix(in srgb, var(--accent) 10%, transparent);
  transition: transform 0.34s var(--ease-spring), box-shadow 0.2s var(--ease-out);
}
/* One line while there is room; a squeezed control (a phone-width dialog) wraps instead of
   letting the label run out of its segment. */
button {
  position: relative;
  z-index: 1;
  min-width: 0;
  min-height: 30px;
  padding: 3px 13px;
  font-size: 12.5px;
  font-weight: 500;
  line-height: 1.2;
  color: var(--text-2);
  overflow-wrap: anywhere;
  transition: color 0.2s var(--ease-out);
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
.s-sm button {
  min-height: 24px;
  padding: 2px 10px;
  font-size: 12px;
}
.s-sm { height: 28px; }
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
