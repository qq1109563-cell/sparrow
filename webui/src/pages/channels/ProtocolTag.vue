<script setup lang="ts">
import { computed } from 'vue'
import ProviderIcon from '@/components/ProviderIcon.vue'
import { protocolInfo } from './meta'

const props = defineProps<{ protocol: string | null | undefined }>()
const info = computed(() => protocolInfo(props.protocol))
</script>

<template>
  <span class="pt" :title="info ? `${info.label} · ${info.path}` : '未知协议'">
    <ProviderIcon v-if="info" :provider="info.family" :size="15" :title="info.label" />
    <span>{{ info?.api || '未知协议' }}</span>
  </span>
</template>

<style scoped>
.pt {
  display: inline-flex;
  align-items: center;
  gap: 6px;
  min-height: 26px;
  padding: 0 9px 0 7px;
  border: 1px solid color-mix(in srgb, var(--rome-primary-solid) 42%, var(--glass-border));
  border-radius: var(--radius-pill);
  background: linear-gradient(180deg, color-mix(in srgb, var(--accent-soft) 78%, white 22%), color-mix(in srgb, var(--accent-soft) 58%, var(--glass-bg)));
  box-shadow: inset 0 1px 0 color-mix(in srgb, white 72%, transparent), 0 3px 10px -8px color-mix(in srgb, var(--rome-primary-solid) 70%, transparent);
  color: color-mix(in srgb, var(--text) 76%, var(--rome-primary-contrast) 24%);
  font-size: 12.5px;
  font-weight: 600;
  white-space: nowrap;
}
.pt :deep(svg) {
  flex: 0 0 auto;
}
</style>
