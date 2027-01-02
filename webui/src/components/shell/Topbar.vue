<script setup lang="ts">
import { computed, onBeforeUnmount, onMounted, ref, watch } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { Eye, EyeOff, Info, LogOut, Monitor, MonitorSmartphone, Moon, Search, SlidersHorizontal, Sun, SunMoon, UserRound } from '@lucide/vue'
import { connectEvents, eventLink } from '@/api/events'
import { logout, session } from '@/stores/session'
import { refreshSystem, system } from '@/stores/system'
import { refreshCatalog } from '@/stores/catalog'
import { currentCharacterThemeOption, setMode, setPrivacy, setTheme, ui, type ThemePref, type UiMode } from '@/stores/ui'
import { dateTime } from '@/utils/format'
import { routeTitle } from '@/router'
import { goPage } from '@/links'
import LbModeMenu from '@/components/LbModeMenu.vue'
import BrandMark from './BrandMark.vue'
import NotificationBell from './NotificationBell.vue'
import PalettePicker from '@/components/PalettePicker.vue'
import StatusDot from '@/components/ui/StatusDot.vue'
import Segmented from '@/components/ui/Segmented.vue'
import { CHARACTER_THEME_ART } from '@/assets/characters'

const route = useRoute()
const router = useRouter()
const menuOpen = ref(false)
const menuRef = ref<HTMLElement | null>(null)
const menuTriggerRef = ref<HTMLButtonElement | null>(null)
const connectionOpen = ref(false)
const connectionRef = ref<HTMLElement | null>(null)
const connectionTriggerRef = ref<HTMLButtonElement | null>(null)
const retryingConnection = ref(false)

const title = computed(() => routeTitle(route))
const isMac = /Mac|iPhone|iPad/.test(navigator.platform || navigator.userAgent)
const themeIcon = computed(() => (ui.theme === 'auto' ? SunMoon : ui.theme === 'dark' ? Moon : Sun))
const characterTheme = computed(() => currentCharacterThemeOption())
const characterThemeArt = computed(() => CHARACTER_THEME_ART[ui.character])
const themeOptions: { value: ThemePref; label: string }[] = [
  { value: 'auto', label: '自动' },
  { value: 'light', label: '浅色' },
  { value: 'dark', label: '深色' },
]
const modeOptions: { value: UiMode; label: string }[] = [
  { value: 'simple', label: '极简' },
  { value: 'expert', label: '完整' },
]
const authLabel = computed(() => {
  const m = session.summary?.authMethod
  return m === 'managementKey' ? '管理密钥登录' : '已登录'
})
const linkTone = computed(() => (eventLink.state === 'open' ? 'green' : eventLink.state === 'retrying' ? 'orange' : 'gray'))

function onDoc(e: MouseEvent): void {
  const target = e.target as Node
  if (menuOpen.value && menuRef.value && !menuRef.value.contains(target)) menuOpen.value = false
  if (connectionOpen.value && connectionRef.value && !connectionRef.value.contains(target)) connectionOpen.value = false
}
function closeMenuOnEscape(e: KeyboardEvent): void {
  if (menuOpen.value && !ui.paletteOpen && !e.defaultPrevented && !e.isComposing && e.keyCode !== 229 && e.key === 'Escape') {
    e.preventDefault()
    e.stopImmediatePropagation()
    menuOpen.value = false
    menuTriggerRef.value?.focus()
  }
}
function closeConnectionOnEscape(e: KeyboardEvent): void {
  if (connectionOpen.value && !e.defaultPrevented && !e.isComposing && e.keyCode !== 229 && e.key === 'Escape') {
    e.preventDefault()
    e.stopImmediatePropagation()
    connectionOpen.value = false
    connectionTriggerRef.value?.focus()
  }
}
watch(() => ui.paletteOpen, (open) => {
  if (open && menuOpen.value) menuOpen.value = false
})
onMounted(() => document.addEventListener('mousedown', onDoc))
onMounted(() => document.addEventListener('keydown', closeMenuOnEscape))
onMounted(() => document.addEventListener('keydown', closeConnectionOnEscape))
onBeforeUnmount(() => {
  document.removeEventListener('mousedown', onDoc)
  document.removeEventListener('keydown', closeMenuOnEscape)
  document.removeEventListener('keydown', closeConnectionOnEscape)
})

async function signOut(): Promise<void> {
  menuOpen.value = false
  await logout()
  router.replace({ name: 'login' })
}

function goDevices(): void {
  menuOpen.value = false
  router.push('/devices')
}

function goAppearance(): void {
  menuOpen.value = false
  goPage('/settings?section=appearance')
}

async function retryConnection(): Promise<void> {
  if (retryingConnection.value) return
  retryingConnection.value = true
  if (eventLink.state !== 'open') connectEvents()
  try {
    await Promise.allSettled([refreshSystem(), refreshCatalog(true)])
  } finally {
    retryingConnection.value = false
  }
}
</script>

<template>
  <header class="topbar glass">
    <div class="left">
      <BrandMark class="mobile-mark" :size="24" />
      <h1 class="title">{{ title }}</h1>
    </div>

    <div class="right">
      <div ref="connectionRef" class="connection-wrap">
        <button
          ref="connectionTriggerRef"
          class="conn-btn"
          :class="{ on: connectionOpen }"
          type="button"
          :title="eventLink.state === 'open' ? '实时连接正常' : '实时连接中断'"
          :aria-expanded="connectionOpen"
          aria-haspopup="dialog"
          :aria-controls="connectionOpen ? 'topbar-connection-pop' : undefined"
          @click="connectionOpen = !connectionOpen"
        >
          <StatusDot :tone="linkTone" :pulse="eventLink.state === 'open'" :size="6" />
          <span class="conn-label">{{ eventLink.state === 'open' ? '连接正常' : '检查中' }}</span>
          <span v-if="system.overview?.update?.available" class="conn-upd hide-md">有新版本 {{ system.overview.update.latestVersion }}</span>
        </button>
        <div v-if="connectionOpen" id="topbar-connection-pop" class="connection-pop glass" role="dialog" aria-label="连接状态">
          <p class="connection-title"><Info /> 连接状态</p>
          <span class="seg"><span class="k">端口</span><span class="v num">{{ system.overview?.listeners.port ?? '—' }}</span></span>
          <span class="seg"><span class="k">调度</span><LbModeMenu align="center" /></span>
          <button v-if="system.overview?.publicIp" class="seg link" type="button" title="网络设置" @click="goPage('/network')"><span class="k">出口 IP</span><span class="v num">{{ system.overview.publicIp }}</span></button>
          <button v-if="eventLink.state !== 'open'" class="connection-retry" type="button" :disabled="retryingConnection" @click="retryConnection">{{ retryingConnection ? '正在重试…' : '立即重试' }}</button>
        </div>
      </div>

      <button class="search" type="button" aria-label="打开搜索" @click="ui.paletteOpen = true">
        <Search />
        <span class="search-text">搜索</span>
        <kbd>{{ isMac ? '⌘' : 'Ctrl' }} K</kbd>
      </button>

      <NotificationBell />

      <PalettePicker class="topbar-palette" mode="popover" align="right" compact />

      <div ref="menuRef" class="menu-wrap">
        <button
          ref="menuTriggerRef"
          type="button"
          class="avatar"
          :class="{ on: menuOpen, 'privacy-active': ui.privacy }"
          :aria-label="ui.privacy ? '账户菜单（隐私模式已开启）' : '账户菜单'"
          :title="ui.privacy ? '账户菜单 · 隐私模式已开启' : '账户菜单'"
          aria-haspopup="dialog"
          :aria-controls="menuOpen ? 'topbar-account-menu' : undefined"
          :aria-expanded="menuOpen"
          @click="menuOpen = !menuOpen"
        >
          <img v-if="characterThemeArt.thumb" class="avatar-character" :src="characterThemeArt.thumb" :alt="`${characterTheme.name} 头像`" />
          <UserRound v-else class="avatar-ic" :class="{ 'classic-avatar-ic': characterTheme.category === 'classic' }" />
          <component v-if="!characterThemeArt.thumb" :is="themeIcon" class="avatar-theme" aria-hidden="true" />
          <span v-if="ui.privacy" class="avatar-privacy-dot" aria-hidden="true" />
        </button>
        <Transition name="pop">
          <div v-if="menuOpen" id="topbar-account-menu" class="menu glass" role="dialog" aria-label="账户菜单">
            <div class="menu-head">
              <p class="menu-title">管理员</p>
              <p class="menu-sub">{{ authLabel }}</p>
              <p v-if="session.summary" class="menu-sub">会话有效至 {{ dateTime(session.summary.idleExpiresAt) }}</p>
            </div>
            <div class="menu-sec">
              <p id="topbar-privacy-label" class="menu-label">
                <EyeOff v-if="ui.privacy" />
                <Eye v-else />
                隐私模式
              </p>
              <button
                type="button"
                class="menu-switch"
                :class="{ on: ui.privacy }"
                role="switch"
                aria-labelledby="topbar-privacy-label"
                :aria-checked="ui.privacy"
                :title="ui.privacy ? '隐私模式已开启：邮箱、手机号、API Key、IP 地址已脱敏。点击关闭' : '开启隐私模式：脱敏邮箱、手机号、API Key、IP 地址'"
                @click="setPrivacy(!ui.privacy)"
              >
                <span class="menu-switch-thumb" aria-hidden="true" />
              </button>
            </div>
            <div class="menu-sec">
              <p id="topbar-mode-label" class="menu-label"><SlidersHorizontal /> 界面模式</p>
              <Segmented aria-labelledby="topbar-mode-label" :model-value="ui.mode" :options="modeOptions" size="sm" @update:model-value="setMode" />
            </div>
            <div class="menu-sec">
              <p id="topbar-theme-label" class="menu-label"><Monitor /> 外观</p>
              <Segmented aria-labelledby="topbar-theme-label" :model-value="ui.theme" :options="themeOptions" size="sm" @update:model-value="setTheme" />
            </div>
            <div class="menu-sec palette-sec">
              <div class="palette-head">
                <p class="menu-label">外观配色</p>
                <button type="button" class="palette-more" @click="goAppearance">{{ characterTheme.shortName }} · 更多</button>
              </div>
              <PalettePicker mode="inline" compact />
            </div>
            <button type="button" class="menu-item" @click="goDevices"><MonitorSmartphone /> 登录设备</button>
            <button type="button" class="menu-item danger" @click="signOut"><LogOut /> 退出登录</button>
          </div>
        </Transition>
      </div>
    </div>
  </header>
</template>

<style scoped>
.topbar {
  position: sticky;
  top: 0;
  z-index: 20;
  display: flex;
  align-items: center;
  gap: 12px;
  height: var(--topbar-h);
  padding: 0 16px 0 20px;
  flex-shrink: 0;
  background: color-mix(in srgb, var(--topbar) 86%, transparent);
  border-bottom: 1px solid var(--hairline);
  box-shadow: none;
  backdrop-filter: saturate(180%) blur(20px);
  -webkit-backdrop-filter: saturate(180%) blur(20px);
  isolation: isolate;
}
.left {
  display: flex;
  align-items: center;
  gap: 10px;
  min-width: 0;
  flex: 1;
}
.mobile-mark {
  display: none;
}
.title {
  font-size: 13.5px;
  font-weight: 600;
  color: var(--text-2);
  letter-spacing: -0.01em;
  white-space: nowrap;
  overflow: hidden;
  text-overflow: ellipsis;
}
.right {
  display: flex;
  align-items: center;
  justify-content: flex-end;
  gap: 6px;
  flex: 0 0 auto;
  min-width: 0;
}
.right :deep(.bell) {
  width: 32px;
  height: 32px;
  border-radius: 9px;
  background: transparent;
  box-shadow: none;
}
.right :deep(.bell:hover),
.right :deep(.bell.on) {
  background: color-mix(in srgb, var(--fill-2) 86%, transparent);
  color: var(--text);
}
.connection-wrap {
  position: relative;
  min-width: 0;
}
.conn-btn {
  display: inline-flex;
  align-items: center;
  gap: 7px;
  height: 32px;
  padding: 0 9px;
  border: 0;
  border-radius: 9px;
  background: transparent;
  color: var(--text-2);
  font-size: 12px;
  white-space: nowrap;
  transition: background 0.16s ease, color 0.16s ease;
}
.conn-btn:hover,
.conn-btn.on {
  background: color-mix(in srgb, var(--fill-2) 86%, transparent);
  color: var(--text);
}
.conn-label {
  font-weight: 500;
}
.conn-upd {
  padding-left: 7px;
  border-left: 1px solid var(--hairline);
  color: var(--green);
  font-weight: 500;
}
.connection-pop {
  position: absolute;
  top: calc(100% + 8px);
  right: 0;
  z-index: 30;
  display: flex;
  flex-direction: column;
  gap: 10px;
  width: 224px;
  padding: 12px;
  border: 1px solid var(--hairline);
  border-radius: 14px;
  background: color-mix(in srgb, var(--glass-bg-strong) 92%, var(--popover));
  box-shadow: var(--shadow-lg);
}
.connection-title {
  display: flex;
  align-items: center;
  gap: 6px;
  padding-bottom: 8px;
  border-bottom: 1px solid var(--hairline);
  font-size: 12px;
  font-weight: 650;
}
.connection-title svg {
  width: 14px;
  height: 14px;
  color: var(--accent);
}
.seg {
  display: inline-flex;
  align-items: baseline;
  justify-content: space-between;
  gap: 8px;
  min-width: 0;
  font-size: 12px;
}
.seg.link:hover .v {
  color: var(--accent);
}
.k {
  color: var(--text-3);
}
.v {
  color: var(--text);
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
}
.connection-retry {
  align-self: stretch;
  min-height: 32px;
  padding: 0 10px;
  border: 1px solid var(--accent-line);
  border-radius: 9px;
  color: var(--text-inverse);
  background: var(--accent);
  font-size: 12px;
  font-weight: 600;
}
.connection-retry:hover:not(:disabled) {
  filter: brightness(1.06);
}
.connection-retry:disabled {
  opacity: 0.65;
  cursor: wait;
}
.search {
  display: inline-flex;
  align-items: center;
  gap: 7px;
  height: 32px;
  padding: 0 7px 0 9px;
  border: 0;
  border-radius: 9px;
  white-space: nowrap;
  flex-shrink: 0;
  background: transparent;
  color: var(--text-2);
  font-size: 12px;
  transition: background 0.16s ease, color 0.16s ease, transform 0.16s var(--ease-out);
}
.search:hover {
  background: color-mix(in srgb, var(--fill-2) 86%, transparent);
  color: var(--text);
}
.search:active,
.avatar:active {
  transform: scale(0.95);
}
.search svg {
  width: 14px;
  height: 14px;
}
.search-text {
  text-align: left;
}
kbd {
  white-space: nowrap;
  padding: 1px 5px;
  border-radius: 5px;
  background: color-mix(in srgb, var(--fill-2) 88%, transparent);
  border: 1px solid var(--hairline);
  font-size: 10.5px;
  color: var(--text-3);
}
.topbar-palette {
  flex: 0 0 auto;
}
.topbar-palette :deep(.palette-trigger) {
  height: 32px;
  min-height: 32px;
  padding: 0 9px 0 7px;
  border-radius: 9px;
  border: 1px solid var(--border);
  background: color-mix(in srgb, var(--surface-solid) 78%, transparent);
  box-shadow: none;
}
.topbar-palette :deep(.palette-trigger:hover),
.topbar-palette :deep(.palette-trigger.active) {
  border-color: var(--border-strong);
  background: var(--surface-solid);
}
:root[data-theme='dark'] .topbar-palette :deep(.palette-trigger) {
  background: color-mix(in srgb, var(--surface-raised) 76%, transparent);
  border-color: rgb(255 255 255 / 12%);
}
.menu-wrap {
  position: relative;
}
.avatar {
  position: relative;
  width: 32px;
  height: 32px;
  border-radius: 50%;
  display: grid;
  place-items: center;
  color: var(--text-2);
  background: transparent;
  transition: box-shadow 0.15s ease, background 0.15s ease, transform 0.16s var(--ease-out);
}
.avatar:hover,
.avatar.on {
  background: color-mix(in srgb, var(--fill-2) 86%, transparent);
  box-shadow: 0 0 0 2px var(--accent-soft);
}
.avatar-ic {
  width: 17px;
  height: 17px;
}
.avatar-character {
  width: 24px;
  height: 24px;
  border-radius: 50%;
  object-fit: cover;
  border: 1px solid var(--hairline);
}
.classic-avatar-ic {
  width: 19px;
  height: 19px;
  padding: 3px;
  border: 1px solid var(--hairline);
  border-radius: 50%;
  color: var(--accent);
}
.avatar-theme {
  position: absolute;
  right: -2px;
  bottom: -2px;
  width: 13px;
  height: 13px;
  padding: 2px;
  border-radius: 50%;
  background: var(--surface-solid);
  color: var(--text-2);
  box-shadow: 0 0 0 1px var(--hairline);
}
.avatar-privacy-dot {
  position: absolute;
  top: 1px;
  right: 1px;
  width: 8px;
  height: 8px;
  border-radius: 50%;
  background: var(--accent);
  box-shadow: 0 0 0 2px var(--surface-solid);
}
.menu {
  position: absolute;
  right: 0;
  top: calc(100% + 8px);
  width: 268px;
  padding: 6px;
  border-radius: 14px;
  background: color-mix(in srgb, var(--glass-bg-strong) 92%, var(--popover));
  border: 1px solid var(--hairline);
  box-shadow: var(--shadow-lg);
  backdrop-filter: var(--glass-blur);
  -webkit-backdrop-filter: var(--glass-blur);
  max-width: min(268px, calc(100vw - 24px));
  z-index: 40;
}
.menu-head {
  padding: 8px 10px 10px;
  border-bottom: 1px solid var(--hairline);
}
.menu-title {
  font-weight: 650;
}
.menu-sub {
  font-size: 11.5px;
  color: var(--text-3);
  margin-top: 2px;
}
.menu-sec {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 8px;
  padding: 9px 10px;
  border-bottom: 1px solid var(--hairline);
}
.palette-sec {
  flex-direction: column;
  align-items: stretch;
  gap: 8px;
}
.palette-head {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 8px;
}
.palette-more {
  font-size: 11.5px;
  font-weight: 500;
  color: var(--accent);
  padding: 2px 6px;
  border-radius: 6px;
  transition: background 0.15s ease;
}
.palette-more:hover {
  background: var(--accent-soft);
}
.palette-sec :deep(.palette-picker) {
  min-width: 0;
}
.menu-label {
  display: flex;
  align-items: center;
  gap: 6px;
  color: var(--text-2);
  font-size: 12px;
}
.menu-label svg,
.menu-item svg {
  width: 14px;
  height: 14px;
}
.menu-switch {
  position: relative;
  display: inline-flex;
  align-items: center;
  width: 36px;
  height: 20px;
  padding: 2px;
  border-radius: 999px;
  background: var(--fill);
  transition: background 0.18s var(--ease-out);
}
.menu-switch.on {
  background: var(--accent);
}
.menu-switch-thumb {
  width: 16px;
  height: 16px;
  border-radius: 50%;
  background: var(--surface-solid);
  box-shadow: 0 1px 3px rgb(0 0 0 / 20%);
  transition: transform 0.18s var(--ease-out);
}
.menu-switch.on .menu-switch-thumb {
  transform: translateX(16px);
}
.menu-item {
  display: flex;
  align-items: center;
  gap: 8px;
  width: 100%;
  height: 34px;
  margin-top: 3px;
  padding: 0 10px;
  border-radius: 8px;
  font-size: 13px;
  text-align: left;
  transition: background 0.15s ease;
}
.menu-item:hover {
  background: color-mix(in srgb, var(--fill-2) 88%, transparent);
}
.menu-item.danger {
  color: var(--red);
}
.menu-item.danger:hover {
  background: color-mix(in srgb, var(--red) 12%, transparent);
}
.pop-enter-active,
.pop-leave-active {
  transition: opacity 0.16s, transform 0.2s var(--ease-out);
  transform-origin: top right;
}
.pop-enter-from,
.pop-leave-to {
  opacity: 0;
  transform: scale(0.96) translateY(-4px);
}
@media (prefers-reduced-motion: reduce) {
  .pop-enter-active,
  .pop-leave-active,
  .menu-switch,
  .menu-switch-thumb,
  .conn-btn,
  .search,
  .avatar {
    transition: none;
  }
}
@media (max-width: 1279px) {
  .hide-lg {
    display: none;
  }
}
@media (max-width: 1023px) {
  .hide-md {
    display: none;
  }
  .search-text,
  .search kbd {
    display: none;
  }
  .search {
    width: 34px;
    height: 34px;
    padding: 0;
    gap: 0;
    justify-content: center;
  }
  .avatar {
    width: 34px;
    height: 34px;
  }
}
@media (max-width: 767px) {
  .topbar {
    position: sticky;
    top: 0;
    z-index: 30;
    gap: 8px;
    padding: 0 12px;
    padding-top: env(safe-area-inset-top);
    height: calc(var(--topbar-h) + env(safe-area-inset-top));
  }
  .mobile-mark {
    display: inline-grid;
    flex-shrink: 0;
  }
  .connection-wrap {
    display: none;
  }
  .left {
    flex: 1;
    min-width: 0;
    gap: 8px;
  }
  .right {
    flex: 0 0 auto;
    gap: 4px;
  }
  .title {
    max-width: none;
    font-size: 15px;
    font-weight: 650;
    color: var(--text);
  }
  .search,
  .avatar {
    position: relative;
  }
  .topbar-palette :deep(.palette-trigger) {
    width: 34px;
    height: 34px;
    min-height: 34px;
    padding: 0;
    justify-content: center;
    gap: 0;
  }
  .topbar-palette :deep(.current-name),
  .topbar-palette :deep(.chevron),
  .topbar-palette :deep(.palette-icon) {
    display: none;
  }
  .search::after,
  .avatar::after {
    content: '';
    position: absolute;
    top: 50%;
    left: 50%;
    width: 40px;
    height: 40px;
    transform: translate(-50%, -50%);
    pointer-events: auto;
  }
}
@media (prefers-reduced-transparency: reduce) {
  .topbar,
  .menu,
  .connection-pop {
    background: var(--surface-solid);
    backdrop-filter: none;
    -webkit-backdrop-filter: none;
  }
}
</style>
