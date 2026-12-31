<script setup lang="ts">
import { computed } from 'vue'
import { openChannel, openModel } from '@/links'
import { channelName } from '@/stores/catalog'

// Clickable channel / model reference (opens the shared inspector).
const props = defineProps<{ kind: 'channel' | 'model'; id: string; label?: string }>()
const text = computed(() => props.label || (props.kind === 'channel' ? channelName(props.id) : props.id))

function open(): void {
  if (props.kind === 'channel') openChannel(props.id)
  else openModel(props.id)
}
</script>

<template>
  <button type="button" class="lnk truncate" :class="{ mono: kind === 'model' }" :title="text" :aria-label="`${kind === 'channel' ? '打开渠道' : '打开模型'}：${text}`" @click.stop="open">{{ text }}</button>
</template>

<style scoped>
.lnk {
  display: inline-flex;
  align-items: center;
  min-height: 25px;
  padding: 3px 9px;
  max-width: 100%;
  min-width: 0;
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
  border: 1px solid transparent;
  border-radius: 999px;
  background: color-mix(in srgb, var(--rome-primary-solid) 16%, var(--rome-glass));
  color: var(--accent);
  text-align: left;
  transition: background 0.2s var(--ease-out), border-color 0.2s var(--ease-out), color 0.2s var(--ease-out), transform 0.18s var(--ease-spring);
}
.lnk:hover {
  border-color: var(--rome-glass-highlight);
  background: color-mix(in srgb, var(--rome-primary-solid) 24%, var(--rome-glass));
}
.lnk:active {
  transform: scale(0.96);
}
.lnk:focus-visible {
  outline: 2px solid var(--accent-line);
  outline-offset: 2px;
}
@media (prefers-reduced-motion: reduce) {
  .lnk { transition: none; }
}
</style>
