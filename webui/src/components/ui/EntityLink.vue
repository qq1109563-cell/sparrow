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
  <button type="button" class="lnk truncate" :class="{ mono: kind === 'model' }" :title="id" @click.stop="open">{{ text }}</button>
</template>

<style scoped>
.lnk {
  display: inline-flex;
  align-items: center;
  min-height: 25px;
  padding: 3px 9px;
  max-width: 100%;
  min-width: 0;
  border: 0.5px solid transparent;
  border-radius: 999px;
  background: var(--accent-soft);
  color: var(--accent);
  text-align: left;
  transition: background 0.2s var(--ease-out), border-color 0.2s var(--ease-out), color 0.2s var(--ease-out), transform 0.18s var(--ease-spring);
}
.lnk:hover {
  border-color: var(--accent-line);
  background: var(--selection);
}
.lnk:active {
  transform: scale(0.96);
}
@media (prefers-reduced-motion: reduce) {
  .lnk { transition: none; }
}
</style>
