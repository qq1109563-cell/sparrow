<script setup lang="ts">
import { computed, nextTick, onBeforeUnmount, onMounted, ref } from 'vue'
import { Check, ChevronDown, Moon, Palette as PaletteIcon, Sun } from '@lucide/vue'
import {
  CHARACTER_THEMES,
  PALETTES,
  currentCharacterThemeOption,
  currentPaletteOption,
  setCharacterTheme,
  setPalette,
  ui,
  type CharacterThemeOption,
  type PaletteId,
  type PaletteOption,
} from '@/stores/ui'
import { CHARACTER_THEME_ART } from '@/assets/characters'

const props = withDefaults(defineProps<{
  mode?: 'popover' | 'inline'
  align?: 'left' | 'right'
  compact?: boolean
}>(), {
  mode: 'popover',
  align: 'right',
  compact: false,
})

const open = ref(false)
const root = ref<HTMLElement | null>(null)
const trigger = ref<HTMLButtonElement | null>(null)
const menu = ref<HTMLElement | null>(null)
const activeIndex = ref(0)

const current = computed(() => currentPaletteOption())
const currentCharacter = computed(() => currentCharacterThemeOption())
const hasRecommendedPalette = computed(() => currentCharacter.value.recommendedPalette !== ui.palette)
const animeThemes = CHARACTER_THEMES.filter((item) => item.category === 'anime')
const classicThemes = CHARACTER_THEMES.filter((item) => item.category === 'classic')
const popover = computed(() => props.mode === 'popover')
const activePalette = computed(() => PALETTES[activeIndex.value] ?? PALETTES[0])
const modeHint = computed(() => ui.dark ? '夜间模式 · 玻璃质感已适配' : '日间模式 · 玻璃质感已适配')

function swatches(option: PaletteOption): [string, string] {
  return ui.dark ? option.darkSwatches : option.lightSwatches
}

function optionStyle(option: PaletteOption): Record<string, string> {
  const colors = swatches(option)
  return {
    '--swatch-a': colors[0],
    '--swatch-b': colors[1],
  }
}

function focusOption(index = activeIndex.value): void {
  activeIndex.value = index
  nextTick(() => menu.value?.querySelector<HTMLButtonElement>(`[data-palette="${activePalette.value.id}"]`)?.focus())
}

function openMenu(): void {
  if (!popover.value) return
  activeIndex.value = Math.max(0, PALETTES.findIndex((palette) => palette.id === ui.palette))
  open.value = true
  nextTick(() => menu.value?.querySelector<HTMLButtonElement>(`[data-character-option="${ui.character}"]`)?.focus())
}

function closeMenu(restoreFocus = false): void {
  open.value = false
  if (restoreFocus) nextTick(() => trigger.value?.focus())
}

function toggleMenu(): void {
  if (open.value) closeMenu()
  else openMenu()
}

function choose(option: PaletteOption, restoreFocus = true): void {
  setPalette(option.id)
  if (popover.value) closeMenu(restoreFocus)
}

function chooseCharacter(option: CharacterThemeOption): void {
  setCharacterTheme(option.id)
}

function applyRecommendedPalette(): void {
  setPalette(currentCharacter.value.recommendedPalette)
}

function moveCharacter(event: KeyboardEvent, index: number): void {
  const forward = event.key === 'ArrowRight' || event.key === 'ArrowDown'
  const backward = event.key === 'ArrowLeft' || event.key === 'ArrowUp'
  if (event.key === 'Home' || event.key === 'End' || forward || backward) {
    event.preventDefault()
    event.stopPropagation()
    const next = event.key === 'Home'
      ? 0
      : event.key === 'End'
        ? CHARACTER_THEMES.length - 1
        : (index + (forward ? 1 : CHARACTER_THEMES.length - 1)) % CHARACTER_THEMES.length
    setCharacterTheme(CHARACTER_THEMES[next].id)
    nextTick(() => menu.value?.querySelector<HTMLButtonElement>(`[data-character-option="${CHARACTER_THEMES[next].id}"]`)?.focus())
  }
}

function moveInline(event: KeyboardEvent, index: number): void {
  const forward = event.key === 'ArrowRight' || event.key === 'ArrowDown'
  const backward = event.key === 'ArrowLeft' || event.key === 'ArrowUp'
  if (event.key === 'Home' || event.key === 'End' || forward || backward) {
    event.preventDefault()
    const next = event.key === 'Home' ? 0 : event.key === 'End' ? PALETTES.length - 1 : (index + (forward ? 1 : PALETTES.length - 1)) % PALETTES.length
    setPalette(PALETTES[next].id)
    nextTick(() => root.value?.querySelector<HTMLButtonElement>(`[data-inline-palette="${PALETTES[next].id}"]`)?.focus())
  } else if (event.key === 'Enter' || event.key === ' ') {
    event.preventDefault()
    setPalette(PALETTES[index].id)
  }
}

function onPopoverKey(event: KeyboardEvent): void {
  if (!open.value) return
  if (event.key === 'Escape') {
    event.preventDefault()
    closeMenu(true)
    return
  }
  const activeEl = document.activeElement instanceof HTMLElement ? document.activeElement : null
  if (activeEl?.dataset.characterOption) return
  if (event.key === 'ArrowDown' || event.key === 'ArrowUp' || event.key === 'Home' || event.key === 'End') {
    event.preventDefault()
    const next = event.key === 'Home' ? 0 : event.key === 'End' ? PALETTES.length - 1 : (activeIndex.value + (event.key === 'ArrowDown' ? 1 : PALETTES.length - 1)) % PALETTES.length
    focusOption(next)
    return
  }
  if ((event.key === 'Enter' || event.key === ' ') && activeEl?.dataset.palette) {
    const id = activeEl.dataset.palette as PaletteId
    const option = PALETTES.find((palette) => palette.id === id)
    if (option) {
      event.preventDefault()
      choose(option)
    }
  }
}

function onOutside(event: MouseEvent): void {
  if (open.value && root.value && !root.value.contains(event.target as Node)) closeMenu()
}

onMounted(() => {
  document.addEventListener('mousedown', onOutside)
  document.addEventListener('keydown', onPopoverKey)
})

onBeforeUnmount(() => {
  document.removeEventListener('mousedown', onOutside)
  document.removeEventListener('keydown', onPopoverKey)
})
</script>

<template>
  <div ref="root" class="palette-picker" :class="[{ compact, inline: !popover }, `align-${align}`]">
    <button
      v-if="popover"
      ref="trigger"
      type="button"
      class="palette-trigger"
      :class="{ active: open }"
      aria-haspopup="dialog"
      :aria-expanded="open"
      aria-label="选择界面主题与配色"
      @click.stop="toggleMenu"
    >
      <span class="swatches" aria-hidden="true" :style="optionStyle(current)"><i /><i /></span>
      <PaletteIcon class="palette-icon" aria-hidden="true" />
      <span class="current-name">{{ current.shortName }}</span>
      <ChevronDown class="chevron" aria-hidden="true" />
    </button>

    <Transition name="palette-pop">
      <div v-if="popover && open" ref="menu" class="palette-menu glass" role="dialog" aria-label="选择外观主题" @click.stop>
        <div class="menu-heading">
          <span class="eyebrow">界面主题</span>
          <div class="heading-right">
            <button
              v-if="hasRecommendedPalette"
              type="button"
              class="sync-palette-btn"
              @click="applyRecommendedPalette"
            >
              同步推荐配色
            </button>
            <span class="menu-current">{{ currentCharacter.name }}</span>
          </div>
        </div>
        <div role="radiogroup" aria-label="选择界面主题">
          <div class="char-group-label">二次元人物</div>
          <div class="char-grid">
            <button
              v-for="item in animeThemes"
              :key="item.id"
              type="button"
              class="char-chip"
              :class="{ selected: ui.character === item.id }"
              :data-character-option="item.id"
              role="radio"
              :aria-checked="ui.character === item.id"
              :tabindex="ui.character === item.id ? 0 : -1"
              @click="chooseCharacter(item)"
              @keydown="moveCharacter($event, CHARACTER_THEMES.findIndex((c) => c.id === item.id))"
            >
              <img v-if="CHARACTER_THEME_ART[item.id].thumb" :src="CHARACTER_THEME_ART[item.id].thumb!" alt="" width="30" height="30" class="char-thumb" decoding="async" />
              <span v-else class="char-thumb char-thumb-minimal" aria-hidden="true" />
              <span class="char-name">{{ item.name }}</span>
            </button>
          </div>
          <div class="char-group-label">经典场景</div>
          <div class="char-grid">
            <button
              v-for="item in classicThemes"
              :key="item.id"
              type="button"
              class="char-chip"
              :class="{ selected: ui.character === item.id }"
              :data-character-option="item.id"
              role="radio"
              :aria-checked="ui.character === item.id"
              :tabindex="ui.character === item.id ? 0 : -1"
              @click="chooseCharacter(item)"
              @keydown="moveCharacter($event, CHARACTER_THEMES.findIndex((c) => c.id === item.id))"
            >
              <img v-if="CHARACTER_THEME_ART[item.id].thumb" :src="CHARACTER_THEME_ART[item.id].thumb!" alt="" width="30" height="30" class="char-thumb" decoding="async" />
              <span v-else class="char-thumb char-thumb-minimal" aria-hidden="true" />
              <span class="char-name">{{ item.name }}</span>
            </button>
          </div>
        </div>
        <div class="menu-divider" aria-hidden="true" />
        <div class="menu-heading">
          <span class="eyebrow">主题配色</span>
          <span class="menu-current">{{ current.name }}</span>
        </div>
        <div role="listbox" aria-label="选择主题配色">
          <button
            v-for="(option, index) in PALETTES"
            :key="option.id"
            type="button"
            class="palette-option"
            :class="{ selected: ui.palette === option.id }"
            :data-palette="option.id"
            role="option"
            :aria-selected="ui.palette === option.id"
            :tabindex="index === activeIndex ? 0 : -1"
            @focus="activeIndex = index"
            @click="choose(option)"
          >
            <span class="swatches large" aria-hidden="true" :style="optionStyle(option)"><i /><i /></span>
            <span class="option-copy">
              <strong>{{ option.name }}</strong>
              <small>{{ option.desc }}</small>
            </span>
            <Check v-if="ui.palette === option.id" class="selected-check" aria-hidden="true" />
          </button>
        </div>
        <div class="menu-footer">
          <component :is="ui.dark ? Moon : Sun" aria-hidden="true" />
          <span>{{ modeHint }}</span>
        </div>
      </div>
    </Transition>

    <div v-if="!popover" class="inline-options" role="radiogroup" aria-label="选择主题配色">
      <button
        v-for="(option, index) in PALETTES"
        :key="option.id"
        type="button"
        class="inline-option"
        :class="{ selected: ui.palette === option.id }"
        :data-inline-palette="option.id"
        role="radio"
        :aria-checked="ui.palette === option.id"
        :aria-label="`${option.name}，${option.desc}`"
        :tabindex="ui.palette === option.id ? 0 : -1"
        @click="choose(option, false)"
        @keydown="moveInline($event, index)"
      >
        <span class="swatches" aria-hidden="true" :style="optionStyle(option)"><i /><i /></span>
        <span v-if="!compact" class="inline-name">{{ option.shortName }}</span>
      </button>
    </div>
  </div>
</template>

<style scoped>
.palette-picker {
  position: relative;
  display: inline-flex;
  min-width: 0;
}
.palette-trigger,
.inline-option {
  color: var(--text);
  border: 0.5px solid var(--glass-border);
  background: color-mix(in srgb, var(--glass-bg) 78%, var(--surface-raised));
  box-shadow: var(--glass-specular);
  transition: border-color 0.18s, background 0.18s, transform 0.18s var(--ease-out);
}
.palette-trigger {
  display: inline-flex;
  align-items: center;
  gap: 7px;
  min-height: 36px;
  padding: 5px 10px 5px 7px;
  border-radius: 999px;
}
.palette-trigger:hover,
.palette-trigger.active,
.inline-option:hover {
  border-color: color-mix(in srgb, var(--accent) 58%, var(--glass-border));
  background: color-mix(in srgb, var(--accent-soft) 66%, var(--glass-bg));
}
.palette-trigger:active,
.inline-option:active {
  transform: scale(0.96);
}
.palette-icon,
.chevron {
  width: 15px;
  height: 15px;
  color: var(--accent);
  flex: 0 0 auto;
}
.chevron {
  width: 12px;
  height: 12px;
  color: var(--text-3);
}
.current-name {
  max-width: 4em;
  overflow: hidden;
  font-size: 12px;
  font-weight: 650;
  text-overflow: ellipsis;
  white-space: nowrap;
}
.swatches {
  display: inline-flex;
  width: 25px;
  height: 18px;
  align-items: center;
  justify-content: center;
  flex: 0 0 auto;
}
.swatches i {
  display: block;
  width: 14px;
  height: 14px;
  border: 2px solid color-mix(in srgb, var(--text) 32%, var(--surface-raised));
  border-radius: 50%;
  background: var(--swatch-a);
  box-shadow: 0 1px 3px color-mix(in srgb, var(--text) 18%, transparent);
}
.swatches i + i {
  margin-left: -4px;
  background: var(--swatch-b);
}
.swatches.large {
  width: 31px;
  height: 25px;
}
.swatches.large i {
  width: 19px;
  height: 19px;
}
.palette-menu {
  position: absolute;
  top: calc(100% + 9px);
  z-index: 60;
  width: min(336px, calc(100vw - 24px));
  max-height: min(78dvh, calc(100dvh - 24px));
  padding: 8px;
  overflow-x: hidden;
  overflow-y: auto;
  overscroll-behavior: contain;
  border: 0.5px solid var(--glass-border);
  border-radius: 21px;
  background: color-mix(in srgb, var(--glass-bg-strong) 90%, var(--popover));
  box-shadow: var(--shadow-lg), var(--glass-specular);
  backdrop-filter: var(--glass-blur);
  -webkit-backdrop-filter: var(--glass-blur);
}
.char-group-label {
  padding: 2px 6px 5px;
  color: var(--text-3);
  font-size: 10.5px;
  font-weight: 650;
}
.char-grid {
  display: grid;
  grid-template-columns: repeat(2, minmax(0, 1fr));
  gap: 6px;
  padding: 0 2px 6px;
}
.char-thumb-minimal {
  background: linear-gradient(135deg, var(--surface-solid) 0%, var(--accent-soft) 55%, color-mix(in srgb, var(--accent) 26%, var(--surface-solid)) 100%);
}
.char-chip {
  display: flex;
  align-items: center;
  gap: 8px;
  min-height: 44px;
  padding: 5px 8px;
  border: 1px solid var(--hairline);
  border-radius: 13px;
  background: color-mix(in srgb, var(--surface-raised) 74%, transparent);
  color: var(--text);
  text-align: left;
  transition: border-color 0.16s, background 0.16s, transform 0.16s var(--ease-out);
}
.char-chip:hover {
  border-color: color-mix(in srgb, var(--accent) 55%, var(--hairline));
  background: color-mix(in srgb, var(--accent-soft) 68%, var(--surface-raised));
}
.char-chip.selected {
  border-color: var(--accent);
  background: color-mix(in srgb, var(--accent-soft) 82%, var(--surface-raised));
  box-shadow: 0 0 0 2px color-mix(in srgb, var(--accent) 16%, transparent);
}
.char-thumb {
  width: 30px;
  height: 30px;
  border-radius: 9px;
  object-fit: cover;
  object-position: center 20%;
  flex: 0 0 auto;
  border: 1px solid var(--hairline);
}
.char-name {
  min-width: 0;
  overflow: hidden;
  font-size: 12px;
  font-weight: 650;
  text-overflow: ellipsis;
  white-space: nowrap;
}
.menu-divider {
  height: 1px;
  margin: 4px 6px 6px;
  background: var(--hairline);
}
.heading-right {
  display: inline-flex;
  align-items: center;
  gap: 6px;
}
.sync-palette-btn {
  padding: 2px 7px;
  border: 1px solid color-mix(in srgb, var(--accent) 45%, var(--hairline));
  border-radius: 999px;
  background: var(--accent-soft);
  color: var(--accent);
  font-size: 10.5px;
  font-weight: 600;
  line-height: 1.4;
}
.sync-palette-btn:hover {
  border-color: var(--accent);
}
.align-left .palette-menu { left: 0; }
.align-right .palette-menu { right: 0; }
.menu-heading {
  display: flex;
  align-items: baseline;
  justify-content: space-between;
  gap: 12px;
  padding: 5px 9px 8px;
}
.eyebrow {
  color: var(--text-3);
  font-size: 10px;
  font-weight: 750;
  letter-spacing: 0.12em;
  text-transform: uppercase;
}
.menu-current {
  color: var(--accent);
  font-size: 12px;
  font-weight: 650;
}
.palette-option {
  display: flex;
  width: 100%;
  align-items: center;
  gap: 9px;
  min-height: 51px;
  padding: 7px 9px;
  border: 0;
  border-radius: 14px;
  color: var(--text);
  text-align: left;
  transition: background 0.16s, box-shadow 0.16s;
}
.palette-option:hover,
.palette-option:focus-visible {
  background: color-mix(in srgb, var(--accent-soft) 72%, var(--fill-2));
}
.palette-option.selected {
  background: color-mix(in srgb, var(--accent-soft) 78%, var(--fill-2));
  box-shadow: inset 3px 0 0 var(--accent);
}
.option-copy {
  display: flex;
  min-width: 0;
  flex: 1;
  flex-direction: column;
  gap: 2px;
}
.option-copy strong { font-size: 13px; font-weight: 680; }
.option-copy small {
  overflow: hidden;
  color: var(--text-3);
  font-size: 11px;
  line-height: 1.35;
  text-overflow: ellipsis;
  white-space: nowrap;
}
.selected-check {
  width: 15px;
  height: 15px;
  flex: 0 0 auto;
  color: var(--accent);
}
.menu-footer {
  display: flex;
  align-items: center;
  gap: 6px;
  margin: 6px 5px 1px;
  padding: 8px 6px 2px;
  border-top: 0.5px solid var(--hairline);
  color: var(--text-3);
  font-size: 10.5px;
}
.menu-footer svg { width: 13px; height: 13px; color: var(--accent); }
.inline-options {
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  gap: 7px;
}
.inline-option {
  display: inline-flex;
  min-height: 38px;
  align-items: center;
  gap: 5px;
  padding: 6px 9px 6px 6px;
  border-radius: 999px;
}
.inline-option.selected {
  border-color: var(--accent);
  background: color-mix(in srgb, var(--accent-soft) 80%, var(--glass-bg));
  box-shadow: 0 0 0 2px color-mix(in srgb, var(--accent) 17%, transparent), var(--glass-specular);
}
.inline-name {
  color: var(--text-2);
  font-size: 11.5px;
  font-weight: 650;
}
.inline-option.selected .inline-name { color: var(--accent); }
.compact .inline-options { gap: 5px; }
.compact .inline-option { min-height: 34px; padding: 4px 6px; }
.compact .swatches { width: 22px; height: 17px; }
.compact .swatches i { width: 13px; height: 13px; }
button:focus-visible { outline: 2px solid var(--focus-ring); outline-offset: 2px; }
:global(:root[data-theme='light'][data-palette='snow']) .palette-trigger,
:global(:root[data-theme='light'][data-palette='snow']) .palette-menu,
:global(:root[data-theme='light'][data-palette='snow']) .char-chip {
  border-width: 1px;
  border-color: color-mix(in srgb, var(--text) 28%, var(--surface-solid));
}

:global(:root[data-theme='light'][data-palette='snow']) .swatches i {
  border-color: color-mix(in srgb, var(--text) 46%, var(--surface-solid));
  box-shadow: 0 0 0 1px color-mix(in srgb, var(--text) 16%, transparent), 0 1px 3px color-mix(in srgb, var(--text) 18%, transparent);
}
@media (prefers-reduced-transparency: reduce) {
  .palette-trigger,
  .inline-option,
  .palette-menu,
  .char-chip {
    background: var(--surface-solid);
    backdrop-filter: none;
    -webkit-backdrop-filter: none;
  }
}
@media (prefers-reduced-motion: reduce) {
  .palette-trigger,
  .inline-option,
  .palette-option,
  .palette-pop-enter-active,
  .palette-pop-leave-active {
    transition: none;
  }
}
.palette-pop-enter-active,
.palette-pop-leave-active {
  transition: opacity 0.16s, transform 0.18s var(--ease-out);
}
.palette-pop-enter-from,
.palette-pop-leave-to {
  opacity: 0;
  transform: translateY(-5px) scale(0.98);
}
@media (max-width: 520px) {
  .current-name { display: none; }
  .palette-trigger { padding-right: 8px; }
  .inline-options { gap: 6px; }
  .inline-option { min-width: 44px; min-height: 44px; justify-content: center; }
}
</style>
