<script setup lang="ts">
import { computed, onBeforeUnmount, onMounted, ref, watch } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { Eye, EyeOff, Info, LogOut, Monitor, MonitorSmartphone, Moon, Search, SlidersHorizontal, Sun, SunMoon, UserRound } from '@lucide/vue'
import { connectEvents, eventLink } from '@/api/events'
import { logout, session } from '@/stores/session'
import { refreshSystem, system } from '@/stores/system'
import { refreshCatalog } from '@/stores/catalog'
import { currentCharacterThemeOption, setMode, setPrivacy, setTheme, ui, type ThemePref } from '@/stores/ui'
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
const authLabel = computed(() => {
  const m = session.summary?.authMethod
  return m === 'managementKey' ? '管理密钥登录' : '已登录'
})
const linkTone = computed(() => (eventLink.state === 'open' ? 'green' : eventLink.state === 'retrying' ? 'orange' : 'gray'))

function onDoc(e: MouseEvent): void {
  if (menuOpen.value && menuRef.value && !menuRef.value.contains(e.target as Node)) menuOpen.value = false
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
function toggleMode(): void { setMode(ui.isExpert ? 'simple' : 'expert') }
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

    <div class="connection-wrap">
    <button ref="connectionTriggerRef" class="pill" type="button" :title="eventLink.state === 'open' ? '实时连接正常' : '实时连接中断'" :aria-expanded="connectionOpen" aria-haspopup="dialog" :aria-controls="connectionOpen ? 'topbar-connection-pop' : undefined" @click="connectionOpen = !connectionOpen">
      <StatusDot :tone="linkTone" :pulse="eventLink.state === 'open'" :size="6" />
      <span class="seg"><span class="k">连接</span><span class="v">{{ eventLink.state === 'open' ? '正常' : '检查中' }}</span></span>
      <span v-if="system.overview?.update?.available" class="seg hide-md">
        <span class="v upd">有新版本 {{ system.overview.update.latestVersion }}</span>
      </span>
    </button>
    <div v-if="connectionOpen" id="topbar-connection-pop" class="connection-pop glass" role="dialog" aria-label="连接状态">
      <p class="connection-title"><Info /> 连接状态</p>
      <span class="seg"><span class="k">端口</span><span class="v num">{{ system.overview?.listeners.port ?? '—' }}</span></span>
      <span class="seg"><span class="k">调度</span><LbModeMenu align="center" /></span>
      <button v-if="system.overview?.publicIp" class="seg link" title="网络设置" @click="goPage('/network')"><span class="k">出口 IP</span><span class="v num">{{ system.overview.publicIp }}</span></button>
      <button v-if="eventLink.state !== 'open'" class="connection-retry" type="button" :disabled="retryingConnection" @click="retryConnection">{{ retryingConnection ? '正在重试…' : '立即重试' }}</button>
    </div>
    </div>

    <div class="right">
      <button
        class="privacy"
        :class="{ on: ui.privacy }"
        role="switch"
        aria-label="隐私模式"
        :aria-checked="ui.privacy"
        :title="ui.privacy ? '隐私模式已开启：邮箱、手机号、API Key、IP 地址已脱敏。点击关闭' : '开启隐私模式：脱敏邮箱、手机号、API Key、IP 地址'"
        @click="setPrivacy(!ui.privacy)"
      >
        <EyeOff v-if="ui.privacy" />
        <Eye v-else />
        <span class="privacy-text">隐私</span>
      </button>
      <button class="mode-pill" type="button" :aria-pressed="ui.isExpert" :title="ui.isExpert ? '专家模式' : '极简模式'" @click="toggleMode"><SlidersHorizontal /><span class="mode-text">{{ ui.isExpert ? '专家' : '极简' }}</span></button>
      <button class="search" aria-label="打开搜索" @click="ui.paletteOpen = true">
        <Search />
        <span class="search-text">搜索</span>
        <kbd>{{ isMac ? '⌘' : 'Ctrl' }} K</kbd>
      </button>
      <NotificationBell />
      <PalettePicker class="topbar-palette" mode="popover" align="right" compact />
      <div ref="menuRef" class="menu-wrap">
        <button ref="menuTriggerRef" type="button" class="avatar" :class="{ on: menuOpen }" aria-label="账户菜单" aria-haspopup="dialog" :aria-controls="menuOpen ? 'topbar-account-menu' : undefined" :aria-expanded="menuOpen" @click="menuOpen = !menuOpen">
          <img v-if="characterThemeArt.thumb" class="avatar-character" :src="characterThemeArt.thumb" :alt="`${characterTheme.name} 头像`" />
          <UserRound v-else class="avatar-ic" :class="{ 'classic-avatar-ic': characterTheme.category === 'classic' }" />
          <component v-if="!characterThemeArt.thumb" :is="themeIcon" class="avatar-theme" aria-hidden="true" />
        </button>
        <Transition name="pop">
          <div v-if="menuOpen" id="topbar-account-menu" class="menu glass" role="dialog" aria-label="账户菜单">
            <div class="menu-head">
              <p class="menu-title">管理员</p>
              <p class="menu-sub">{{ authLabel }}</p>
              <p v-if="session.summary" class="menu-sub">会话有效至 {{ dateTime(session.summary.idleExpiresAt) }}</p>
            </div>
            <div class="menu-sec">
              <p id="topbar-theme-label" class="menu-label"><Monitor /> 外观</p>
              <Segmented aria-labelledby="topbar-theme-label" :model-value="ui.theme" :options="themeOptions" size="sm" @update:model-value="setTheme" />
            </div>
            <div class="menu-sec palette-sec">
              <p class="menu-label">主题配色</p>
              <PalettePicker mode="inline" compact />
            </div>
            <button class="menu-item" @click="goDevices"><MonitorSmartphone /> 登录设备</button>
            <button class="menu-item danger" @click="signOut"><LogOut /> 退出登录</button>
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
  padding: 0 14px 0 20px;
  flex-shrink: 0;
  background: color-mix(in srgb, var(--glass-bg) 86%, var(--topbar));
  border-bottom: 1px solid color-mix(in srgb, var(--glass-border) 82%, var(--border-strong));
  box-shadow: var(--glass-specular), var(--shadow-sm);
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
  font-size: 14px;
  font-weight: 650;
  letter-spacing: -0.01em;
  white-space: nowrap;
  overflow: hidden;
  text-overflow: ellipsis;
}
.pill {
  display: flex;
  align-items: center;
  gap: 10px;
  height: 34px;
  padding: 0 12px;
  border-radius: 999px;
  background: color-mix(in srgb, var(--rome-glass) 72%, var(--fill-3));
  border: 1px solid color-mix(in srgb, var(--glass-border) 88%, transparent);
  box-shadow: var(--glass-specular);
  font-size: 12px;
  white-space: nowrap;
  flex-shrink: 1;
  min-width: 0;
  overflow: hidden;
}
.connection-wrap { position:relative; min-width:0; }
.connection-pop { position:absolute; top:calc(100% + 8px); right:0; z-index:30; display:flex; flex-direction:column; gap:10px; width:220px; padding:12px; border:1px solid var(--glass-border); border-radius:14px; box-shadow:var(--shadow-lg); }
.connection-title { display:flex; align-items:center; gap:6px; padding-bottom:8px; border-bottom:1px solid var(--hairline); font-size:12px; font-weight:650; }
.connection-title svg { width:14px; height:14px; color:var(--accent); }
.connection-pop .seg { justify-content:space-between; padding:0; border:0; }
.connection-retry { align-self: stretch; min-height: 32px; padding: 0 10px; border: 1px solid var(--accent-line); border-radius: 9px; color: var(--text-inverse); background: var(--accent); font-size: 12px; font-weight: 600; }
.connection-retry:hover:not(:disabled) { filter: brightness(1.06); }
.connection-retry:disabled { opacity: 0.65; cursor: wait; }
.mode-pill { display:flex; align-items:center; gap:5px; height:34px; padding:0 9px; border:1px solid color-mix(in srgb, var(--glass-border) 88%, transparent); border-radius:999px; color:var(--text-2); background:color-mix(in srgb, var(--glass-bg) 72%, var(--fill-2)); box-shadow:var(--glass-specular); font-size:12px; white-space:nowrap; }
.mode-pill:hover { color:var(--text); border-color:var(--accent-line); background:var(--accent-soft); }
.mode-pill svg { width:14px; height:14px; }
.seg.link {
  border-radius: 0;
}
.seg.link:hover .v {
  color: var(--accent);
}
.seg {
  display: inline-flex;
  align-items: baseline;
  gap: 5px;
  min-width: 0;
}
.seg + .seg {
  padding-left: 10px;
  border-left: 0.5px solid var(--border-strong);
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
.upd {
  color: var(--green);
}
.right {
  display: flex;
  align-items: center;
  justify-content: flex-end;
  gap: 8px;
  flex: 0 0 auto;
  min-width: 0;
}
.topbar-palette {
  flex: 0 0 auto;
}
.topbar-palette :deep(.palette-trigger) {
  height: 34px;
  min-height: 34px;
  padding: 0 9px 0 7px;
  border: 1px solid color-mix(in srgb, var(--glass-border) 88%, transparent);
  background: color-mix(in srgb, var(--glass-bg) 72%, var(--fill-2));
  box-shadow: var(--glass-specular);
}
.privacy {
  display: flex;
  align-items: center;
  gap: 5px;
  height: 34px;
  padding: 0 9px;
  border-radius: 999px;
  color: var(--text-2);
  font-size: 12px;
  white-space: nowrap;
  flex-shrink: 0;
  background: color-mix(in srgb, var(--glass-bg) 72%, var(--fill-2));
  border: 1px solid color-mix(in srgb, var(--glass-border) 88%, transparent);
  box-shadow: var(--glass-specular);
  transition: background 0.18s, color 0.18s, transform 0.18s var(--ease-out), box-shadow 0.18s;
}
.privacy:hover {
  background: var(--fill);
}
.privacy.on {
  color: var(--text-inverse);
  background: var(--accent);
  box-shadow: var(--glass-specular);
}
.privacy:active,
.search:active,
.avatar:active {
  transform: scale(0.94);
}
.privacy svg {
  width: 14px;
  height: 14px;
}
.search {
  display: flex;
  align-items: center;
  gap: 7px;
  height: 34px;
  padding: 0 7px 0 11px;
  border-radius: 999px;
  white-space: nowrap;
  flex-shrink: 0;
  background: color-mix(in srgb, var(--glass-bg) 72%, var(--fill-2));
  border: 1px solid color-mix(in srgb, var(--glass-border) 88%, transparent);
  box-shadow: var(--glass-specular);
  color: var(--text-2);
  font-size: 12px;
  transition: background 0.18s, color 0.18s, transform 0.18s var(--ease-out), box-shadow 0.18s;
}
.search:hover {
  background: var(--fill);
  color: var(--text);
  box-shadow: var(--glass-specular), inset 0 0 0 0.5px var(--border-strong);
}
.search svg {
  width: 13px;
  height: 13px;
}
.search-text {
  min-width: 56px;
  text-align: left;
}
kbd {
  white-space: nowrap;
  padding: 1px 5px;
  border-radius: 999px;
  background: color-mix(in srgb, var(--accent-soft) 82%, var(--surface-raised));
  border: 1px solid var(--accent-line);
  font-size: 10.5px;
  color: var(--text-2);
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
  background: color-mix(in srgb, var(--glass-bg) 68%, var(--fill-2));
  box-shadow: var(--glass-specular), inset 0 0 0 0.5px var(--glass-border);
  transition: box-shadow 0.15s, background 0.15s;
}
.avatar-ic {
  width: 18px;
  height: 18px;
}
.avatar-character {
  width: 24px;
  height: 24px;
  border-radius: 50%;
  object-fit: cover;
  border: 1.5px solid color-mix(in srgb, var(--accent) 72%, var(--glass-border));
  box-shadow: 0 0 0 2px color-mix(in srgb, var(--accent-soft) 78%, transparent), 0 1px 5px color-mix(in srgb, var(--accent) 28%, transparent);
}
.classic-avatar-ic {
  width: 19px;
  height: 19px;
  padding: 3px;
  border: 1px solid color-mix(in srgb, var(--accent-line) 78%, var(--glass-border));
  border-radius: 50%;
  color: var(--accent);
  filter: drop-shadow(0 0 4px color-mix(in srgb, var(--accent) 28%, transparent));
}
[data-character="minimal"] .classic-avatar-ic {
  filter: none;
  box-shadow: none;
}
[data-palette="snow"] .topbar {
  border-bottom-color: color-mix(in srgb, var(--border-strong) 88%, var(--glass-border));
}
[data-palette="snow"] .pill,
[data-palette="snow"] .mode-pill,
[data-palette="snow"] .topbar-palette :deep(.palette-trigger) {
  border-color: color-mix(in srgb, var(--border-strong) 78%, var(--glass-border));
}
.avatar.on,
.avatar:hover {
  box-shadow: 0 0 0 3px var(--accent-soft);
}
.avatar-theme {
  position: absolute;
  right: -3px;
  bottom: -3px;
  width: 13px;
  height: 13px;
  padding: 2px;
  border-radius: 50%;
  background: var(--glass-bg-strong);
  color: var(--text-2);
  box-shadow: var(--glass-specular), 0 0 0 0.5px var(--glass-border);
}
.menu {
  position: absolute;
  right: 0;
  top: calc(100% + 8px);
  width: 252px;
  padding: 6px;
  border-radius: var(--radius-md);
  background: color-mix(in srgb, var(--glass-bg-strong) 90%, var(--popover));
  border: 0.5px solid var(--glass-border);
  box-shadow: var(--shadow-lg), var(--glass-specular);
  backdrop-filter: var(--glass-blur);
  -webkit-backdrop-filter: var(--glass-blur);
  max-width: min(252px, calc(100vw - 24px));
  z-index: 40;
}
.menu-head {
  padding: 8px 10px 10px;
  border-bottom: 0.5px solid var(--hairline);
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
  padding: 10px;
  border-bottom: 0.5px solid var(--hairline);
}
.palette-sec {
  align-items: center;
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
.menu-item {
  display: flex;
  align-items: center;
  gap: 8px;
  width: 100%;
  height: 32px;
  margin-top: 4px;
  padding: 0 10px;
  border-radius: 6px;
  font-size: 13px;
  text-align: left;
}
.menu-item:hover {
  background: color-mix(in srgb, var(--accent-soft) 72%, var(--fill-2));
  box-shadow: inset 0 0 0 1px var(--accent-line);
}
.menu-item.danger {
  color: var(--red);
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
  .pop-leave-active {
    transition: none;
  }
}
@media (max-width: 1279px) {
  .hide-lg {
    display: none;
  }
}
@media (max-width: 1150px) {
  .topbar {
    gap: 8px;
    padding-inline: 12px 10px;
  }
  .pill {
    gap: 7px;
    padding-inline: 9px;
  }
  .pill .hide-md {
    display: none;
  }
  .seg + .seg {
    padding-left: 7px;
  }
}
@media (max-width: 1023px) {
  .hide-md {
    display: none;
  }
  .search-text,
  .privacy-text,
  .mode-text,
  .search kbd {
    display: none;
  }
  .search,
  .privacy,
  .mode-pill {
    width: 34px;
    height: 34px;
    padding: 0;
    gap: 0;
    justify-content: center;
    border-radius: 999px;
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
    padding: 0 12px;
    padding-top: env(safe-area-inset-top);
    height: calc(var(--topbar-h) + env(safe-area-inset-top));
  }
  .mobile-mark {
    display: inline-grid;
  }
  .pill {
    display: none;
  }
  .left,
  .right {
    flex: 0 1 auto;
  }
  .title {
    max-width: min(42vw, 220px);
  }
  .privacy,
  .search,
  .avatar {
    position: relative;
  }
  .privacy::after,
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
  .topbar {
    background: var(--surface-solid);
    backdrop-filter: none;
    -webkit-backdrop-filter: none;
  }
}
</style>
