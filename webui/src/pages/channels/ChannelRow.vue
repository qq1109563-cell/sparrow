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
</script>

<template>
  <div class="crow" :class="{ selected, off: !channel.enabled, dragging }" :data-drag-id="channel.id" @click="emit('open')">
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
  background: var(--surface-solid);
  border: 1px solid var(--border);
  border-radius: 20px;
  box-shadow: 0 1px 2px rgb(15 23 42 / 5%);
  cursor: pointer;
  transition: border-color 0.12s ease, background-color 0.12s ease;
  overflow: hidden;
}
.crow:hover {
  border-color: var(--accent);
  background-color: var(--surface-hover);
  box-shadow: 0 2px 6px rgb(15 23 42 / 6%);
}
.crow.selected {
  border-color: var(--accent);
  background-color: color-mix(in srgb, var(--accent-soft) 35%, var(--surface-solid));
  box-shadow: 0 2px 6px rgb(15 23 42 / 6%);
}
.crow.dragging {
  opacity: 0.75;
  border-style: dashed;
  border-color: var(--accent);
  background-color: color-mix(in srgb, var(--accent-soft) 35%, var(--surface-solid));
  box-shadow: 0 2px 6px rgb(15 23 42 / 6%);
  cursor: grabbing;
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
}
</style>
