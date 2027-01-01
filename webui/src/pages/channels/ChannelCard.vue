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
  padding: 16px 18px;
  text-align: left;
  border-radius: 20px;
  background: linear-gradient(145deg, var(--surface-raised), color-mix(in srgb, var(--glass-bg) 94%, var(--accent-soft)));
  border: 1px solid var(--glass-border);
  box-shadow: var(--glass-specular), var(--card-highlight), var(--shadow-sm);
  backdrop-filter: var(--glass-blur);
  -webkit-backdrop-filter: var(--glass-blur);
  cursor: pointer;
  transition: background 0.2s var(--ease-out), box-shadow 0.2s var(--ease-out), opacity 0.2s var(--ease-out), transform 0.2s var(--ease-spring);
  overflow: hidden;
}
:global(:root[data-theme='light'][data-palette='snow']) .cc {
  border-color: var(--border-strong);
}
.cc::before {
  content: '';
  position: absolute;
  inset: 0 12% auto 12%;
  height: 1px;
  border-radius: 999px;
  background: linear-gradient(90deg, transparent, color-mix(in srgb, white 82%, var(--accent) 18%), transparent);
  opacity: 0.9;
  pointer-events: none;
}
.cc::after {
  content: '';
  position: absolute;
  z-index: -1;
  width: 140px;
  height: 140px;
  top: -82px;
  right: -45px;
  border-radius: 50%;
  background: color-mix(in srgb, var(--accent) 9%, transparent);
  filter: blur(3px);
  pointer-events: none;
}
.cc:hover {
  background: linear-gradient(145deg, var(--surface-hover), color-mix(in srgb, var(--glass-bg-strong) 92%, var(--accent-soft)));
  transform: translateY(-2px);
  box-shadow: var(--glass-specular), var(--shadow-md), 0 10px 26px -18px color-mix(in srgb, var(--accent) 52%, transparent), inset 0 0 0 0.5px color-mix(in srgb, var(--accent) 34%, var(--border-strong));
}
.cc.selected {
  background: color-mix(in srgb, var(--accent-soft) 36%, var(--surface));
  box-shadow: var(--glass-specular), var(--shadow-sm), inset 0 0 0 1.5px color-mix(in srgb, var(--accent) 65%, transparent);
}
.cc.dragging {
  opacity: 0.88;
  transform: scale(0.975) rotate(-0.35deg);
  border-color: color-mix(in srgb, var(--accent) 72%, var(--glass-border));
  background: color-mix(in srgb, var(--accent-soft) 55%, var(--glass-bg-strong));
  box-shadow: var(--shadow-lg), 0 0 0 4px color-mix(in srgb, var(--accent) 12%, transparent), inset 0 0 0 2px var(--accent);
  cursor: grabbing;
}
.cc.dragging::before {
  background: linear-gradient(90deg, transparent, var(--accent), transparent);
  opacity: 1;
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
  font-size: 14.5px;
  font-weight: 650;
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
  height: 32px;
  margin-right: -4px;
  border-radius: 7px;
  color: var(--text-3);
  cursor: grab;
  touch-action: none;
  flex-shrink: 0;
}
.handle:hover:not(.disabled) {
  background: var(--accent-soft);
  color: color-mix(in srgb, var(--text) 78%, var(--accent) 22%);
  box-shadow: inset 0 0 0 1px color-mix(in srgb, var(--accent) 34%, transparent);
}
.cc:focus-visible {
  outline: 3px solid color-mix(in srgb, var(--accent) 42%, transparent);
  outline-offset: 3px;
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
  .cc {
    transition: none;
  }
  .cc:hover,
  .cc.dragging {
    transform: none;
  }
}
</style>
