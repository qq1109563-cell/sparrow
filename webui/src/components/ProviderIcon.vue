<script setup lang="ts">
import { computed, ref, watch } from 'vue'
import { providerAvatar, providerTile } from '@/utils/providers'

export type AvatarState = 'idle' | 'disabled' | 'error' | 'busy'

const props = withDefaults(
  defineProps<{
    provider?: string | null
    size?: number
    title?: string
    state?: AvatarState
  }>(),
  {
    provider: '',
    size: 28,
    title: undefined,
    state: 'idle',
  },
)

const failed = ref(false)
watch(
  () => props.provider,
  () => (failed.value = false),
)

const avatar = computed(() => (failed.value ? { url: '', kind: 'glyph' as const } : providerAvatar(props.provider)))
const tile = computed(() => providerTile(props.provider))

function relativeLuminance(hex: string): number | null {
  const match = hex.trim().match(/^#([0-9a-f]{3}|[0-9a-f]{6})$/i)
  if (!match) return null
  const raw = match[1].length === 3 ? match[1].split('').map((part) => part + part).join('') : match[1]
  const channels = [0, 2, 4].map((offset) => Number.parseInt(raw.slice(offset, offset + 2), 16) / 255)
  const linear = channels.map((channel) => (channel <= 0.03928 ? channel / 12.92 : ((channel + 0.055) / 1.055) ** 2.4))
  return 0.2126 * linear[0] + 0.7152 * linear[1] + 0.0722 * linear[2]
}

function contrastRatio(foreground: number, background: number): number {
  const lighter = Math.max(foreground, background)
  const darker = Math.min(foreground, background)
  return (lighter + 0.05) / (darker + 0.05)
}

function foregroundFor(tileColor: string): string {
  const background = relativeLuminance(tileColor)
  if (background === null) return '#fff'
  const white = 1
  const dark = 0
  return contrastRatio(white, background) >= contrastRatio(dark, background) ? '#fff' : '#000'
}

const foreground = computed(() => foregroundFor(tile.value.color))
</script>

<template>
  <span
    class="pi"
    :class="[`k-${avatar.kind}`, { img: Boolean(avatar.url), failed }]"
    :data-state="state"
    :style="{ '--s': size + 'px', '--c': tile.color, '--fg': foreground }"
    :title="title ?? tile.label"
    role="img"
    :aria-label="title ?? tile.label"
  >
    <img v-if="avatar.url" :src="avatar.url" alt="" decoding="async" draggable="false" @error="failed = true" />
    <template v-else>{{ tile.glyph }}</template>
  </span>
</template>

<style scoped>
.pi {
  position: relative;
  flex-shrink: 0;
  display: inline-grid;
  place-items: center;
  width: var(--s);
  height: var(--s);
  overflow: hidden;
  border: 1px solid color-mix(in srgb, var(--rome-glass-border) 55%, var(--c));
  border-radius: 50%;
  background: linear-gradient(145deg, color-mix(in srgb, var(--surface-solid) 16%, var(--c)), var(--c));
  color: var(--fg, #fff);
  font-size: calc(var(--s) * 0.44);
  font-weight: 650;
  line-height: 1;
  user-select: none;
  box-shadow: inset 0 1px 0 color-mix(in srgb, var(--rome-glass-highlight) 60%, transparent), 0 2px 7px color-mix(in srgb, var(--c) 24%, transparent);
  transition: transform 0.2s var(--ease-spring), filter 0.2s ease, border-color 0.2s ease, box-shadow 0.2s ease;
}
.pi::after {
  position: absolute;
  right: -1px;
  bottom: -1px;
  width: max(5px, calc(var(--s) * 0.2));
  height: max(5px, calc(var(--s) * 0.2));
  content: '';
  border: 1.5px solid var(--surface-solid);
  border-radius: 50%;
  background: var(--state-color, transparent);
  box-shadow: 0 1px 4px var(--accent-glow, color-mix(in srgb, var(--accent) 28%, transparent));
  opacity: 0;
  transform: scale(0.65);
  transition: opacity 0.2s ease, transform 0.2s ease;
}
.pi.k-rome {
  padding: 0;
  border-color: color-mix(in srgb, var(--accent-line) 38%, var(--rome-glass-border));
  background: color-mix(in srgb, var(--accent-soft) 24%, var(--surface-solid));
  box-shadow: inset 0 1px 0 var(--rome-glass-highlight), 0 3px 10px -4px var(--accent-glow, color-mix(in srgb, var(--accent) 28%, transparent));
}
.pi.k-brand {
  padding: calc(var(--s) * 0.13);
  border-color: color-mix(in srgb, var(--accent-line) 24%, var(--border-strong));
  background: color-mix(in srgb, var(--surface-solid) 92%, var(--accent-soft));
  box-shadow: inset 0 1px 0 var(--rome-glass-highlight), var(--shadow-sm);
}
.pi img {
  width: 100%;
  height: 100%;
  display: block;
}
.pi.k-rome img {
  object-fit: cover;
  object-position: center 20%;
  border-radius: 50%;
}
.pi.k-brand img {
  object-fit: contain;
  border-radius: 26%;
}
.pi[data-state='disabled'] {
  --state-color: var(--text-3);
  filter: grayscale(0.82) opacity(0.68);
  border-color: color-mix(in srgb, var(--text-3) 56%, var(--border-strong));
  box-shadow: inset 0 1px 0 rgb(255 255 255 / 14%), 0 2px 6px var(--accent-glow, color-mix(in srgb, var(--accent) 12%, transparent));
}
.pi[data-state='error'] {
  --state-color: var(--red);
  border-color: color-mix(in srgb, var(--red) 72%, var(--border-strong));
  outline: 2px solid color-mix(in srgb, var(--red) 78%, transparent);
  outline-offset: 1px;
  transform: rotate(-6deg);
  box-shadow: inset 0 1px 0 rgb(255 255 255 / 18%), 0 0 0 3px color-mix(in srgb, var(--red) 13%, transparent), 0 4px 12px color-mix(in srgb, var(--red) 28%, transparent);
}
.pi[data-state='busy'] {
  --state-color: var(--accent);
  border-color: color-mix(in srgb, var(--accent) 70%, var(--border-strong));
  outline: 2px dashed color-mix(in srgb, var(--accent) 82%, transparent);
  outline-offset: 1px;
  animation: rome-avatar-bob 1.4s ease-in-out infinite;
  box-shadow: inset 0 1px 0 rgb(255 255 255 / 18%), 0 0 0 3px color-mix(in srgb, var(--accent) 12%, transparent), 0 4px 12px color-mix(in srgb, var(--accent) 24%, transparent);
}
.pi[data-state='disabled']::after,
.pi[data-state='error']::after,
.pi[data-state='busy']::after {
  opacity: 1;
  transform: scale(1);
}
.pi.failed {
  background: linear-gradient(145deg, color-mix(in srgb, var(--c) 78%, var(--surface-solid)), var(--c));
  animation: pi-fallback-in 0.24s ease-out both;
}
@keyframes pi-fallback-in {
  from { opacity: 0.35; transform: scale(0.92); }
  to { opacity: 1; transform: scale(1); }
}
@keyframes rome-avatar-bob {
  50% {
    transform: translateY(-2.5px);
  }
}
@media (prefers-reduced-motion: reduce) {
  .pi,
  .pi[data-state='busy'],
  .pi::after {
    animation: none;
    transition: none;
  }
}
</style>
