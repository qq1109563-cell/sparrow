<script setup lang="ts">
import { computed, nextTick, onBeforeUnmount, ref, watch } from 'vue'
import { useRoute } from 'vue-router'
import { Activity, ChevronDown, Ellipsis, LayoutDashboard, ShieldCheck, SlidersHorizontal, Waypoints, X } from '@lucide/vue'
import { visibleNavGroups as navGroups } from '@/nav'
import { setMode, ui } from '@/stores/ui'
import { trapFocusTab } from '@/utils/focusTrap'
import { acquireScrollLock } from '@/utils/scrollLock'
import PalettePicker from '@/components/PalettePicker.vue'
import LiquidGlassLayer from '@/liquid-glass/LiquidGlassLayer.vue'

const ADVANCED_STORAGE_KEY = 'sparrow.sidebar.advanced'

const route = useRoute()
const commonGroups = navGroups.filter((group) => !group.advanced)
const advancedGroups = navGroups.filter((group) => group.advanced)
const moreOpen = ref(false)
const moreTrigger = ref<HTMLButtonElement | null>(null)
const moreClose = ref<HTMLButtonElement | null>(null)
const sheetRef = ref<HTMLElement | null>(null)
const sheetTitleId = 'tabbar-more-title'
let previousFocus: HTMLElement | null = null
let releaseScrollLock: (() => void) | null = null

function active(to: string): boolean {
  return to === '/' ? route.path === '/' : route.path.startsWith(to)
}

function isOnAdvancedRoute(): boolean {
  return advancedGroups.some((group) => group.items.some((item) => active(item.to)))
}

function readAdvancedOpen(): boolean {
  try {
    return localStorage.getItem(ADVANCED_STORAGE_KEY) === '1'
  } catch {
    return false
  }
}

const advancedOpen = ref(readAdvancedOpen() || isOnAdvancedRoute())

function toggleAdvanced(): void {
  advancedOpen.value = !advancedOpen.value
  try {
    localStorage.setItem(ADVANCED_STORAGE_KEY, advancedOpen.value ? '1' : '0')
  } catch {
    /* storage unavailable */
  }
}

watch(
  () => route.path,
  () => {
    if (isOnAdvancedRoute() && !advancedOpen.value) {
      advancedOpen.value = true
      try {
        localStorage.setItem(ADVANCED_STORAGE_KEY, '1')
      } catch {
        /* storage unavailable */
      }
    }
  },
)

function closeMore(): void {
  moreOpen.value = false
}

function onSheetKeydown(e: KeyboardEvent): void {
  if (!moreOpen.value || e.isComposing || e.keyCode === 229) return
  if (e.key === 'Escape' && !e.defaultPrevented && !ui.paletteOpen) {
    e.preventDefault()
    e.stopImmediatePropagation()
    closeMore()
  } else if (e.key === 'Tab') {
    trapFocusTab(e, sheetRef.value)
  }
}
watch(moreOpen, (open) => {
  if (open) {
    previousFocus = document.activeElement instanceof HTMLElement ? document.activeElement : moreTrigger.value
    if (isOnAdvancedRoute()) advancedOpen.value = true
    releaseScrollLock = acquireScrollLock()
    window.addEventListener('keydown', onSheetKeydown)
    void nextTick(() => moreClose.value?.focus())
  } else {
    releaseScrollLock?.()
    releaseScrollLock = null
    window.removeEventListener('keydown', onSheetKeydown)
    void nextTick(() => {
      const target = previousFocus ?? moreTrigger.value
      if (target?.isConnected) target.focus()
      previousFocus = null
    })
  }
})
onBeforeUnmount(() => {
  window.removeEventListener('keydown', onSheetKeydown)
  releaseScrollLock?.()
  releaseScrollLock = null
})

const tabs = [
  { to: '/', label: '概览', icon: LayoutDashboard },
  { to: '/live', label: '实时', icon: Activity },
  { to: '/oauth', label: '账户', icon: ShieldCheck },
  { to: '/channels', label: '渠道', icon: Waypoints },
]
const activeTabIndex = computed(() => {
  if (moreOpen.value) return tabs.length
  const idx = tabs.findIndex((t) => active(t.to))
  return idx >= 0 ? idx : tabs.length
})
const commonItems = commonGroups.flatMap((group) => group.items).filter((item) => !tabs.some((tab) => tab.to === item.to))
const keyItem = commonItems.find((item) => item.key === 'keys')
const otherCommonItems = commonItems.filter((item) => item.key !== 'keys')
function toggleMode(): void { setMode(ui.isExpert ? 'simple' : 'expert') }
</script>

<template>
  <nav
    class="tabbar"
    data-glass-host
    :style="{ '--tab-count': tabs.length + 1, '--active-tab': activeTabIndex }"
    aria-label="底部导航"
  >
    <LiquidGlassLayer material="clear" surface="frosted" :floating="true" :swell="false" :pull="false" :flash="0.6" />
    <span class="tab-pill" aria-hidden="true" />
    <RouterLink v-for="t in tabs" :key="t.to" :to="t.to" class="tab" :class="{ on: active(t.to) && !moreOpen }">
      <component :is="t.icon" />
      <span>{{ t.label }}</span>
    </RouterLink>
    <button ref="moreTrigger" type="button" class="tab" :class="{ on: activeTabIndex === tabs.length }" @click="moreOpen = true">
      <Ellipsis />
      <span>更多</span>
    </button>
  </nav>

  <Transition name="sheet">
    <div v-if="moreOpen" class="sheet-wrap" role="presentation" @click.self="closeMore">
      <div ref="sheetRef" class="sheet glass" role="dialog" aria-modal="true" :aria-labelledby="sheetTitleId" tabindex="-1">
        <div class="sheet-head">
          <span class="grabber" />
          <p :id="sheetTitleId">全部功能</p>
          <button ref="moreClose" type="button" class="close" aria-label="关闭" @click="closeMore"><X /></button>
        </div>
        <div class="sheet-body">
          <div class="sheet-appearance" aria-label="外观与配色">
            <span class="appearance-label">配色</span>
            <PalettePicker mode="inline" compact />
            <button class="mode-chip" type="button" :aria-pressed="ui.isExpert" @click="toggleMode"><SlidersHorizontal /> {{ ui.isExpert ? '专家' : '极简' }}</button>
          </div>
          <section class="sheet-section">
            <p class="section-label">常用功能</p>
            <div class="grid">
              <RouterLink v-if="keyItem" :to="keyItem.to" class="cell" @click="closeMore"><span class="cell-ic" :style="{ color: keyItem.tint }"><component :is="keyItem.icon" /></span><span class="cell-label">{{ keyItem.label }}</span></RouterLink>
              <RouterLink v-for="item in otherCommonItems" :key="item.key" :to="item.to" class="cell" @click="closeMore"><span class="cell-ic" :style="{ color: item.tint }"><component :is="item.icon" /></span><span class="cell-label">{{ item.label }}</span></RouterLink>
            </div>
          </section>
          <section v-for="(g, idx) in advancedGroups" :key="g.label" class="sheet-section advanced-section">
            <button type="button" class="section-toggle" :aria-expanded="advancedOpen" :aria-controls="`tabbar-adv-${idx}`" @click="toggleAdvanced">
              <span class="section-label">{{ g.label }}</span>
              <span class="section-meta">{{ g.items.length }} 项 <ChevronDown :class="{ open: advancedOpen }" /></span>
            </button>
            <div v-if="advancedOpen" :id="`tabbar-adv-${idx}`" class="grid">
              <RouterLink v-for="item in g.items" :key="item.key" :to="item.to" class="cell" @click="closeMore">
                <span class="cell-ic" :style="{ color: item.tint }"><component :is="item.icon" /></span>
                <span class="cell-label">{{ item.label }}</span>
              </RouterLink>
            </div>
          </section>
        </div>
      </div>
    </div>
  </Transition>
</template>

<style scoped>
.tabbar {
  position: fixed;
  left: 0;
  right: 0;
  bottom: max(10px, env(safe-area-inset-bottom));
  z-index: 40;
  margin-inline: auto;
  display: grid;
  grid-template-columns: repeat(var(--tab-count, 5), minmax(0, 1fr));
  align-items: center;
  width: min(calc(100% - 24px), 460px);
  height: 58px;
  padding: 4px;
  border-radius: 999px;
  border: 1px solid rgb(15 23 42 / 9%);
  background: color-mix(in srgb, var(--surface-solid) 76%, transparent);
  box-shadow:
    inset 0 1px 1.5px rgb(255 255 255 / 92%),
    inset 0 -1px 2px rgb(255 255 255 / 42%),
    0 12px 32px -10px rgb(15 23 42 / 20%),
    0 2px 8px -2px rgb(15 23 42 / 10%);
  backdrop-filter: saturate(185%) blur(24px);
  -webkit-backdrop-filter: saturate(185%) blur(24px);
}
:root[data-theme='dark'] .tabbar {
  border-color: rgb(255 255 255 / 14%);
  background: color-mix(in srgb, var(--surface-raised) 72%, transparent);
  box-shadow:
    inset 0 1px 1px rgb(255 255 255 / 22%),
    inset 0 -1px 2px rgb(255 255 255 / 6%),
    0 14px 36px -8px rgb(0 0 0 / 58%),
    0 2px 8px rgb(0 0 0 / 32%);
}
.tab-pill {
  position: absolute;
  top: 4px;
  bottom: 4px;
  left: 4px;
  z-index: 0;
  width: calc((100% - 8px) / var(--tab-count, 5));
  transform: translateX(calc(var(--active-tab, 0) * 100%));
  border-radius: 999px;
  background: color-mix(in srgb, var(--accent) 13%, color-mix(in srgb, var(--surface-solid) 68%, transparent));
  box-shadow:
    inset 0 1px 1px rgb(255 255 255 / 72%),
    0 2px 8px -3px color-mix(in srgb, var(--accent) 28%, transparent);
  pointer-events: none;
  transition: transform 0.34s var(--ease-spring);
}
:root[data-theme='dark'] .tab-pill {
  background: color-mix(in srgb, var(--accent) 20%, rgb(255 255 255 / 6%));
  box-shadow:
    inset 0 1px 1px rgb(255 255 255 / 16%),
    0 2px 10px -3px rgb(0 0 0 / 36%);
}
.tab {
  position: relative;
  z-index: 1;
  display: flex;
  flex-direction: column;
  align-items: center;
  justify-content: center;
  gap: 2px;
  min-width: 0;
  height: 50px;
  border-radius: 999px;
  color: var(--text-2);
  font-size: 10.5px;
  font-weight: 500;
  transition: color 0.18s var(--ease-out);
  touch-action: manipulation;
}
.tab svg {
  width: 19px;
  height: 19px;
  transition: transform 0.2s var(--ease-out);
}
.tab.on {
  color: var(--accent);
  background: transparent;
  font-weight: 600;
  box-shadow: none;
}
.tab.on svg {
  transform: scale(1.06);
}
.tab:active svg {
  transform: scale(0.92);
}
.sheet-wrap {
  position: fixed;
  inset: 0;
  z-index: 60;
  background: var(--overlay);
  display: flex;
  align-items: flex-end;
}
.sheet {
  width: 100%;
  max-height: 82dvh;
  display: flex;
  flex-direction: column;
  border-radius: 24px 24px 0 0;
  background: var(--popover);
  border: 1px solid color-mix(in srgb, var(--glass-border) 88%, transparent);
  border-bottom: 0;
  box-shadow: var(--shadow-lg), var(--glass-specular);
  padding-bottom: env(safe-area-inset-bottom);
}
.sheet-head {
  position: relative;
  display: flex;
  align-items: center;
  justify-content: center;
  height: 48px;
  flex-shrink: 0;
  font-weight: 650;
}
.grabber {
  position: absolute;
  top: 8px;
  width: 40px;
  height: 5px;
  border-radius: 999px;
  background: color-mix(in srgb, var(--accent) 62%, var(--text-3));
}
.close {
  position: absolute;
  right: 12px;
  width: 44px;
  height: 44px;
  border-radius: 12px;
  display: grid;
  place-items: center;
  background: color-mix(in srgb, var(--accent-soft) 72%, var(--fill-2));
  color: var(--text-2);
}
.close svg {
  width: 15px;
  height: 15px;
}
.sheet-body {
  overflow-y: auto;
  padding: 0 14px 18px;
}
.sheet-appearance {
  display: flex;
  align-items: center;
  flex-wrap: wrap;
  gap: 10px;
  min-width: 0;
  padding: 10px 4px 2px;
  border-bottom: 0.5px solid var(--accent-line);
}
.mode-chip { display:inline-flex; align-items:center; justify-content:center; gap:5px; min-height:44px; padding:0 10px; border:1px solid var(--border); border-radius:999px; color:var(--text-2); background:var(--fill-2); font-size:12px; white-space:nowrap; }
.mode-chip svg { width:14px; height:14px; }
.appearance-label {
  flex: 0 0 auto;
  color: var(--text-2);
  font-size: 12px;
  font-weight: 600;
}
.sheet-appearance :deep(*) {
  min-width: 0;
  max-width: 100%;
}
.sheet-appearance :deep(.palette-picker) {
  flex: 1 1 220px;
}
.sheet-appearance :deep(.inline-options) {
  width: 100%;
}
.sheet-section {
  padding-top: 4px;
}
.section-label {
  margin: 12px 4px 8px;
  color: var(--text-2);
  font-size: 12px;
  font-weight: 650;
  letter-spacing: 0.01em;
}
.nav-group + .nav-group {
  margin-top: 6px;
}
.g-label {
  margin: 8px 4px 6px;
  font-size: 12px;
  font-weight: 600;
  color: var(--text-3);
}
.advanced-section {
  margin-top: 12px;
  border-top: 0.5px solid var(--hairline);
}
.section-toggle {
  display: flex;
  align-items: center;
  justify-content: space-between;
  width: 100%;
  min-height: 40px;
  padding: 0 4px;
  color: var(--text-2);
  text-align: left;
}
.section-toggle .section-label {
  margin: 0;
}
.section-meta {
  display: inline-flex;
  align-items: center;
  gap: 5px;
  color: var(--text-3);
  font-size: 11px;
}
.section-meta svg {
  width: 15px;
  height: 15px;
  transition: transform 0.2s var(--ease-out);
}
.section-meta svg.open {
  transform: rotate(180deg);
}
.grid {
  display: grid;
  grid-template-columns: repeat(auto-fill, minmax(76px, 1fr));
  gap: 8px;
}
.cell {
  display: flex;
  flex-direction: column;
  align-items: center;
  gap: 6px;
  padding: 10px 4px;
  min-height: 44px;
  border-radius: 16px;
  color: var(--text);
  background: color-mix(in srgb, var(--accent-soft) 58%, var(--fill-3));
  position: relative;
}
.cell-ic {
  display: grid;
  place-items: center;
  width: 36px;
  height: 36px;
  border-radius: 10px;
  background: var(--surface-solid);
  box-shadow: var(--shadow-sm), 0 0 0 0.5px var(--border);
}
.cell-ic svg {
  width: 19px;
  height: 19px;
}
.cell-label {
  font-size: 11.5px;
  text-align: center;
}
.sheet-enter-active,
.sheet-leave-active {
  transition: opacity 0.25s;
}
.sheet-enter-active .sheet,
.sheet-leave-active .sheet {
  transition: transform 0.34s var(--ease-spring);
}
.sheet-enter-from,
.sheet-leave-to {
  opacity: 0;
}
.sheet-enter-from .sheet,
.sheet-leave-to .sheet {
  transform: translateY(100%);
}
@media (prefers-reduced-motion: reduce) {
  .tab,
  .tab svg,
  .tab-pill,
  .sheet-enter-active,
  .sheet-leave-active,
  .sheet-enter-active .sheet,
  .sheet-leave-active .sheet {
    transition: none;
  }
}
@media (prefers-reduced-transparency: reduce) {
  .tabbar {
    background: var(--surface-solid);
    backdrop-filter: none;
    -webkit-backdrop-filter: none;
  }
  .sheet-wrap {
    background: var(--overlay);
  }
  .sheet {
    background: var(--surface-solid);
    backdrop-filter: none;
    -webkit-backdrop-filter: none;
  }
}
</style>
