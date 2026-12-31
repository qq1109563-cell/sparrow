<script setup lang="ts">
import { computed } from 'vue'
import { GripVertical } from '@lucide/vue'
import { integer } from '@/utils/format'
import Badge from '@/components/ui/Badge.vue'
import StatusDot from '@/components/ui/StatusDot.vue'
import StatsLines from '@/pages/channels/StatsLines.vue'
import { toUsage } from '@/pages/channels/meta'
import KeySecret from './KeySecret.vue'
import { keySecret, limitBrief, protectionInfo, type ApiKey } from './meta'

const props = defineProps<{
  k: ApiKey
  live?: { inFlight: number; waiting: number } | null
  history?: number | null
  selected?: boolean
  dragging?: boolean
  draggable?: boolean
}>()
const emit = defineEmits<{ open: []; dragstart: [e: PointerEvent] }>()

const inFlight = computed(() => props.live?.inFlight ?? props.k.limiter.inFlight)
const waiting = computed(() => props.live?.waiting ?? props.k.limiter.waiting)
const protection = computed(() => protectionInfo(props.k))
const status = computed(() => {
  if (protection.value) return protection.value
  if (!props.k.enabled) return { text: '手动停用', tone: 'red' as const }
  if (inFlight.value || waiting.value) return { text: '使用中', tone: 'blue' as const }
  if (props.k.monthStats.total) return { text: '活跃', tone: 'green' as const }
  return { text: '闲置', tone: 'gray' as const }
})
const perms = computed(() => {
  const out: { text: string; tone: 'neutral' | 'blue' | 'teal' | 'orange' }[] = [
    { text: props.k.allowedModels.length ? `${props.k.allowedModels.length} 个模型` : '全部模型', tone: props.k.allowedModels.length ? 'blue' : 'neutral' },
  ]
  if ((props.k.allowedChannels || []).length) out.push({ text: props.k.channelBindingEnabled ? `绑定 ${props.k.allowedChannels!.length} 个渠道` : '渠道绑定已关闭', tone: props.k.channelBindingEnabled ? 'orange' : 'neutral' })
  if (props.k.allowImages) out.push({ text: '图片', tone: 'blue' })
  if (props.k.allowVideos) out.push({ text: '视频', tone: 'blue' })
  if (props.k.allowMcp) out.push({ text: 'MCP', tone: 'teal' })
  return out
})
const usage = computed(() => toUsage(props.k.monthStats))
</script>

<template>
  <div
    class="kc"
    :class="{ selected, off: !k.enabled, dragging }"
    role="button"
    tabindex="0"
    :data-drag-id="k.keyId"
    @click="emit('open')"
    @keydown.enter.prevent="emit('open')"
    @keydown.space.prevent="emit('open')"
  >
    <div class="head">
      <StatusDot :tone="status.tone" :pulse="status.tone === 'blue'" />
      <span class="name mono truncate">{{ k.name }}</span>
      <span class="st" :class="`t-${status.tone}`">{{ status.text }}</span>
      <button
        type="button"
        class="handle"
        :class="{ disabled: !draggable }"
        :aria-disabled="!draggable"
        :title="draggable ? '拖动调整顺序' : '清除搜索和筛选后可以拖动排序'"
        :aria-label="draggable ? `拖动 ${k.name} 调整顺序` : '当前筛选条件下无法拖动排序'"
        @click.stop
        @keydown.stop
        @pointerdown="draggable && emit('dragstart', $event)"
      >
        <GripVertical />
      </button>
    </div>

    <KeySecret :secret="keySecret(k)" :masked="k.maskedHint" />

    <p v-if="protection" class="limit protection">{{ protection.summary }}</p>

    <div class="perms" aria-label="权限摘要">
      <Badge v-for="p in perms" :key="p.text" :tone="p.tone">{{ p.text }}</Badge>
    </div>

    <div class="scan">
      <p class="limit">
        <span class="lbl">限流</span>
        <span class="num" :class="{ 'c-orange': waiting }">{{ limitBrief(k.limiter, live) }}</span>
      </p>
      <p class="live"><span class="live-dot" :class="{ busy: inFlight || waiting }" />{{ inFlight ? `${inFlight} 在途` : '无在途' }}<template v-if="waiting"> · {{ waiting }} 排队</template></p>
    </div>

    <section class="block">
      <StatsLines :usage="usage" dense>
        <template #empty>
          闲置<template v-if="history != null">（历史 {{ integer(history) }} 次）</template>
        </template>
      </StatsLines>
    </section>
  </div>
</template>

<style scoped>
.kc {
  display: flex;
  flex-direction: column;
  gap: 11px;
  height: 100%;
  min-width: 0;
  padding: 16px 16px 15px 18px;
  border-radius: 18px;
  background: linear-gradient(145deg, color-mix(in srgb, var(--surface) 93%, var(--accent-soft)), var(--surface));
  box-shadow: var(--shadow-sm), inset 0 1px 0 color-mix(in srgb, var(--text-inverse) 42%, transparent), inset 0 0 0 0.5px var(--border);
  cursor: pointer;
  transition: background 0.2s ease, box-shadow 0.2s ease, opacity 0.15s, transform 0.2s var(--ease-out);
}
.kc:focus-visible {
  outline: 2px solid color-mix(in srgb, var(--accent) 78%, white);
  outline-offset: 3px;
}
.kc:hover {
  background: linear-gradient(145deg, color-mix(in srgb, var(--surface-hover) 92%, var(--accent-soft)), var(--surface-hover));
  box-shadow: var(--shadow-md), inset 0 1px 0 color-mix(in srgb, var(--text-inverse) 46%, transparent), inset 0 0 0 0.5px var(--accent-line);
}
.kc.selected {
  box-shadow: 0 10px 28px color-mix(in srgb, var(--accent) 13%, transparent), inset 0 1px 0 color-mix(in srgb, var(--text-inverse) 46%, transparent), inset 0 0 0 1.5px var(--accent);
}
.kc.dragging {
  opacity: 0.75;
  transform: scale(0.985);
  box-shadow: var(--shadow-md), inset 0 0 0 1.5px var(--accent);
}
.kc.off .name {
  color: var(--text-2);
}
.head {
  display: flex;
  align-items: center;
  gap: 8px;
  min-width: 0;
}
.name {
  flex: 1;
  min-width: 0;
  font-size: 14.5px;
  font-weight: 650;
}
.st {
  flex-shrink: 0;
  font-size: 12px;
  font-weight: 600;
}
.t-green { color: var(--green); }
.t-blue { color: var(--blue); }
.t-red { color: var(--red); }
.t-orange { color: var(--text-orange); }
.t-gray { color: var(--text-3); }
.handle {
  display: grid;
  place-items: center;
  width: 30px;
  height: 32px;
  margin: -4px -6px -4px 0;
  border-radius: 7px;
  color: var(--text-3);
  cursor: grab;
  touch-action: none;
  flex-shrink: 0;
}
.handle:hover:not(.disabled) {
  background: var(--fill-2);
  color: var(--text);
}
.handle.disabled {
  cursor: not-allowed;
  opacity: 0.35;
}
.handle svg {
  width: 16px;
  height: 16px;
}
.perms {
  display: flex;
  flex-wrap: wrap;
  gap: 4px;
}
.kc :deep(.badge) {
  border-radius: 999px;
  padding-inline: 9px;
}
.limit {
  display: flex;
  gap: 8px;
  font-size: 12px;
  min-width: 0;
}
.scan {
  display: flex;
  flex-direction: column;
  gap: 5px;
}
.scan .limit {
  margin: 0;
}
.live {
  display: flex;
  align-items: center;
  gap: 6px;
  margin: 0 9px;
  font-size: 11px;
  color: var(--text-3);
}
.live-dot {
  width: 6px;
  height: 6px;
  border-radius: 50%;
  background: var(--text-3);
}
.live-dot.busy {
  background: var(--accent);
  box-shadow: 0 0 0 3px color-mix(in srgb, var(--accent) 14%, transparent);
}
.limit .num {
  min-width: 0;
  overflow-wrap: anywhere;
}
.protection {
  overflow-wrap: anywhere;
  color: var(--text-2);
}
.lbl {
  width: 40px;
  flex-shrink: 0;
  font-size: 11px;
  color: var(--text-3);
}
.block {
  margin-top: auto;
  border-top: 0.5px solid var(--hairline);
  padding-top: 11px;
}

/* Rome key-card treatment: warm glass, accent text, and unmistakable state chips. */
.kc {
  background: linear-gradient(145deg, color-mix(in srgb, var(--rome-glass) 88%, var(--accent-soft)), color-mix(in srgb, var(--surface) 92%, var(--accent-soft)));
  border: 1px solid color-mix(in srgb, var(--rome-glass-border) 82%, var(--accent-line));
  box-shadow: inset 0 1px 0 var(--rome-glass-highlight), 0 14px 34px -24px color-mix(in srgb, var(--accent) 42%, transparent);
}
.kc:hover {
  background: linear-gradient(145deg, color-mix(in srgb, var(--surface-hover) 82%, var(--accent-soft)), var(--surface-hover));
  box-shadow: inset 0 1px 0 var(--rome-glass-highlight), 0 18px 36px -22px color-mix(in srgb, var(--accent) 48%, transparent);
}
.kc.selected, .kc.dragging {
  border-color: var(--accent);
  box-shadow: inset 0 1px 0 var(--rome-glass-highlight), 0 16px 34px -20px color-mix(in srgb, var(--accent) 54%, transparent);
}
.kc .t-blue { color: var(--accent); }
.kc .t-orange { color: var(--text-orange); }
.kc :deep(.badge.t-blue) {
  color: var(--accent);
  background: color-mix(in srgb, var(--accent) 16%, transparent);
  border-color: color-mix(in srgb, var(--accent) 34%, transparent);
}
.kc :deep(.badge.t-orange), .kc :deep(.badge.t-red) { font-weight: 650; }
.limit {
  padding: 7px 9px;
  border-radius: 11px;
  background: color-mix(in srgb, var(--surface-sunken) 76%, var(--accent-soft));
}
.protection {
  color: var(--text-red);
  background: color-mix(in srgb, var(--red) 11%, var(--surface));
  box-shadow: inset 0 0 0 1px color-mix(in srgb, var(--red) 22%, transparent);
}
</style>
