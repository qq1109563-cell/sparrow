<script setup lang="ts">
import { computed, ref, watch } from 'vue'
import { providerIconUrl, providerTile } from '@/utils/providers'

const props = withDefaults(defineProps<{ provider?: string | null; size?: number; title?: string }>(), {
  provider: '',
  size: 28,
  title: undefined,
})

const failed = ref(false)
watch(
  () => props.provider,
  () => (failed.value = false),
)

const url = computed(() => (failed.value ? '' : providerIconUrl(props.provider)))
const tile = computed(() => providerTile(props.provider))
</script>

<template>
  <span
    class="pi"
    :class="{ img: Boolean(url) }"
    :style="{ '--s': `${size}px`, '--c': tile.color }"
    :title="title ?? tile.label"
    role="img"
    :aria-label="title ?? tile.label"
  >
    <img v-if="url" :src="url" alt="" draggable="false" @error="failed = true" />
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
  border: 0.5px solid color-mix(in srgb, #fff 32%, var(--c));
  border-radius: 32%;
  background: linear-gradient(145deg, color-mix(in srgb, #fff 16%, var(--c)), var(--c));
  color: #fff;
  font-size: calc(var(--s) * 0.46);
  font-weight: 650;
  line-height: 1;
  user-select: none;
  box-shadow: inset 0 1px 0 color-mix(in srgb, #fff 46%, transparent), 0 2px 7px color-mix(in srgb, var(--c) 22%, transparent);
}
.pi.img {
  padding: calc(var(--s) * 0.1);
  border-color: color-mix(in srgb, var(--border) 72%, transparent);
  border-radius: 32%;
  background: color-mix(in srgb, var(--surface-raised) 84%, transparent);
  box-shadow: inset 0 1px 0 color-mix(in srgb, #fff 48%, transparent), var(--shadow-sm);
}
.pi img {
  width: 100%;
  height: 100%;
  object-fit: contain;
  border-radius: 24%;
}
</style>
