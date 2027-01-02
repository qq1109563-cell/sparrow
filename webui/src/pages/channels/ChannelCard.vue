<script setup lang="ts">
import { computed } from 'vue'
import { GripVertical } from '@lucide/vue'
import { channelProvider } from '@/utils/providers'
import ProviderIcon from '@/components/ProviderIcon.vue'
import StatusDot from '@/components/ui/StatusDot.vue'
import Switch from '@/components/ui/Switch.vue'
import { dotTone, healthLabel, healthTone, type ChannelListItem } from './meta'

const props = defineProps<{
  channel: ChannelListItem
  providerName?: string
  selected?: boolean
  dragging?: boolean
  draggable?: boolean
  busy?: boolean
}>()
const emit = defineEmits<{ open: []; dragstart: [e: PointerEvent]; reorder: [delta: -1 | 1]; toggle: [on: boolean] }>()

const tone = computed(() => healthTone(props.channel.health, props.channel.enabled))
const provider = computed(() => channelProvider(props.channel.id, props.channel.providerId))
function onKeydown(event: KeyboardEvent): void {
  if (!props.draggable || !event.altKey || !['ArrowUp', 'ArrowDown'].includes(event.key)) return
  event.preventDefault()
  event.stopPropagation()
  emit('reorder', event.key === 'ArrowUp' ? -1 : 1)
}
</script>

<template>
  <div
    class="cc"
    :class="{ selected, off: !channel.enabled, dragging }"
    role="button"
    tabindex="0"
    :aria-keyshortcuts="draggable ? 'Alt+ArrowUp Alt+ArrowDown' : undefined"
    :data-drag-id="channel.id"
    @click="emit('open')"
    @keydown.enter.self="emit('open')"
    @keydown.space.self.prevent="emit('open')"
    @keydown="onKeydown"
  >
    <div class="head">
      <ProviderIcon :provider="provider" :size="38" :state="!channel.enabled ? 'disabled' : tone === 'red' ? 'error' : 'idle'" />
      <div class="titles">
        <p class="name truncate">{{ channel.name }}</p>
        <p class="sub truncate">
          {{ providerName || '自定义地址' }}
        </p>
      </div>
      <button
        type="button"
        class="handle"
        :class="{ disabled: !draggable }"
        :title="draggable ? '拖动调整顺序' : '清除搜索和筛选后可以拖动排序'"
        :disabled="!draggable"
        aria-label="拖动调整顺序"
        @click.stop
        @keydown.stop
        @pointerdown="draggable && emit('dragstart', $event)"
      >
        <GripVertical />
      </button>
    </div>

    <div class="facts">
      <span class="model-count"><span class="num">{{ channel.modelCount }}</span> 个模型</span>
      <div class="c-act" @click.stop @keydown.stop>
        <span class="health" :class="tone">
          <StatusDot :tone="dotTone(tone)" />{{ healthLabel(channel.health, channel.enabled) }}
        </span>
        <Switch :model-value="channel.enabled" :loading="busy" :label="'启用渠道 ' + channel.name" @update:model-value="emit('toggle', $event)" />
      </div>
    </div>
  </div>
</template>

<style scoped>
.cc {
  display: flex;
  flex-direction: column;
  gap: 10px;
  height: 100%;
  min-width: 0;
  position: relative;
  isolation: isolate;
  padding: 15px 18px;
  text-align: left;
  border-radius: 16px;
  background: var(--glass-bg);
  border: 1px solid var(--border);
  box-shadow: var(--glass-specular), var(--shadow-sm);
  backdrop-filter: var(--glass-blur);
  -webkit-backdrop-filter: var(--glass-blur);
  cursor: pointer;
  transition: border-color 0.18s var(--ease-out), background 0.18s var(--ease-out), box-shadow 0.18s var(--ease-out), opacity 0.18s var(--ease-out);
}
:root[data-theme='light'][data-palette='snow'] .cc {
  border-color: color-mix(in srgb, var(--text) 18%, var(--border));
  box-shadow: inset 0 1px 0 rgb(255 255 255 / 96%), 0 1px 0 rgb(15 23 42 / 5%), var(--shadow-sm);
}
.cc:hover {
  border-color: color-mix(in srgb, var(--accent) 42%, var(--border-strong));
  background: color-mix(in srgb, var(--surface-hover) 46%, var(--glass-bg));
  box-shadow: var(--glass-specular), var(--shadow-md);
}
.cc.selected {
  border-color: var(--accent);
  background: color-mix(in srgb, var(--accent-soft) 32%, var(--glass-bg));
  box-shadow: var(--glass-specular), 0 0 0 1px color-mix(in srgb, var(--accent) 32%, transparent), var(--shadow-sm);
}
.cc.dragging {
  opacity: 0.72;
  border-style: dashed;
  border-color: var(--accent);
  background: color-mix(in srgb, var(--accent-soft) 34%, var(--glass-bg-strong));
  box-shadow: var(--shadow-md);
  cursor: grabbing;
}
:root[data-theme='light'][data-palette='snow'] .cc:hover,
:root[data-theme='light'][data-palette='snow'] .cc.selected,
:root[data-theme='light'][data-palette='snow'] .cc:focus-visible {
  border-color: color-mix(in srgb, var(--accent) 58%, var(--text) 18%);
  box-shadow: inset 0 0 0 1px color-mix(in srgb, var(--accent) 22%, transparent), 0 2px 0 rgb(15 23 42 / 6%), var(--shadow-md);
}
.cc.off .name {
  color: var(--text-2);
}
.head {
  display: flex;
  align-items: center;
  gap: 10px;
  min-width: 0;
}
.titles {
  flex: 1;
  min-width: 0;
}
.name {
  font-size: 14px;
  font-weight: 600;
  color: var(--text);
}
.sub {
  font-size: 12px;
  color: var(--text-2);
}
.handle {
  display: grid;
  place-items: center;
  width: 30px;
  height: 30px;
  margin-right: -4px;
  border-radius: 8px;
  color: var(--text-3);
  cursor: grab;
  touch-action: none;
  flex-shrink: 0;
  transition: background 0.16s ease, color 0.16s ease;
}
.handle:hover:not(.disabled) {
  background: var(--fill-2);
  color: var(--text);
}
.cc:focus-visible {
  outline: 2px solid var(--accent);
  outline-offset: 2px;
}
.handle.disabled {
  cursor: not-allowed;
  opacity: 0.35;
}
.dragging .handle {
  cursor: grabbing;
}
.handle svg {
  width: 16px;
  height: 16px;
}
@media (pointer: coarse), (max-width: 768px) {
  .handle {
    width: 40px;
    min-width: 40px;
    height: 40px;
    min-height: 40px;
  }
}
.model-count,
.health {
  font-size: 12.5px;
  color: var(--text-2);
}
.num { font-variant-numeric: tabular-nums; }
.health {
  display: inline-flex;
  align-items: center;
  gap: 6px;
  width: fit-content;
}
.health.orange,
.health.red {
  padding: 2px 8px;
  border-radius: var(--radius-pill);
  font-weight: 600;
  color: var(--text-orange);
  background: color-mix(in srgb, var(--orange) 9%, var(--surface-solid));
}
.health.red {
  color: var(--text-red);
  background: color-mix(in srgb, var(--red) 9%, var(--surface-solid));
}
.c-act { display: flex; align-items: center; justify-content: flex-end; gap: 10px; }
.facts {
  display: flex;
  align-items: center;
  gap: 12px;
  flex-wrap: wrap;
  margin-top: auto;
}
.c-act { margin-left: auto; }
@media (prefers-reduced-motion: reduce) {
  .cc,
  .handle {
    transition: none;
  }
}
</style>
