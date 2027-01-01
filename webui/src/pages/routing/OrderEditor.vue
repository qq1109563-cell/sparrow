<script setup lang="ts">
import { computed, onBeforeUnmount, ref, watch } from 'vue'
import { ArrowDown, ArrowDownToLine, ArrowUp, ArrowUpToLine, GripVertical, RotateCcw, Save } from '@lucide/vue'
import { openChannel } from '@/links'
import Badge from '@/components/ui/Badge.vue'
import Btn from '@/components/ui/Btn.vue'
import ProviderIcon from '@/components/ProviderIcon.vue'
import { channelProvider } from '@/utils/providers'
import { channelLabel, channelState } from '@/pages/models/shared'
import { useCardDrag } from '@/pages/channels/useCardDrag'

// Drag ordering (mouse and touch, from the grip) of routing channels with explicit 保存 / 还原.
// The move buttons stay for precise single steps.

const props = withDefaults(
  defineProps<{ order: string[]; saving?: boolean; disabled?: boolean; emptyText?: string; compact?: boolean; hideFooter?: boolean; model?: string }>(),
  { emptyText: '当前没有可排序的账户或渠道。' },
)
const emit = defineEmits<{ save: [order: string[]]; change: [order: string[]] }>()

const locked = computed(() => props.disabled || props.saving)
const draft = ref<string[]>([...props.order])
const dirty = computed(() => JSON.stringify(draft.value) !== JSON.stringify(props.order))
watch(
  () => props.order,
  (o, prev) => {
    const incoming = JSON.stringify(o)
    const current = JSON.stringify(draft.value)
    const wasDirty = prev !== undefined && current !== JSON.stringify(prev)
    if (!wasDirty || incoming === current) draft.value = [...o]
  },
)
watch(draft, (d) => emit('change', d), { deep: true })

const moved = computed(() => {
  const orig = new Map(props.order.map((k, i) => [k, i]))
  return new Set(draft.value.filter((k, i) => orig.get(k) !== i))
})

function move(from: number, to: number): void {
  if (locked.value || to < 0 || to >= draft.value.length || from === to) return
  const next = [...draft.value]
  const [item] = next.splice(from, 1)
  next.splice(to, 0, item)
  draft.value = next
}

// ---- drag: reorders the draft live; saving stays explicit ----
const dragFeedback = ref('')
let dragFeedbackTimer: ReturnType<typeof setTimeout> | undefined
function showDragFeedback(next: string[], previous: string[]): void {
  const changed = next.find((key, index) => key !== previous[index]) || next[0] || ''
  if (!changed) return
  dragFeedback.value = changed
  if (dragFeedbackTimer) clearTimeout(dragFeedbackTimer)
  dragFeedbackTimer = setTimeout(() => {
    dragFeedback.value = ''
    dragFeedbackTimer = undefined
  }, 1400)
}
const drag = useCardDrag(draft, showDragFeedback)
const dragTarget = ref('')
watch(
  () => drag.dragging.value,
  (id) => {
    if (!id) dragTarget.value = ''
  },
)
function markDragTarget(key: string): void {
  if (drag.dragging.value && key !== drag.dragging.value) dragTarget.value = key
}

function reset(): void {
  draft.value = [...props.order]
}
onBeforeUnmount(() => {
  if (dragFeedbackTimer) clearTimeout(dragFeedbackTimer)
})
defineExpose({ reset, dirty, draft })
</script>

<template>
  <div class="oe" :class="{ compact }">
    <p v-if="draft.length && !locked" class="drag-hint"><GripVertical /> <span>按住左侧手柄拖动排序</span><span class="drag-hint-sep">·</span><span>保存后才会生效</span></p>
    <p v-if="!draft.length" class="empty faint">{{ emptyText }}</p>
    <ol v-else class="list" data-drag-grid>
      <li v-for="(key, i) in draft" :key="key" class="item" :class="{ dragging: drag.dragging.value === key, 'drag-target': dragTarget === key, moved: moved.has(key), 'drop-feedback': dragFeedback === key }" :data-drag-id="locked ? undefined : key" @pointermove="markDragTarget(key)">
        <button type="button" class="grip" aria-label="拖动排序" title="按住拖动排序" :disabled="locked" @pointerdown="!locked && drag.start($event, key)"><GripVertical /></button>
        <span class="rank mono">{{ i + 1 }}</span>
        <ProviderIcon :provider="channelProvider(key)" :size="20" />
        <Badge v-if="key.startsWith('api:')" class="type" tone="teal">API</Badge>
        <button type="button" class="name truncate" :title="key" @click="openChannel(key)">{{ channelLabel(key) }}</button>
        <Badge :tone="channelState(key, model).tone" dot class="st" :title="channelState(key, model).title">{{ channelState(key, model).label }}</Badge>
        <span v-if="dragFeedback === key" class="drop-feedback-label" role="status">已调整位置</span>
        <span class="mv">
          <button type="button" title="置顶" aria-label="将此渠道移到顶部" :disabled="locked || i === 0" @click="move(i, 0)"><ArrowUpToLine /></button>
          <button type="button" title="上移" aria-label="将此渠道上移" :disabled="locked || i === 0" @click="move(i, i - 1)"><ArrowUp /></button>
          <button type="button" title="下移" aria-label="将此渠道下移" :disabled="locked || i === draft.length - 1" @click="move(i, i + 1)"><ArrowDown /></button>
          <button type="button" title="置底" aria-label="将此渠道移到底部" :disabled="locked || i === draft.length - 1" @click="move(i, draft.length - 1)"><ArrowDownToLine /></button>
        </span>
      </li>
    </ol>
    <Transition name="bar">
      <footer v-if="dirty && !hideFooter" class="foot">
        <span class="note">{{ locked && !saving ? '保留了未保存的调整' : '顺序已调整，保存后生效' }}</span>
        <Btn variant="ghost" size="sm" :disabled="locked" @click="reset"><RotateCcw /> 还原</Btn>
        <Btn variant="primary" size="sm" :loading="saving" :disabled="locked" @click="emit('save', [...draft])"><Save /> {{ model ? '保存此模型专属顺序' : '保存统一渠道顺序' }}</Btn>
      </footer>
    </Transition>
  </div>
</template>

<style scoped>
.oe {
  container-type: inline-size;
  display: flex;
  flex-direction: column;
  gap: 10px;
  min-width: 0;
}
.drag-hint {
  display: flex;
  flex-wrap: wrap;
  max-width: 100%;
  align-items: center;
  gap: 6px;
  width: fit-content;
  margin: 0;
  padding: 6px 10px;
  border: 1px solid color-mix(in srgb, var(--accent) 24%, var(--hairline));
  border-radius: 999px;
  color: var(--text-2);
  background: color-mix(in srgb, var(--accent) 9%, var(--glass-bg));
  box-shadow: inset 0 1px 0 color-mix(in srgb, var(--rome-glass-highlight) 55%, transparent);
  font-size: 11px;
  line-height: 1.2;
}
.drag-hint svg {
  width: 13px;
  height: 13px;
  color: var(--accent);
}
.drag-hint-sep {
  color: var(--text-2);
}
.empty {
  font-size: 12.5px;
  padding: 8px 0;
}
.list {
  list-style: none;
  margin: 0;
  padding: 0;
  display: flex;
  flex-direction: column;
}
.item {
  position: relative;
  display: flex;
  align-items: center;
  gap: 8px;
  min-height: 50px;
  padding: 6px 8px 6px 6px;
  border-bottom: 0.5px solid var(--hairline);
  border-radius: 20px;
  transition: background 0.18s var(--ease-out), box-shadow 0.18s var(--ease-out), transform 0.18s var(--ease-out);
}
.item.dragging::after {
  content: '';
  position: absolute;
  left: 8px;
  right: 8px;
  bottom: -2px;
  height: 3px;
  border-radius: 999px;
  background: var(--accent);
  box-shadow: 0 0 12px color-mix(in srgb, var(--accent) 64%, transparent);
  pointer-events: none;
}
.item.drag-target::before {
  content: '';
  position: absolute;
  left: 8px;
  right: 8px;
  top: -2px;
  height: 3px;
  border-radius: 999px;
  background: var(--accent);
  box-shadow: 0 0 12px color-mix(in srgb, var(--accent) 64%, transparent);
  pointer-events: none;
}
.item:last-child {
  border-bottom-color: transparent;
}
.item:hover {
  background: color-mix(in srgb, var(--accent) 5%, var(--fill-3));
}
.item.dragging {
  opacity: 0.72;
  background: color-mix(in srgb, var(--accent) 13%, var(--surface-raised));
  box-shadow: 0 12px 28px -16px color-mix(in srgb, var(--accent) 55%, transparent), inset 0 0 0 1px color-mix(in srgb, var(--accent) 35%, transparent);
  transform: scale(1.01);
  z-index: 1;
}
.item.moved .rank {
  color: var(--text);
  background: var(--accent-soft);
}
.item.drop-feedback {
  background: color-mix(in srgb, var(--accent) 14%, var(--surface-raised));
  box-shadow: inset 0 0 0 1px color-mix(in srgb, var(--accent) 48%, transparent), 0 0 18px color-mix(in srgb, var(--accent) 22%, transparent);
}
.drop-feedback-label {
  flex-shrink: 0;
  color: var(--accent);
  font-size: 11px;
  font-weight: 650;
  white-space: nowrap;
  animation: drop-feedback-in 0.18s var(--ease-out);
}
@keyframes drop-feedback-in {
  from { opacity: 0; transform: translateY(2px); }
  to { opacity: 1; transform: translateY(0); }
}
.grip {
  display: grid;
  place-items: center;
  width: 22px;
  height: 28px;
  flex-shrink: 0;
  color: var(--text-3);
  cursor: grab;
  /* The browser must not take a touch on the grip as a scroll. */
  touch-action: none;
}
.grip:disabled {
  cursor: default;
  touch-action: auto;
  opacity: 0.3;
}
.grip:hover:not(:disabled) {
  color: var(--accent);
}
.grip:focus-visible,
.name:focus-visible,
.mv button:focus-visible {
  outline: 2px solid var(--accent);
  outline-offset: 2px;
}
.grip svg {
  width: 14px;
  height: 14px;
}
.rank {
  min-width: 26px;
  height: 24px;
  padding: 0 4px;
  display: grid;
  place-items: center;
  border-radius: 8px;
  font-size: 11px;
  color: var(--text-2);
  background: var(--fill-2);
  flex-shrink: 0;
}
.type {
  flex-shrink: 0;
}
.name {
  flex: 1;
  min-width: 0;
  font-size: 12.5px;
  text-align: left;
}
.name:hover {
  color: var(--accent);
  text-decoration: underline;
}
.st {
  flex-shrink: 0;
}
.mv {
  display: flex;
  gap: 2px;
  flex-shrink: 0;
}
.mv button {
  width: 28px;
  height: 28px;
  display: grid;
  place-items: center;
  border-radius: 6px;
  color: var(--text-2);
}
.mv button:hover:not(:disabled) {
  background: var(--fill-2);
  color: var(--accent);
}
.mv button:disabled {
  opacity: 0.3;
}
.mv svg {
  width: 14px;
  height: 14px;
}
.foot {
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  justify-content: flex-end;
  gap: 8px;
  padding: 8px 10px;
  border-radius: 14px;
  border: 0.5px solid color-mix(in srgb, var(--accent) 18%, var(--hairline));
  background: color-mix(in srgb, var(--accent) 9%, var(--surface));
}
.note {
  flex: 1;
  font-size: 12px;
  color: var(--text-2);
}
.bar-enter-active,
.bar-leave-active {
  transition: opacity 0.18s;
}
.bar-enter-from,
.bar-leave-to {
  opacity: 0;
}
@container (max-width: 520px) {
  .mv button:nth-child(1),
  .mv button:nth-child(4) {
    display: none;
  }
  .type {
    display: none;
  }
}
@container (max-width: 400px) {
  .item {
    display: grid;
    grid-template-columns: 22px auto 20px minmax(0, 1fr) auto;
    gap: 4px 6px;
    padding-inline: 0;
  }
  .grip,
  .mv {
    grid-row: 1 / 3;
  }
  .mv {
    grid-column: 5;
  }
  .name {
    grid-column: 4;
  }
  .st {
    grid-column: 2 / 5;
    justify-self: start;
  }
  .note {
    flex-basis: 100%;
  }
}
@media (max-width: 767px) {
  .type,
  .mv button:nth-child(1),
  .mv button:nth-child(4) {
    display: none;
  }
  .mv button {
    width: 32px;
    height: 32px;
  }
}
@media (prefers-reduced-transparency: reduce) {
  .item.dragging {
    background: var(--surface-raised);
  }
  .drag-hint,
  .foot {
    background: var(--surface-raised);
  }
}
</style>
