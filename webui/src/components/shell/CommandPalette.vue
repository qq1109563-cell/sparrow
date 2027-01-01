<script setup lang="ts">
import { computed, nextTick, onBeforeUnmount, onMounted, ref, watch, type Component } from 'vue'
import { useRouter } from 'vue-router'
import { ArrowUpRight, Bell, CornerDownLeft, LogOut, Monitor, Moon, Palette, RefreshCw, Search, ShieldCheck, SlidersHorizontal, Sparkles, Sun, SunMoon, Waypoints } from '@lucide/vue'
import { visibleNavItems as navItems } from '@/nav'
import { logout } from '@/stores/session'
import { CHARACTER_THEMES, PALETTES, setCharacterTheme, setPalette, setTheme, ui, type CharacterThemeId, type PaletteId } from '@/stores/ui'
import { openRequest } from '@/pages/live/openRequest'
import { trapFocusTab } from '@/utils/focusTrap'

interface Cmd {
  id: string
  label: string
  hint?: string
  group: string
  icon: Component
  tint?: string
  run: () => void
  keywords?: string[]
}

const router = useRouter()
const query = ref('')
const cursor = ref(0)
const input = ref<HTMLInputElement | null>(null)
const dialogRef = ref<HTMLElement | null>(null)
const listRef = ref<HTMLElement | null>(null)
let previousFocus: HTMLElement | null = null
const activeDescendant = computed(() => {
  const active = results.value[cursor.value]
  return active ? 'command-option-' + active.id : undefined
})

const REQUEST_ID = /^[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$/i

const settingCommands: Cmd[] = [
  { id: 'settings:appearance', label: '系统设置 · 外观与场景预设', group: '基础系统设置', icon: SunMoon, run: () => router.push({ path: '/settings', query: { section: 'appearance' } }) },
  { id: 'settings:quota', label: '系统设置 · 额度监控', group: '基础系统设置', icon: ShieldCheck, run: () => router.push({ path: '/settings', query: { section: 'quota' } }) },
  { id: 'settings:webui', label: '系统设置 · 网页控制台', group: '基础系统设置', icon: Monitor, run: () => router.push({ path: '/settings', query: { section: 'webui' } }) },
  { id: 'settings:retry', label: '系统设置 · 重试与超时', keywords: ['retry', 'timeout', '重试', '超时'], group: '专家参数', icon: RefreshCw, run: () => router.push({ path: '/settings', query: { section: 'retry-timeouts' } }) },
  { id: 'settings:channel-switches', label: '系统设置 · 渠道开关', group: '专家参数', icon: Waypoints, run: () => router.push({ path: '/settings', query: { section: 'channel-switches' } }) },
  { id: 'settings:notifications', label: '系统设置 · 通知', group: '专家参数', icon: Bell, run: () => router.push({ path: '/settings', query: { section: 'notifications' } }) },
  { id: 'settings:cooldown', label: '系统设置 · 错误冷却', group: '专家参数', icon: SlidersHorizontal, run: () => router.push({ path: '/settings', query: { section: 'cooldown' } }) },
  { id: 'settings:scoring', label: '系统设置 · 渠道评分', group: '专家参数', icon: SlidersHorizontal, run: () => router.push({ path: '/settings', query: { section: 'scoring' } }) },
  { id: 'settings:affinity', label: '系统设置 · 会话亲和', group: '专家参数', icon: SlidersHorizontal, run: () => router.push({ path: '/settings', query: { section: 'affinity' } }) },
  { id: 'settings:cch', label: '系统设置 · CCH', group: '专家参数', icon: SlidersHorizontal, run: () => router.push({ path: '/settings', query: { section: 'cch' } }) },
  { id: 'settings:concurrency', label: '系统设置 · 渠道并发', group: '专家参数', icon: SlidersHorizontal, run: () => router.push({ path: '/settings', query: { section: 'concurrency' } }) },
  { id: 'settings:apikey', label: '系统设置 · API Key 限流', group: '专家参数', icon: SlidersHorizontal, run: () => router.push({ path: '/settings', query: { section: 'apikey' } }) },
  { id: 'settings:keyguard', label: '系统设置 · API Key 异常保护', group: '专家参数', icon: SlidersHorizontal, run: () => router.push({ path: '/settings', query: { section: 'keyguard' } }) },
  { id: 'settings:websocket', label: '系统设置 · OpenAI WebSocket', group: '专家参数', icon: SlidersHorizontal, run: () => router.push({ path: '/settings', query: { section: 'websocket' } }) },
]

const base = computed<Cmd[]>(() => [
  ...navItems.map((n) => ({
    id: `nav:${n.key}`,
    label: n.label,
    group: '页面',
    icon: n.icon,
    tint: n.tint,
    run: () => router.push(n.to),
  })),
  ...settingCommands,
  { id: 'theme:auto', label: '外观：跟随系统', group: '操作', icon: SunMoon, run: () => setTheme('auto') },
  { id: 'theme:light', label: '外观：浅色', group: '操作', icon: Sun, run: () => setTheme('light') },
  { id: 'theme:dark', label: '外观：深色', group: '操作', icon: Moon, run: () => setTheme('dark') },
  ...CHARACTER_THEMES.map((item) => ({
    id: `character:${item.id}`,
    label: `${item.category === 'anime' ? '切换二次元人物' : '切换经典场景'}：${item.name}`,
    group: '操作',
    icon: Sparkles,
    tint: 'var(--accent)',
    keywords: [
      'character',
      'scene',
      'theme',
      item.category === 'anime' ? 'anime' : 'classic',
      item.category === 'anime' ? '二次元' : '经典',
      item.category === 'anime' ? '人物' : '场景',
      '皮肤',
      item.name,
      item.shortName,
      item.id,
    ],
    run: () => setCharacterTheme(item.id as CharacterThemeId),
  })),
  ...PALETTES.map((palette) => ({
    id: `palette:${palette.id}`,
    label: `切换配色：${palette.name}`,
    group: '操作',
    icon: Palette,
    tint: 'var(--accent)',
    keywords: [
      'palette',
      'theme',
      palette.name,
      palette.shortName,
      palette.id,
      ...(palette.id === 'sky' ? ['blue', '蓝'] : []),
      ...(palette.id === 'lavender' ? ['purple', 'violet', '紫'] : []),
      ...(palette.id === 'mint' ? ['cyan', 'green', '青'] : []),
      ...(palette.id === 'neutral' ? ['gray', 'grey', 'mono', '灰'] : []),
      ...(palette.id === 'rose' ? ['pink', '粉'] : []),
      ...(palette.id === 'snow' ? ['white', 'snow', 'pure', '白', '纯白', '雪白'] : []),
    ],
    run: () => setPalette(palette.id as PaletteId),
  })),
  { id: 'reload', label: '重新加载页面', group: '操作', icon: RefreshCw, run: () => location.reload() },
  {
    id: 'logout',
    label: '退出登录',
    group: '操作',
    icon: LogOut,
    run: async () => {
      await logout()
      router.replace({ name: 'login' })
    },
  },
])

const results = computed<Cmd[]>(() => {
  const q = query.value.trim().toLowerCase()
  const out: Cmd[] = []
  if (REQUEST_ID.test(query.value.trim())) {
    const id = query.value.trim()
    out.push({ id: `req:${id}`, label: `打开请求 ${id.slice(0, 8)}…`, group: '请求', icon: ArrowUpRight, run: () => openRequest(id) })
  }
  if (!q) return [...out, ...base.value]
  return [...out, ...base.value.filter((c) => c.label.toLowerCase().includes(q) || c.id.includes(q) || c.keywords?.some((keyword) => keyword.toLowerCase().includes(q)))]
})

const grouped = computed(() => {
  const groups: { name: string; items: { cmd: Cmd; index: number }[] }[] = []
  results.value.forEach((cmd, index) => {
    let g = groups.find((x) => x.name === cmd.group)
    if (!g) groups.push((g = { name: cmd.group, items: [] }))
    g.items.push({ cmd, index })
  })
  return groups
})

watch(
  () => ui.paletteOpen,
  async (open) => {
    if (!open) {
      await nextTick()
      const focusTarget = previousFocus?.isConnected ? previousFocus : document.getElementById('main-content')
      focusTarget?.focus({ preventScroll: true })
      previousFocus = null
      return
    }
    previousFocus = document.activeElement instanceof HTMLElement ? document.activeElement : null
    query.value = ''
    cursor.value = 0
    await nextTick()
    input.value?.focus()
  },
)
watch(query, () => {
  cursor.value = 0
  if (listRef.value) listRef.value.scrollTop = 0
})
watch(results, (items) => {
  if (!items.length) cursor.value = 0
  else if (cursor.value >= items.length) cursor.value = items.length - 1
})

function run(cmd: Cmd | undefined): void {
  if (!cmd) return
  ui.paletteOpen = false
  cmd.run()
}

function move(delta: number): void {
  const n = results.value.length
  if (!n) return
  cursor.value = (cursor.value + delta + n) % n
  nextTick(() => listRef.value?.querySelector('[data-command-index="' + cursor.value + '"]')?.scrollIntoView({ block: 'nearest' }))
}

function onKey(e: KeyboardEvent): void {
  if (e.isComposing || e.keyCode === 229) return
  if ((e.metaKey || e.ctrlKey) && e.key.toLowerCase() === 'k') {
    const target = e.target instanceof HTMLElement ? e.target : null
    const isContentEditable = Boolean(target?.isContentEditable || target?.closest('[contenteditable="true"]'))
    if (!ui.paletteOpen && isContentEditable) return
    e.preventDefault()
    ui.paletteOpen = !ui.paletteOpen
    return
  }
  if (!ui.paletteOpen) return
  if (e.key === 'Escape') {
    e.preventDefault()
    e.stopImmediatePropagation()
    ui.paletteOpen = false
  } else if (e.key === 'Tab') {
    trapFocusTab(e, dialogRef.value)
  } else if (e.key === 'ArrowDown') {
    e.preventDefault()
    move(1)
  } else if (e.key === 'ArrowUp') {
    e.preventDefault()
    move(-1)
  } else if (e.key === 'Enter') {
    e.preventDefault()
    run(results.value[cursor.value])
  }
}
onMounted(() => window.addEventListener('keydown', onKey))
onBeforeUnmount(() => window.removeEventListener('keydown', onKey))
</script>

<template>
  <Transition name="palette">
    <div v-if="ui.paletteOpen" class="wrap" @mousedown.self="ui.paletteOpen = false">
      <div ref="dialogRef" class="palette glass" role="dialog" aria-modal="true" aria-label="搜索" tabindex="-1">
        <div class="field">
          <Search />
          <input ref="input" v-model="query" role="combobox" aria-label="搜索页面和操作" aria-controls="command-palette-list" aria-autocomplete="list" :aria-expanded="ui.paletteOpen" :aria-activedescendant="activeDescendant" placeholder="搜索页面、操作，或粘贴请求 ID" spellcheck="false" autocomplete="off" />
          <kbd class="keycap">Esc</kbd>
        </div>
        <div id="command-palette-list" ref="listRef" class="list" role="listbox" aria-label="搜索结果">
          <p v-if="!results.length" class="none">没有匹配的结果</p>
          <section v-for="g in grouped" :key="g.name">
            <p class="g">{{ g.name }}</p>
            <button
              v-for="{ cmd, index } in g.items"
              :key="cmd.id"
              :id="'command-option-' + cmd.id"
              :data-command-index="index"
              type="button"
              class="row"
              :class="{ on: index === cursor }"
              role="option"
              tabindex="-1"
              :aria-selected="index === cursor"
              @focus="cursor = index"
              @mousemove="cursor = index"
              @click="run(cmd)"
            >
              <span class="ic" :style="{ color: cmd.tint }"><component :is="cmd.icon" /></span>
              <span class="label">{{ cmd.label }}</span>
              <span v-if="cmd.hint" class="hint">{{ cmd.hint }}</span>
              <kbd v-if="index === cursor" class="enter-key"><CornerDownLeft /></kbd>
            </button>
          </section>
        </div>
      </div>
    </div>
  </Transition>
</template>

<style scoped>
.wrap {
  position: fixed;
  inset: 0;
  z-index: 80;
  display: flex;
  justify-content: center;
  align-items: flex-start;
  padding-top: clamp(72px, 14vh, 150px);
  background: color-mix(in srgb, var(--overlay) 84%, transparent);
  backdrop-filter: blur(18px) saturate(130%);
  -webkit-backdrop-filter: blur(18px) saturate(130%);
}
.palette {
  position: relative;
  width: min(600px, calc(100vw - 24px));
  max-height: min(520px, 70dvh);
  display: flex;
  flex-direction: column;
  border: 1px solid color-mix(in srgb, var(--glass-border) 92%, transparent);
  border-radius: 26px;
  background: color-mix(in srgb, var(--popover) 88%, transparent);
  box-shadow: var(--shadow-lg), var(--glass-specular), inset 0 0 0 0.5px var(--accent-line);
  backdrop-filter: saturate(180%) blur(28px);
  -webkit-backdrop-filter: saturate(180%) blur(28px);
  overflow: hidden;
}
.palette::before {
  content: '';
  position: absolute;
  inset: 0 16px auto;
  height: 1px;
  pointer-events: none;
  background: linear-gradient(90deg, transparent, color-mix(in srgb, var(--accent) 24%, var(--surface-solid)), transparent);
  opacity: 0.8;
}
.field {
  display: flex;
  align-items: center;
  gap: 12px;
  height: 64px;
  padding: 0 18px;
  border-bottom: 0.5px solid color-mix(in srgb, var(--border) 74%, transparent);
  background: color-mix(in srgb, var(--accent-soft) 38%, var(--fill-3));
}
.field svg {
  width: 20px;
  height: 20px;
  color: var(--accent);
  stroke-width: 2.2;
}
.field input {
  flex: 1;
  min-width: 0;
  border: 0;
  outline: 0;
  background: none;
  font-size: 16px;
  letter-spacing: -0.01em;
}
.field input::placeholder {
  color: var(--text-3);
}
kbd {
  display: inline-flex;
  align-items: center;
  justify-content: center;
  min-width: 28px;
  height: 23px;
  padding: 0 7px;
  border: 0.5px solid color-mix(in srgb, var(--border-strong) 80%, transparent);
  border-radius: 8px;
  background: color-mix(in srgb, var(--popover) 72%, var(--fill-2));
  box-shadow: var(--glass-specular), var(--shadow-md);
  font-family: var(--font-mono);
  font-size: 10px;
  font-weight: 600;
  letter-spacing: 0.02em;
  color: var(--text-3);
}
.list {
  overflow-y: auto;
  padding: 8px;
}
.g {
  padding: 10px 12px 5px;
  font-size: 11px;
  font-weight: 600;
  color: var(--text-3);
}
.row {
  display: flex;
  align-items: center;
  gap: 11px;
  width: 100%;
  height: 42px;
  padding: 0 12px;
  border-radius: 14px;
  text-align: left;
  font-size: 13.5px;
}
.row.on {
  background: color-mix(in srgb, var(--accent-soft) 72%, var(--surface-raised));
  color: var(--text);
  box-shadow: var(--glass-specular), 0 7px 18px -10px var(--accent-shadow, var(--accent));
  transform: translateY(-1px);
}
.row.on .ic,
.row.on .hint {
  color: var(--accent) !important;
}
.ic {
  display: grid;
  place-items: center;
  color: var(--text-2);
}
.ic svg {
  width: 16px;
  height: 16px;
}
.label {
  flex: 1;
  min-width: 0;
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
}
.hint {
  font-size: 11px;
  color: var(--text-3);
}
.enter-key {
  min-width: 26px;
  height: 22px;
  padding: 0 5px;
  border: 0;
  background: color-mix(in srgb, var(--accent-soft) 72%, var(--popover));
  box-shadow: var(--glass-specular);
  color: var(--accent);
}
.enter-key svg {
  width: 13px;
  height: 13px;
  opacity: 0.9;
}
.none {
  padding: 28px;
  text-align: center;
  color: var(--text-3);
}
.palette-enter-active,
.palette-leave-active {
  transition: opacity 0.18s;
}
.palette-enter-active .palette,
.palette-leave-active .palette {
  transition: transform 0.22s var(--ease-out), opacity 0.18s;
}
.palette-enter-from,
.palette-leave-to {
  opacity: 0;
}
.palette-enter-from .palette,
.palette-leave-to .palette {
  transform: scale(0.96) translateY(-10px);
  opacity: 0;
}
@media (max-width: 640px) {
  .wrap {
    padding-top: max(56px, 8vh);
  }
  .palette {
    width: min(100% - 16px, 600px);
    max-height: min(620px, 78dvh);
    border-radius: 24px;
  }
  .field {
    height: 60px;
    padding-inline: 16px;
  }
}
@media (prefers-reduced-motion: reduce) {
  .palette-enter-active,
  .palette-leave-active,
  .palette-enter-active .palette,
  .palette-leave-active .palette,
  .row {
    transition: none;
  }

  .row.on {
    transform: none;
  }
}
@media (prefers-reduced-transparency: reduce) {
  .wrap {
    background: var(--overlay);
    backdrop-filter: none;
    -webkit-backdrop-filter: none;
  }
  .palette {
    background: var(--surface-solid);
    backdrop-filter: none;
    -webkit-backdrop-filter: none;
  }
}
</style>
