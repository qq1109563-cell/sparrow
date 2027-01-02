<script setup lang="ts">
import { computed, nextTick, ref } from 'vue'
import { Droplets, EyeOff, Palette, RotateCcw, Sparkles, SunMoon } from '@lucide/vue'
import {
  CHARACTER_THEMES,
  DEFAULT_CHARACTER_THEME,
  DEFAULT_GLASS_MODE,
  DEFAULT_PALETTE,
  currentCharacterThemeOption,
  setCharacterTheme,
  setGlassMode,
  setPalette,
  setPrivacy,
  setTheme,
  ui,
  type GlassMode,
  type ThemePref,
} from '@/stores/ui'
import { CHARACTER_THEME_ART } from '@/assets/characters'
import Card from '@/components/ui/Card.vue'
import Segmented from '@/components/ui/Segmented.vue'
import Switch from '@/components/ui/Switch.vue'
import Btn from '@/components/ui/Btn.vue'
import PalettePicker from '@/components/PalettePicker.vue'

const THEME_OPTIONS: { value: ThemePref; label: string }[] = [
  { value: 'auto', label: '自动' },
  { value: 'light', label: '浅色' },
  { value: 'dark', label: '深色' },
]

const GLASS_OPTIONS: { value: GlassMode; label: string }[] = [
  { value: 'auto', label: '自动' },
  { value: 'liquid', label: '液态折射' },
  { value: 'standard', label: '标准' },
]

const charGroupRef = ref<HTMLElement | null>(null)
const currentCharacter = computed(() => currentCharacterThemeOption())
const hasRecommendedPalette = computed(() => currentCharacter.value.recommendedPalette !== ui.palette)
const animeThemes = CHARACTER_THEMES.filter((item) => item.category === 'anime')
const classicThemes = CHARACTER_THEMES.filter((item) => item.category === 'classic')

function updateTheme(value: ThemePref): void {
  setTheme(value)
}

function updateGlassMode(value: GlassMode): void {
  setGlassMode(value)
}

function moveCharacter(event: KeyboardEvent, index: number): void {
  const forward = event.key === 'ArrowRight' || event.key === 'ArrowDown'
  const backward = event.key === 'ArrowLeft' || event.key === 'ArrowUp'
  if (event.key === 'Home' || event.key === 'End' || forward || backward) {
    event.preventDefault()
    const next = event.key === 'Home'
      ? 0
      : event.key === 'End'
        ? CHARACTER_THEMES.length - 1
        : (index + (forward ? 1 : CHARACTER_THEMES.length - 1)) % CHARACTER_THEMES.length
    setCharacterTheme(CHARACTER_THEMES[next].id)
    nextTick(() => charGroupRef.value?.querySelector<HTMLButtonElement>(`[data-character-card="${CHARACTER_THEMES[next].id}"]`)?.focus())
  }
}

function applyRecommendedPalette(): void {
  setPalette(currentCharacter.value.recommendedPalette)
}

function resetAppearance(): void {
  setTheme('auto')
  setPalette(DEFAULT_PALETTE)
  setCharacterTheme(DEFAULT_CHARACTER_THEME)
  setGlassMode(DEFAULT_GLASS_MODE)
}
</script>

<template>
  <Card class="appearance-card" title="界面外观" subtitle="只影响当前浏览器，选择后立即生效并保存在本地。">
    <template #icon><span class="card-icon-badge" aria-hidden="true"><Palette /></span></template>
    <template #actions>
      <Btn size="sm" variant="ghost" @click="resetAppearance"><RotateCcw /> 恢复默认外观</Btn>
    </template>
    <div class="appearance">
      <div class="appearance-row">
        <div class="appearance-copy">
          <h4><span class="row-icon" aria-hidden="true"><SunMoon /></span>明暗模式</h4>
          <p>自动跟随系统，也可以固定使用浅色或深色界面。</p>
        </div>
        <Segmented :model-value="ui.theme" :options="THEME_OPTIONS" size="sm" @update:model-value="updateTheme" />
      </div>
      <div class="appearance-row character-row">
        <div class="appearance-copy">
          <h4><span class="row-icon" aria-hidden="true"><Sparkles /></span>界面主题与背景</h4>
          <p>支持二次元人物与经典场景，一键切换背景、登录画幅与总览横幅。</p>
          <button
            v-if="hasRecommendedPalette"
            type="button"
            class="recommend-btn"
            @click="applyRecommendedPalette"
          >
            同步「{{ currentCharacter.name }}」推荐配色
          </button>
        </div>
        <div ref="charGroupRef" class="character-groups" role="radiogroup" aria-label="选择界面主题">
          <div id="anime-character-group-title" class="character-group-title">二次元人物</div>
          <div class="character-grid" role="group" aria-labelledby="anime-character-group-title">
            <button
              v-for="item in animeThemes"
              :key="item.id"
              type="button"
              class="character-card"
              :class="{ selected: ui.character === item.id }"
              :data-character-card="item.id"
              role="radio"
              :aria-checked="ui.character === item.id"
              :tabindex="ui.character === item.id ? 0 : -1"
              @click="setCharacterTheme(item.id)"
              @keydown="moveCharacter($event, CHARACTER_THEMES.findIndex((c) => c.id === item.id))"
            >
              <img v-if="CHARACTER_THEME_ART[item.id].thumb" :src="CHARACTER_THEME_ART[item.id].thumb!" alt="" width="42" height="42" class="character-thumb" decoding="async" />
              <span v-else class="character-thumb character-thumb-minimal" aria-hidden="true" />
              <span class="character-meta">
                <strong>{{ item.name }}</strong>
                <small :title="item.desc">{{ item.desc }}</small>
              </span>
            </button>
          </div>
          <div id="classic-character-group-title" class="character-group-title">经典场景</div>
          <div class="character-grid" role="group" aria-labelledby="classic-character-group-title">
            <button
              v-for="item in classicThemes"
              :key="item.id"
              type="button"
              class="character-card"
              :class="{ selected: ui.character === item.id }"
              :data-character-card="item.id"
              role="radio"
              :aria-checked="ui.character === item.id"
              :tabindex="ui.character === item.id ? 0 : -1"
              @click="setCharacterTheme(item.id)"
              @keydown="moveCharacter($event, CHARACTER_THEMES.findIndex((c) => c.id === item.id))"
            >
              <img v-if="CHARACTER_THEME_ART[item.id].thumb" :src="CHARACTER_THEME_ART[item.id].thumb!" alt="" width="42" height="42" class="character-thumb" decoding="async" />
              <span v-else class="character-thumb character-thumb-minimal" aria-hidden="true" />
              <span class="character-meta">
                <strong>{{ item.name }}</strong>
                <small :title="item.desc">{{ item.desc }}</small>
              </span>
            </button>
          </div>
        </div>
      </div>
      <div class="appearance-row palette-row">
        <div class="appearance-copy">
          <h4><span class="row-icon" aria-hidden="true"><Palette /></span>主题配色</h4>
          <p>支持包含纯净白在内的 6 套配色，所有页面立即切换。</p>
        </div>
        <PalettePicker mode="inline" />
      </div>
      <div class="appearance-row">
        <div class="appearance-copy">
          <h4><span class="row-icon" aria-hidden="true"><Droplets /></span>玻璃渲染</h4>
          <p>支持实时 WebGL2 液态玻璃折射与高光，或在低功耗设备上切回标准玻璃。</p>
        </div>
        <Segmented :model-value="ui.glassMode" :options="GLASS_OPTIONS" size="sm" @update:model-value="updateGlassMode" />
      </div>
      <div class="appearance-row privacy-row">
        <div class="appearance-copy">
          <h4><span class="row-icon" aria-hidden="true"><EyeOff /></span>隐藏敏感信息</h4>
          <p>分享屏幕时，遮住邮箱、手机号、API Key 和 IP 地址。</p>
        </div>
        <Switch :model-value="ui.privacy" label="隐藏敏感信息" @update:model-value="setPrivacy" />
      </div>
    </div>
  </Card>
</template>

<style scoped>
.appearance {
  display: flex;
  flex-direction: column;
  gap: 0;
}
.appearance-card {
  border-radius: 16px;
}
.card-icon-badge {
  display: inline-flex;
  align-items: center;
  justify-content: center;
  width: 28px;
  height: 28px;
  flex: 0 0 28px;
  border-radius: 9px;
  background: var(--accent-soft);
  border: 1px solid color-mix(in srgb, var(--accent-line) 55%, transparent);
  color: var(--accent);
}
.card-icon-badge :deep(svg) {
  width: 15px;
  height: 15px;
  color: currentColor;
}
.appearance-row {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 16px;
  min-height: 66px;
  padding: 14px 0;
  border-bottom: 1px solid var(--hairline);
}
.appearance-row:last-child {
  border-bottom: 0;
  padding-bottom: 0;
}
.appearance-row:first-child {
  padding-top: 2px;
}
.appearance-copy {
  min-width: 0;
}
.appearance-copy h4 {
  display: flex;
  align-items: center;
  gap: 8px;
  margin: 0;
  font-size: 13px;
  font-weight: 650;
  color: var(--text);
}
.row-icon {
  display: inline-flex;
  align-items: center;
  justify-content: center;
  width: 24px;
  height: 24px;
  flex: 0 0 24px;
  border-radius: 7px;
  background: color-mix(in srgb, var(--accent-soft) 72%, var(--surface-sunken));
  border: 1px solid color-mix(in srgb, var(--accent-line) 50%, transparent);
  color: var(--accent);
}
.row-icon :deep(svg) {
  width: 13px;
  height: 13px;
}
.appearance-copy p {
  margin: 4px 0 0;
  color: var(--text-3);
  font-size: 12px;
  line-height: 1.5;
}
.palette-row,
.character-row {
  align-items: flex-start;
}
.character-groups {
  display: flex;
  flex-direction: column;
  gap: 8px;
  flex: 0 1 520px;
  min-width: 0;
}
.character-group-title {
  font-size: 11px;
  font-weight: 650;
  letter-spacing: 0.02em;
  color: var(--text-3);
  margin-top: 2px;
}
.character-grid + .character-group-title {
  margin-top: 10px;
  padding-top: 10px;
  border-top: 1px solid var(--hairline);
}
.character-grid {
  display: grid;
  grid-template-columns: repeat(2, minmax(0, 1fr));
  gap: 8px;
  min-width: 0;
}
.character-thumb-minimal {
  background: linear-gradient(135deg, var(--surface-solid) 0%, var(--accent-soft) 55%, color-mix(in srgb, var(--accent) 28%, var(--surface-solid)) 100%);
}
.character-card {
  display: flex;
  align-items: center;
  gap: 10px;
  min-height: 58px;
  padding: 8px 10px;
  border: 1px solid var(--border);
  border-radius: 12px;
  background: color-mix(in srgb, var(--surface-solid) 84%, transparent);
  color: var(--text);
  text-align: left;
  transition: border-color 0.16s, background 0.16s, box-shadow 0.16s;
}
.character-card:hover {
  border-color: color-mix(in srgb, var(--accent) 45%, var(--border));
  background: color-mix(in srgb, var(--accent-soft) 45%, var(--surface-solid));
}
.character-card.selected {
  border-color: var(--accent);
  background: color-mix(in srgb, var(--accent-soft) 68%, var(--surface-solid));
  box-shadow: 0 0 0 3px color-mix(in srgb, var(--accent) 14%, transparent);
}
.character-thumb {
  width: 42px;
  height: 42px;
  border-radius: 8px;
  object-fit: cover;
  object-position: center 20%;
  flex: 0 0 auto;
  border: 1px solid var(--hairline);
}
.character-meta {
  display: flex;
  min-width: 0;
  flex-direction: column;
  gap: 2px;
}
.character-meta strong {
  font-size: 12.5px;
  font-weight: 680;
}
.character-meta small {
  color: var(--text-3);
  font-size: 11px;
  line-height: 1.35;
  display: -webkit-box;
  -webkit-line-clamp: 2;
  -webkit-box-orient: vertical;
  overflow: hidden;
}
.recommend-btn {
  margin-top: 8px;
  padding: 4px 10px;
  border: 1px solid color-mix(in srgb, var(--accent) 45%, var(--hairline));
  border-radius: 999px;
  background: var(--accent-soft);
  color: var(--accent);
  font-size: 11.5px;
  font-weight: 600;
}
.recommend-btn:hover {
  border-color: var(--accent);
}
@media (prefers-reduced-transparency: reduce) {
  .character-card {
    background: var(--surface-solid);
  }
}
.privacy-row {
  min-height: 54px;
  padding-bottom: 0;
}
.privacy-row :deep(.switch) {
  margin-right: 2px;
}
.palette-row :deep(.palette-picker) {
  flex: 0 1 520px;
  min-width: 0;
}
@media (max-width: 640px) {
  .appearance-row {
    align-items: flex-start;
    flex-direction: column;
    gap: 10px;
  }
  .appearance-row :deep(.seg),
  .palette-row :deep(.palette-picker),
  .character-groups,
  .character-grid {
    flex: none;
    width: 100%;
  }
  .character-grid {
    grid-template-columns: 1fr;
  }
}
</style>
