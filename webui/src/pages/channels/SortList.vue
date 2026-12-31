<script setup lang="ts">
import { ref } from 'vue'
import { ArrowDown, ArrowDownToLine, ArrowUp, ArrowUpToLine, GripVertical } from '@lucide/vue'

// Reorderable list used by the channel and API key pages. Dragging works with mouse and touch
// (pointer events on the handle); the arrow buttons cover keyboard and precise moves.

const props = defineProps<{
  modelValue: string[]
  labels: Record<string, { title: string; sub?: string }>
}>()
const emit = defineEmits<{ 'update:modelValue': [value: string[]]; commit: [value: string[]] }>()

const listEl = ref<HTMLElement | null>(null)
const dragging = ref('')

function move(id: string, to: number, commit = true): void {
  const arr = props.modelValue.filter((x) => x !== id)
  arr.splice(Math.max(0, Math.min(arr.length, to)), 0, id)
  emit('update:modelValue', arr)
  if (commit) emit('commit', arr)
}
function step(id: string, delta: number): void {
  const i = props.modelValue.indexOf(id)
  move(id, i + delta)
}
function onHandleKeydown(e: KeyboardEvent, id: string): void {
  const i = props.modelValue.indexOf(id)
  if (e.key === 'ArrowUp' && i > 0) {
    e.preventDefault()
    step(id, -1)
  } else if (e.key === 'ArrowDown' && i < props.modelValue.length - 1) {
    e.preventDefault()
    step(id, 1)
  } else if (e.key === 'Home' && i > 0) {
    e.preventDefault()
    move(id, 0)
  } else if (e.key === 'End' && i < props.modelValue.length - 1) {
    e.preventDefault()
    move(id, props.modelValue.length)
  }
}

function onDown(e: PointerEvent, id: string): void {
  if (e.button !== 0) return
  e.preventDefault()
  dragging.value = id
  const before = props.modelValue.join('\n')
  const onMove = (ev: PointerEvent) => {
    const rows = [...(listEl.value?.querySelectorAll<HTMLElement>('[data-sort-id]') || [])].filter((r) => r.dataset.sortId !== id)
    let to = rows.length
    for (let i = 0; i < rows.length; i++) {
      const r = rows[i].getBoundingClientRect()
      if (ev.clientY < r.top + r.height / 2) {
        to = i
        break
      }
    }
    if (to !== props.modelValue.indexOf(id)) move(id, to, false)
  }
  const onUp = () => {
    dragging.value = ''
    if (props.modelValue.join('\n') !== before) emit('commit', [...props.modelValue])
    document.body.style.userSelect = prevSelect
    window.removeEventListener('pointermove', onMove)
    window.removeEventListener('pointerup', onUp)
    window.removeEventListener('pointercancel', onUp)
  }
  // Window listeners instead of pointer capture: the row re-renders while it moves.
  const prevSelect = document.body.style.userSelect
  document.body.style.userSelect = 'none'
  window.addEventListener('pointermove', onMove)
  window.addEventListener('pointerup', onUp)
  window.addEventListener('pointercancel', onUp)
}
</script>

<template>
  <ol ref="listEl" class="sl">
    <li v-for="(id, i) in modelValue" :key="id" :data-sort-id="id" :class="{ dragging: dragging === id }">
      <button type="button" class="handle" :aria-label="`拖动 ${labels[id]?.title || id} 排序，可用上下方向键移动`" @pointerdown="onDown($event, id)" @keydown="onHandleKeydown($event, id)"><GripVertical /></button>
      <span class="idx mono">{{ i + 1 }}</span>
      <span class="text">
        <span class="title truncate">{{ labels[id]?.title || id }}</span>
        <span v-if="labels[id]?.sub" class="sub truncate">{{ labels[id].sub }}</span>
      </span>
      <slot name="extra" :id="id" />
      <span class="moves">
        <button type="button" title="置顶" aria-label="置顶" :disabled="i === 0" @click="move(id, 0)"><ArrowUpToLine /></button>
        <button type="button" title="上移" aria-label="上移" :disabled="i === 0" @click="step(id, -1)"><ArrowUp /></button>
        <button type="button" title="下移" aria-label="下移" :disabled="i === modelValue.length - 1" @click="step(id, 1)"><ArrowDown /></button>
        <button type="button" title="置底" aria-label="置底" :disabled="i === modelValue.length - 1" @click="move(id, modelValue.length)"><ArrowDownToLine /></button>
      </span>
    </li>
  </ol>
</template>

<style scoped>
.sl {
  container: sortlist / inline-size;
  list-style: none;
  margin: 0;
  padding: 0;
}
li {
  display: flex;
  align-items: center;
  gap: 10px;
  min-height: 52px;
  margin-bottom: 6px;
  padding: 6px 8px 6px 6px;
  border: 1px solid transparent;
  border-bottom-color: var(--hairline);
  border-radius: var(--radius-md);
  transition: background 0.18s var(--ease-out), box-shadow 0.18s var(--ease-out), border-color 0.18s var(--ease-out), transform 0.18s var(--ease-spring);
}
li:last-child {
  margin-bottom: 0;
  border-bottom-color: transparent;
}
li:hover {
  border-color: var(--hairline);
  background: color-mix(in srgb, var(--glass-bg) 84%, var(--accent-soft));
  box-shadow: var(--card-highlight), var(--shadow-sm), inset 0 0 0 0.5px color-mix(in srgb, var(--accent) 18%, transparent);
}
li.dragging {
  position: relative;
  z-index: 1;
  transform: scale(1.012);
  border: 1px solid color-mix(in srgb, var(--rome-primary-solid) 72%, transparent);
  border-bottom-color: transparent;
  background: color-mix(in srgb, var(--accent-soft) 55%, var(--glass-bg-strong));
  box-shadow: var(--glass-specular), var(--shadow-lg), 0 0 0 4px color-mix(in srgb, var(--rome-primary-solid) 12%, transparent), inset 0 0 0 1px var(--rome-primary-solid);
}
.handle {
  display: grid;
  place-items: center;
  width: 34px;
  height: 38px;
  border-radius: var(--radius-xs);
  color: var(--text-3);
  cursor: grab;
  touch-action: none;
  flex-shrink: 0;
}
.handle:hover {
  background: color-mix(in srgb, var(--rome-primary-solid) 14%, var(--accent-soft));
  color: color-mix(in srgb, var(--text) 76%, var(--rome-primary-solid) 24%);
  box-shadow: inset 0 0 0 1px color-mix(in srgb, var(--rome-primary-solid) 34%, transparent);
}
.dragging .handle {
  cursor: grabbing;
}
.handle svg {
  width: 16px;
  height: 16px;
}
.idx {
  width: 22px;
  text-align: right;
  font-size: 11.5px;
  color: color-mix(in srgb, var(--text-2) 80%, var(--rome-primary-solid) 20%);
  font-variant-numeric: tabular-nums;
  flex-shrink: 0;
}
.text {
  flex: 1;
  min-width: 0;
  display: flex;
  flex-direction: column;
}
.title {
  font-weight: 550;
}
.sub {
  font-size: 11.5px;
  color: var(--text-2);
}
.moves {
  display: flex;
  gap: 2px;
  flex-shrink: 0;
}
.moves button {
  display: grid;
  place-items: center;
  width: 32px;
  height: 32px;
  border-radius: var(--radius-xs);
  color: var(--text-2);
}
.moves button:hover:not(:disabled) {
  background: var(--accent-soft);
  color: var(--text);
}
.sl li:focus-within {
  border-color: color-mix(in srgb, var(--rome-primary-solid) 48%, var(--hairline));
  box-shadow: 0 0 0 3px color-mix(in srgb, var(--rome-primary-solid) 16%, transparent);
}
@media (prefers-reduced-motion: reduce) {
  li {
    transition: none;
  }
  li.dragging {
    transform: none;
  }
}
.moves button:disabled {
  opacity: 0.3;
}
.moves svg {
  width: 14px;
  height: 14px;
}
@container sortlist (max-width: 480px) {
  .moves button:nth-child(1),
  .moves button:nth-child(4) {
    display: none;
  }
}
</style>
