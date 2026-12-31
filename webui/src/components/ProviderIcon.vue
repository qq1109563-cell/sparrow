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
</script>

<template>
  <span
    class="pi"
    :class="[`k-${avatar.kind}`, { img: Boolean(avatar.url) }]"
    :data-state="state"
    :style="{ '--s': `${size}px`, '--c': tile.color }"
    :title="title ?? tile.label"
    role="img"
    :aria-label="title ?? tile.label"
  >
    <img v-if="avatar.url" :src="avatar.url" alt="" loading="lazy" decoding="async" draggable="false" @error="failed = true" />
    <template v-else>{{ tile.glyph }}</template>
  </span>
</template>

<style scoped>
.pi {
  flex-shrink: 0;
  display: inline-grid;
  place-items: center;
  width: var(--s);
  height: var(--s);
  overflow: hidden;
  border: 1px solid color-mix(in srgb, var(--rome-glass-border) 55%, var(--c));
  border-radius: 50%;
  background: linear-gradient(145deg, color-mix(in srgb, #fff 16%, var(--c)), var(--c));
  color: #fff;
  font-size: calc(var(--s) * 0.44);
  font-weight: 650;
  line-height: 1;
  user-select: none;
  box-shadow: inset 0 1px 0 color-mix(in srgb, var(--rome-glass-highlight) 60%, transparent), 0 2px 7px color-mix(in srgb, var(--c) 24%, transparent);
  transition: transform 0.2s var(--ease-spring), filter 0.2s ease, outline-color 0.2s ease;
}
.pi.k-rome {
  padding: 0;
  border-color: color-mix(in srgb, var(--rome-primary-solid) 38%, var(--rome-glass-border));
  background: color-mix(in srgb, var(--rome-primary-solid) 24%, var(--surface-solid));
  box-shadow: inset 0 1px 0 var(--rome-glass-highlight), 0 3px 10px -4px rgb(82 36 58 / 28%);
}
.pi.k-brand {
  padding: calc(var(--s) * 0.13);
  border-color: color-mix(in srgb, var(--rome-primary-solid) 24%, var(--border-strong));
  background: color-mix(in srgb, var(--surface-solid) 92%, var(--accent-soft));
  box-shadow: inset 0 1px 0 var(--rome-glass-highlight), var(--shadow-sm);
}
:root[data-theme='dark'] .pi.k-brand {
  background: rgb(255 247 251 / 92%);
  border-color: rgb(255 214 230 / 45%);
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
  filter: grayscale(0.85) opacity(0.72);
}
.pi[data-state='error'] {
  outline: 2px solid var(--red);
  outline-offset: 1px;
  transform: rotate(-6deg);
}
.pi[data-state='busy'] {
  outline: 2px dashed var(--accent);
  outline-offset: 1px;
  animation: rome-avatar-bob 1.4s ease-in-out infinite;
}
@keyframes rome-avatar-bob {
  50% {
    transform: translateY(-2.5px);
  }
}
@media (prefers-reduced-motion: reduce) {
  .pi,
  .pi[data-state='busy'] {
    animation: none;
    transition: none;
  }
}
</style>
