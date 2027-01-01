<script setup lang="ts">
import { computed } from 'vue'
import full from '@/assets/brand/sparrow.png'
import head from '@/assets/brand/sparrow-head.png'
import { CHARACTER_THEME_ART } from '@/assets/characters'
import { currentCharacterThemeOption, ui } from '@/stores/ui'

const props = withDefaults(defineProps<{ size?: number }>(), { size: 26 })
const characterTheme = computed(() => currentCharacterThemeOption())
const characterArt = computed(() => CHARACTER_THEME_ART[ui.character] ?? CHARACTER_THEME_ART.rome)
const isMinimal = computed(() => characterTheme.value.id === 'minimal')
const isAnime = computed(() => characterTheme.value.category === 'anime' && characterTheme.value.id !== 'rome')
const isScene = computed(() => ['glass', 'nature', 'cosmos'].includes(characterTheme.value.id))
const markSource = computed(() => (isAnime.value || isScene.value) && characterArt.value.thumb ? characterArt.value.thumb : props.size <= 40 ? head : full)
</script>

<template>
  <span class="mark" :class="[`theme-${characterTheme.id}`, { 'is-minimal': isMinimal, 'is-anime': isAnime, 'is-scene': isScene }]" :style="{ width: `${size}px`, height: `${size}px` }" role="img" aria-label="Sparrow" title="Sparrow">
    <svg v-if="isMinimal" class="minimal-mark" viewBox="0 0 48 48" aria-hidden="true"><rect x="3.5" y="3.5" width="41" height="41" rx="13" fill="none" stroke="currentColor" stroke-width="1.5" opacity=".7" /><path d="M12 29.5c5.2-1.1 8.7-4.4 10.5-9.8 4.1 1.2 8.4 3.3 13.5 7.9-5.8-.9-10.2-.2-13.4 2.1-3.1 2.3-6.5 2.2-10.6-.2Z" fill="currentColor" /><path d="M22.6 19.7c2.1-3.7 4.9-5.7 8.4-6.2-1.1 2.4-2.8 4.5-5.3 6.1" fill="none" stroke="var(--accent)" stroke-width="2.4" stroke-linecap="round" /><circle cx="29.6" cy="17.2" r="1.25" fill="var(--accent)" /></svg>
    <img v-else :src="markSource" :width="size" :height="size" alt="" decoding="async" draggable="false" />
  </span>
</template>

<style scoped>
.mark { --mark-border: color-mix(in srgb, var(--text) 28%, var(--surface-solid)); --mark-glow: color-mix(in srgb, var(--accent) 42%, transparent); position: relative; display: block; flex-shrink: 0; overflow: hidden; border: 1px solid var(--mark-border); border-radius: 31%; color: var(--text); background: var(--rome-glass, var(--surface)); box-shadow: inset 0 1px 0 color-mix(in srgb, var(--text) 22%, transparent), 0 6px 16px -10px var(--mark-glow); user-select: none; isolation: isolate; transition: transform .35s var(--ease-spring, cubic-bezier(.34,1.56,.64,1)), box-shadow .25s ease; }
.mark::before { position: absolute; z-index: -1; content: ''; inset: 0; background: linear-gradient(135deg, color-mix(in srgb, var(--accent) 20%, transparent), transparent 58%); }
.mark img, .minimal-mark { display: block; width: 100%; height: 100%; object-fit: cover; }
.mark.is-anime { --mark-border: color-mix(in srgb, var(--accent) 62%, var(--text)); border-radius: 36%; box-shadow: inset 0 0 0 1px color-mix(in srgb, var(--rome-glass-highlight, var(--surface-solid)) 35%, transparent), 0 0 14px -3px var(--mark-glow), 0 6px 16px -10px var(--mark-glow); }
.mark.is-anime::before { background: radial-gradient(circle at 72% 18%, color-mix(in srgb, var(--rome-glass-highlight, var(--surface-solid)) 38%, transparent), transparent 28%), linear-gradient(145deg, color-mix(in srgb, var(--accent) 35%, transparent), transparent 65%); }
.mark.is-scene { border-radius: 42%; border-color: color-mix(in srgb, var(--accent) 48%, var(--text)); }
.mark.theme-glass { border-radius: 34%; border-color: color-mix(in srgb, var(--accent) 62%, var(--text)); box-shadow: inset 0 0 0 1px color-mix(in srgb, var(--rome-glass-highlight, var(--surface-solid)) 48%, transparent), 0 0 16px -4px var(--mark-glow); }
.mark.theme-nature { border-radius: 50%; border-color: color-mix(in srgb, var(--accent) 58%, var(--text)); box-shadow: inset 0 0 0 1px color-mix(in srgb, var(--rome-glass-highlight, var(--surface-solid)) 42%, transparent), 0 0 13px -4px var(--mark-glow); }
.mark.theme-cosmos { border-radius: 50%; border-color: color-mix(in srgb, var(--accent) 64%, var(--text)); box-shadow: inset 0 0 0 1px color-mix(in srgb, var(--rome-glass-highlight, var(--surface-solid)) 45%, transparent), 0 0 16px -3px var(--mark-glow); }
.mark.theme-cosmos::before { border-radius: inherit; background: radial-gradient(circle at 70% 25%, var(--rome-glass-highlight, var(--surface-solid)) 0 1px, transparent 1.5px), radial-gradient(circle at 25% 68%, var(--rome-glass-highlight, var(--surface-solid)) 0 1px, transparent 1.5px), linear-gradient(135deg, color-mix(in srgb, var(--accent) 42%, transparent), transparent 65%); }
.mark.is-minimal { border-color: color-mix(in srgb, var(--text) 42%, var(--accent)); border-radius: 27%; background: color-mix(in srgb, var(--surface-solid) 88%, var(--accent)); box-shadow: inset 0 0 0 1px color-mix(in srgb, var(--text) 12%, transparent), 0 5px 14px -8px color-mix(in srgb, var(--text) 50%, transparent); }
.mark:hover { transform: translateY(-1px) rotate(-1deg); box-shadow: inset 0 1px 0 color-mix(in srgb, var(--text) 28%, transparent), 0 10px 22px -10px var(--mark-glow); }
@media (prefers-reduced-motion: reduce) { .mark { transition: none; } .mark:hover { transform: none; } }
@media (prefers-reduced-transparency: reduce) { .mark { background: var(--surface-solid); box-shadow: 0 1px 4px color-mix(in srgb, var(--text) 24%, transparent); } }
</style>
