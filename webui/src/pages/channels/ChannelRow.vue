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
const emit = defineEmits<{ open: []; dragstart: [e: PointerEvent]; toggle: [on: boolean]; reorder: [delta: -1 | 1] }>()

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
  <div class="crow" :class="{ selected, off: !channel.enabled, dragging }" role="button" tabindex="0" aria-keyshortcuts="Alt+ArrowUp Alt+ArrowDown" :data-drag-id="channel.id" @click="emit('open')" @keydown.enter.self="emit('open')" @keydown.space.self.prevent="emit('open')" @keydown="onKeydown">
    <button
      type="button"
      class="grip"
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

    <div class="c-who">
      <ProviderIcon :provider="provider" :size="38" :state="!channel.enabled ? 'disabled' : tone === 'red' ? 'error' : 'idle'" />
      <div class="who">
        <p class="name truncate">{{ channel.name }}</p>
        <p class="sub truncate">{{ providerName || '自定义地址' }}</p>
      </div>
    </div>

    <span class="model-count"><span class="num">{{ channel.modelCount }}</span> 个模型</span>
    <span class="health" :class="tone">
      <StatusDot :tone="dotTone(tone)" />{{ healthLabel(channel.health, channel.enabled) }}
    </span>
    <div class="c-act" @click.stop @keydown.stop>
      <Switch :model-value="channel.enabled" :loading="busy" :label="'启用渠道 ' + channel.name" @update:model-value="emit('toggle', $event)" />
    </div>
  </div>
</template>

<style scoped>
.crow {
  display: grid;
  grid-template-columns: var(--cols);
  align-items: center;
  column-gap: 14px;
  position: relative;
  isolation: isolate;
  padding: 16px 18px 16px 12px;
  background: linear-gradient(145deg, var(--surface-raised), color-mix(in srgb, var(--glass-bg) 94%, var(--accent-soft)));
  border: 1px solid var(--glass-border);
  border-radius: 20px;
  box-shadow: var(--glass-specular), var(--card-highlight), var(--shadow-sm);
  backdrop-filter: var(--glass-blur);
  -webkit-backdrop-filter: var(--glass-blur);
  cursor: pointer;
  transition: border-color 0.2s var(--ease-out), box-shadow 0.2s var(--ease-out), background 0.2s var(--ease-out), transform 0.2s var(--ease-spring);
  overflow: hidden;
}
.crow::before {
  content: '';
  position: absolute;
  inset: 0 10% auto 10%;
  height: 1px;
  border-radius: 999px;
  background: linear-gradient(90deg, transparent, color-mix(in srgb, white 84%, var(--accent) 16%), transparent);
  pointer-events: none;
}
.crow:hover {
  transform: translateY(-1px);
  background: linear-gradient(145deg, var(--surface-hover), color-mix(in srgb, var(--glass-bg-strong) 92%, var(--accent-soft)));
  box-shadow: var(--glass-specular), var(--shadow-md), 0 10px 26px -18px color-mix(in srgb, var(--accent) 52%, transparent), inset 0 0 0 0.5px color-mix(in srgb, var(--accent) 34%, var(--border-strong));
}
.crow.selected {
  border-color: color-mix(in srgb, var(--accent) 68%, transparent);
  background: color-mix(in srgb, var(--accent-soft) 36%, var(--surface));
  box-shadow: var(--glass-specular), var(--shadow-sm), inset 0 0 0 1px color-mix(in srgb, var(--accent) 45%, transparent);
}
.crow.dragging {
  opacity: 0.88;
  transform: scale(0.985) rotate(-0.2deg);
  border-color: color-mix(in srgb, var(--accent) 72%, var(--glass-border));
  background: color-mix(in srgb, var(--accent-soft) 55%, var(--glass-bg-strong));
  box-shadow: var(--shadow-lg), 0 0 0 4px color-mix(in srgb, var(--accent) 12%, transparent), inset 0 0 0 2px var(--accent);
  cursor: grabbing;
}
.crow.dragging::before {
  background: linear-gradient(90deg, transparent, var(--accent), transparent);
}
.crow.off .name { color: var(--text-2); }
.crow > * {
  min-width: 0;
}
.grip {
  display: grid;
  place-items: center;
  width: 28px;
  height: 34px;
  border-radius: var(--radius-xs);
  color: var(--text-3);
  cursor: grab;
  touch-action: none;
}
.grip.disabled {
  opacity: 0.35;
  cursor: not-allowed;
}
.grip:hover:not(.disabled) {
  color: var(--text);
  background: var(--accent-soft);
  box-shadow: inset 0 0 0 1px color-mix(in srgb, var(--accent) 34%, transparent);
}
.grip svg {
  width: 15px;
  height: 15px;
}
@media (pointer: coarse), (max-width: 768px) {
  .grip {
    width: 40px;
    min-width: 40px;
    height: 40px;
    min-height: 40px;
  }
}
.c-who {
  display: flex;
  align-items: center;
  gap: 10px;
}
.who {
  min-width: 0;
}
.name {
  font-size: 13.5px;
  font-weight: 650;
  color: var(--text);
}
.sub {
  font-size: 12px;
  color: var(--text-2);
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
  padding: 3px 8px;
  border-radius: var(--radius-pill);
  font-weight: 650;
  color: var(--text-orange);
  background: color-mix(in srgb, var(--orange) 8%, var(--surface-solid));
}
.health.red {
  color: var(--text-red);
  background: color-mix(in srgb, var(--red) 8%, var(--surface-solid));
}
.c-act {
  display: flex;
  justify-content: flex-end;
}
.crow:focus-visible {
  outline: 2px solid var(--focus-ring);
  outline-offset: 2px;
}
@container (max-width: 560px) {
  .crow {
    grid-template-columns: 40px auto minmax(0, 1fr) 48px;
    gap: 6px 10px;
    padding: 12px 12px 12px 4px;
  }
  .grip { grid-row: 1 / 3; }
  .c-who { grid-column: 2 / 4; }
  .c-act { grid-area: 1 / 4 / 3; }
}
@media (prefers-reduced-motion: reduce) {
  .crow {
    transition: none;
  }
  .crow:hover,
  .crow.dragging {
    transform: none;
  }
}
</style>
