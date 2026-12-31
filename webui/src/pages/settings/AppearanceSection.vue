<script setup lang="ts">
import { EyeOff, Palette, RotateCcw, SunMoon } from '@lucide/vue'
import { DEFAULT_PALETTE, setPalette, setPrivacy, setTheme, ui, type ThemePref } from '@/stores/ui'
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

function updateTheme(value: ThemePref): void {
  setTheme(value)
}

function resetAppearance(): void {
  setTheme('auto')
  setPalette(DEFAULT_PALETTE)
}
</script>

<template>
  <Card class="appearance-card" title="界面外观" subtitle="只影响当前浏览器，选择后立即生效并保存在本地。">
    <template #icon><Palette /></template>
    <template #actions>
      <Btn size="sm" variant="ghost" @click="resetAppearance"><RotateCcw /> 恢复默认外观</Btn>
    </template>
    <div class="appearance">
      <div class="appearance-row">
        <div class="appearance-copy">
          <h4><SunMoon /> 明暗模式</h4>
          <p>自动跟随系统，也可以固定使用浅色或深色界面。</p>
        </div>
        <Segmented :model-value="ui.theme" :options="THEME_OPTIONS" size="sm" @update:model-value="updateTheme" />
      </div>
      <div class="appearance-row palette-row">
        <div class="appearance-copy">
          <h4><Palette /> 主题配色</h4>
          <p>选择喜欢的配色，所有页面立即切换。</p>
        </div>
        <PalettePicker mode="inline" />
      </div>
      <div class="appearance-row privacy-row">
        <div class="appearance-copy">
          <h4><EyeOff /> 隐藏敏感信息</h4>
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
  border-radius: 20px;
}
.appearance-row {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 14px;
  min-height: 62px;
  padding: 9px 0;
  border-bottom: 0.5px solid var(--hairline);
}
.appearance-row:last-child {
  border-bottom: 0;
  padding-bottom: 0;
}
.appearance-row:first-child {
  padding-top: 0;
}
.appearance-copy {
  min-width: 0;
}
.appearance-copy h4 {
  display: flex;
  align-items: center;
  gap: 7px;
  margin: 0;
  font-size: 13px;
  font-weight: 650;
  color: var(--text);
}
.appearance-copy h4 :deep(svg) {
  width: 15px;
  height: 15px;
  color: var(--accent);
}
.appearance-copy p {
  margin: 3px 0 0;
  color: var(--text-3);
  font-size: 12px;
  line-height: 1.45;
}
.palette-row {
  align-items: flex-start;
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
  .palette-row :deep(.palette-picker) {
    flex: none;
    width: 100%;
  }
}
</style>
