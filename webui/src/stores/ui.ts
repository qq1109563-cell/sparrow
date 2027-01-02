import { markRaw, reactive, type Component } from 'vue'

export type ThemePref = 'auto' | 'light' | 'dark'
export type UiMode = 'simple' | 'expert'
export type GlassMode = 'auto' | 'liquid' | 'standard'

export type PaletteId = 'sky' | 'lavender' | 'mint' | 'neutral' | 'rose' | 'snow'
export type CharacterThemeId = 'rome' | 'cyber' | 'skyline' | 'sakura' | 'minimal' | 'glass' | 'nature' | 'cosmos'
export type CharacterThemeCategory = 'anime' | 'classic'

export interface PaletteOption {
  id: PaletteId
  name: string
  shortName: string
  desc: string
  lightSwatches: [string, string]
  darkSwatches: [string, string]
  themeColors: [string, string]
}

export interface CharacterThemeOption {
  id: CharacterThemeId
  category: CharacterThemeCategory
  name: string
  shortName: string
  desc: string
  slogan: string
  recommendedPalette: PaletteId
}

export const DEFAULT_PALETTE: PaletteId = 'sky'
export const DEFAULT_CHARACTER_THEME: CharacterThemeId = 'rome'
export const DEFAULT_GLASS_MODE: GlassMode = 'auto'

export const PALETTES: readonly PaletteOption[] = [
  { id: 'sky', name: '晴空蓝', shortName: '晴空', desc: '清爽冰川蓝，与蓝天星空自然融合', lightSwatches: ['#2563eb', '#dbeafe'], darkSwatches: ['#6cb8ff', '#17263d'], themeColors: ['#f7fbff', '#0e1726'] },
  { id: 'lavender', name: '星海紫', shortName: '星海', desc: '柔和薰衣草紫与夜空靛光', lightSwatches: ['#6d4aff', '#ede9fe'], darkSwatches: ['#b69dff', '#221c38'], themeColors: ['#faf8ff', '#151228'] },
  { id: 'mint', name: '薄荷青', shortName: '薄荷', desc: '通透翡翠青绿，护眼工具感', lightSwatches: ['#0f7a68', '#d9f5ee'], darkSwatches: ['#4fd4b8', '#142a28'], themeColors: ['#f6fdfb', '#0d1e1d'] },
  { id: 'neutral', name: '极简灰', shortName: '极简', desc: '克制暖白与深石墨，突出头像与数据', lightSwatches: ['#334155', '#e2e8f0'], darkSwatches: ['#cbd5e1', '#22262e'], themeColors: ['#fafafa', '#121419'] },
  { id: 'rose', name: '樱花粉', shortName: '樱粉', desc: '经典罗马糖果粉与梅紫夜色', lightSwatches: ['#ee4480', '#ffe4ed'], darkSwatches: ['#ff7aa8', '#33233f'], themeColors: ['#fffdfe', '#1e1530'] },
  { id: 'snow', name: '纯净白', shortName: '纯白', desc: '极净雪白画布与深墨高对比，清爽无干扰', lightSwatches: ['#ffffff', '#1e293b'], darkSwatches: ['#f8fafc', '#0b0f14'], themeColors: ['#ffffff', '#0b0f14'] },
]

export const CHARACTER_THEMES: readonly CharacterThemeOption[] = [
  { id: 'rome', category: 'anime', name: 'AI 群像', shortName: '群像', desc: '10 位 AI 拟人角色与晴空星夜', slogan: '条条大路通模型', recommendedPalette: 'sky' },
  { id: 'cyber', category: 'anime', name: '赛博机娘', shortName: '赛博', desc: '银发全息机娘与霓虹天桥', slogan: '霓虹算力 · 极速中枢', recommendedPalette: 'sky' },
  { id: 'skyline', category: 'anime', name: '晴空物语', shortName: '晴空', desc: '夏日天台水手服少女与流云星轨', slogan: '晴空之下 · 灵感直达', recommendedPalette: 'sky' },
  { id: 'sakura', category: 'anime', name: '绯樱和风', shortName: '绯樱', desc: '白毛狐耳神社少女与昼夜樱庭', slogan: '绯樱流光 · 万模同韵', recommendedPalette: 'rose' },
  { id: 'minimal', category: 'classic', name: '极简纯境', shortName: '纯境', desc: '无图纯色柔光，商务演示最清爽', slogan: '极简调度 · 专注核心', recommendedPalette: 'snow' },
  { id: 'glass', category: 'classic', name: '液态玻璃', shortName: '玻璃', desc: '3D 流体玻璃丝带，现代旗舰质感', slogan: '通透流光 · 智能枢纽', recommendedPalette: 'sky' },
  { id: 'nature', category: 'classic', name: '自然秘境', shortName: '自然', desc: '雪山晨曦与静谧夜湖，护眼耐看', slogan: '静谧远山 · 稳如磐石', recommendedPalette: 'mint' },
  { id: 'cosmos', category: 'classic', name: '深空星轨', shortName: '深空', desc: '大气晨曦弧线与深空星轨光环', slogan: '跨越星轨 · 智联万模', recommendedPalette: 'lavender' },
]

let media: MediaQueryList | null = null
try {
  media = typeof window !== 'undefined' && typeof window.matchMedia === 'function'
    ? window.matchMedia('(prefers-color-scheme: dark)')
    : null
} catch {
  media = null
}

function readPref(): ThemePref {
  try {
    const v = localStorage.getItem('parrot.theme')
    return v === 'light' || v === 'dark' ? v : 'auto'
  } catch {
    return 'auto'
  }
}

function readPrivacy(): boolean {
  try {
    return localStorage.getItem('parrot.privacy') === '1'
  } catch {
    return false
  }
}

function readMode(): UiMode {
  try {
    const stored = localStorage.getItem('sparrow.mode')
    if (stored === 'simple' || stored === 'expert') return stored
    const legacy = [localStorage.getItem('sparrow.settings.advanced'), localStorage.getItem('sparrow.sidebar.advanced')]
    const mode: UiMode = legacy.some((value) => value === '1' || value === 'true') ? 'expert' : 'simple'
    localStorage.setItem('sparrow.mode', mode)
    return mode
  } catch {
    return 'simple'
  }
}

function isPaletteId(value: string | null): value is PaletteId {
  return value !== null && PALETTES.some((palette) => palette.id === value)
}

function readPalette(): PaletteId {
  try {
    const value = localStorage.getItem('sparrow.palette')
    return isPaletteId(value) ? value : DEFAULT_PALETTE
  } catch {
    return DEFAULT_PALETTE
  }
}

function isCharacterThemeId(value: string | null): value is CharacterThemeId {
  return value !== null && CHARACTER_THEMES.some((item) => item.id === value)
}

function readCharacterTheme(): CharacterThemeId {
  try {
    const value = localStorage.getItem('sparrow.character')
    return isCharacterThemeId(value) ? value : DEFAULT_CHARACTER_THEME
  } catch {
    return DEFAULT_CHARACTER_THEME
  }
}

function isGlassMode(value: string | null): value is GlassMode {
  return value === 'auto' || value === 'liquid' || value === 'standard'
}

function readGlassMode(): GlassMode {
  try {
    const value = localStorage.getItem('sparrow.glass')
    return isGlassMode(value) ? value : DEFAULT_GLASS_MODE
  } catch {
    return DEFAULT_GLASS_MODE
  }
}

function scheduleGlassInvalidate(): void {
  if (typeof window === 'undefined') return
  const bump = () => {
    ui.glassRevision++
    if (typeof window.dispatchEvent === 'function' && typeof Event === 'function') {
      window.dispatchEvent(new Event('sparrow:glass-invalidate'))
    }
  }
  if (typeof window.requestAnimationFrame === 'function') {
    window.requestAnimationFrame(bump)
  } else {
    bump()
  }
}

export const ui = reactive({
  theme: readPref() as ThemePref,
  palette: readPalette() as PaletteId,
  character: readCharacterTheme() as CharacterThemeId,
  glassMode: readGlassMode() as GlassMode,
  glassRevision: 0,
  mode: readMode() as UiMode,
  get isExpert(): boolean { return this.mode === 'expert' },
  tempRevealRoute: null as string | null,
  /** Mask e-mails, phone numbers, API keys and IPs everywhere (see utils/privacy). */
  privacy: readPrivacy(),
  dark: typeof document === 'undefined' ? false : document.documentElement.dataset.theme !== 'light',
  width: typeof window === 'undefined' ? 1024 : window.innerWidth,
  paletteOpen: false,
  sidebarOpen: false,
})

function prefersDark(): boolean {
  try {
    return Boolean(media?.matches)
  } catch {
    return false
  }
}

function applyTheme(): void {
  const dark = ui.theme === 'dark' || (ui.theme === 'auto' && prefersDark())
  ui.dark = dark
  if (typeof document !== 'undefined') document.documentElement.dataset.theme = dark ? 'dark' : 'light'
  scheduleGlassInvalidate()
}

export function currentPaletteOption(): PaletteOption {
  return PALETTES.find((palette) => palette.id === ui.palette) ?? PALETTES[0]
}

export function currentCharacterThemeOption(): CharacterThemeOption {
  return CHARACTER_THEMES.find((item) => item.id === ui.character) ?? CHARACTER_THEMES[0]
}

export function isClassicTheme(): boolean {
  return currentCharacterThemeOption().category === 'classic'
}

export function setMode(mode: UiMode): void {
  ui.mode = mode
  try {
    localStorage.setItem('sparrow.mode', mode)
  } catch {
    /* storage unavailable */
  }
}

export function toggleMode(): void {
  setMode(ui.mode === 'expert' ? 'simple' : 'expert')
}

export function revealRouteTemporarily(route: string): void {
  ui.tempRevealRoute = route
}

export function clearTemporaryRouteReveal(): void {
  ui.tempRevealRoute = null
}

function applyPalette(): void {
  if (typeof document !== 'undefined') document.documentElement.dataset.palette = ui.palette
  scheduleGlassInvalidate()
}

function applyCharacterTheme(): void {
  if (typeof document !== 'undefined') document.documentElement.dataset.character = ui.character
  scheduleGlassInvalidate()
}

export function setGlassMode(mode: GlassMode): void {
  const safe: GlassMode = isGlassMode(mode) ? mode : DEFAULT_GLASS_MODE
  ui.glassMode = safe
  try {
    localStorage.setItem('sparrow.glass', safe)
  } catch {
    /* storage unavailable */
  }
  scheduleGlassInvalidate()
}

export function setPalette(palette: PaletteId): void {
  ui.palette = palette
  try {
    localStorage.setItem('sparrow.palette', palette)
  } catch {
    /* storage unavailable */
  }
  applyPalette()
}

export function setCharacterTheme(character: CharacterThemeId): void {
  const safe: CharacterThemeId = isCharacterThemeId(character) ? character : DEFAULT_CHARACTER_THEME
  ui.character = safe
  try {
    localStorage.setItem('sparrow.character', safe)
  } catch {
    /* storage unavailable */
  }
  applyCharacterTheme()
}

export function cyclePalette(): void {
  const index = PALETTES.findIndex((palette) => palette.id === ui.palette)
  setPalette(PALETTES[(index + 1) % PALETTES.length].id)
}

export function setTheme(pref: ThemePref): void {
  ui.theme = pref
  try {
    localStorage.setItem('parrot.theme', pref)
  } catch {
    /* storage unavailable */
  }
  applyTheme()
}

applyPalette()
applyCharacterTheme()

export function setPrivacy(on: boolean): void {
  ui.privacy = on
  try {
    localStorage.setItem('parrot.privacy', on ? '1' : '0')
  } catch {
    /* storage unavailable */
  }
}

export function cycleTheme(): void {
  setTheme(ui.theme === 'auto' ? 'dark' : ui.theme === 'dark' ? 'light' : 'auto')
}

function handleMediaChange(): void {
  applyTheme()
}

let resizeFrame: number | undefined
function handleResize(): void {
  if (resizeFrame !== undefined || typeof window === 'undefined') return
  resizeFrame = window.setTimeout(() => {
    resizeFrame = undefined
    ui.width = window.innerWidth
  }, 100)
}

export function disposeUiListeners(): void {
  if (resizeFrame !== undefined) {
    if (typeof window !== 'undefined') window.clearTimeout(resizeFrame)
    resizeFrame = undefined
  }
  if (media && typeof media.removeEventListener === 'function') {
    try {
      media.removeEventListener('change', handleMediaChange)
    } catch {
      /* media query listeners are optional */
    }
  }
  if (typeof window !== 'undefined') window.removeEventListener('resize', handleResize)
}

if (media && typeof media.addEventListener === 'function') {
  try {
    media.addEventListener('change', handleMediaChange)
  } catch {
    /* media query listeners are optional */
  }
}
if (typeof window !== 'undefined') {
  window.addEventListener('resize', handleResize)
}

export function isWide(): boolean {
  return ui.width >= 1280
}

export function isMobile(): boolean {
  return ui.width < 768
}

export type ToastTone = 'info' | 'success' | 'warning' | 'error'

export interface Toast {
  id: number
  tone: ToastTone
  title: string
  detail?: string
}

let toastSeq = 0
export const toasts = reactive<Toast[]>([])
const toastTimers = new Map<number, number>()

export function toast(title: string, tone: ToastTone = 'info', detail?: string, ttl = 4200): void {
  const id = ++toastSeq
  toasts.push({ id, tone, title, detail })
  if (toasts.length > 4) {
    const removed = toasts.shift()
    if (removed) {
      const timer = toastTimers.get(removed.id)
      if (timer !== undefined && typeof window !== 'undefined') window.clearTimeout(timer)
      toastTimers.delete(removed.id)
    }
  }
  if (typeof window !== 'undefined') {
    const timer = window.setTimeout(() => {
      toastTimers.delete(id)
      dismissToast(id)
    }, Math.max(0, ttl))
    toastTimers.set(id, timer)
  }
}

export function dismissToast(id: number): void {
  const index = toasts.findIndex((t) => t.id === id)
  if (index >= 0) toasts.splice(index, 1)
  const timer = toastTimers.get(id)
  if (timer !== undefined && typeof window !== 'undefined') {
    window.clearTimeout(timer)
    toastTimers.delete(id)
  }
}

export interface InspectorState {
  open: boolean
  title: string
  subtitle?: string
  component: Component | null
  props: Record<string, unknown>
  key: string
}

export const inspector = reactive<InspectorState>({
  open: false,
  title: '',
  component: null,
  props: {},
  key: '',
})

type InspectorEntry = Pick<InspectorState, 'title' | 'subtitle' | 'component' | 'props' | 'key'>

// Panels opened from inside another panel stack up so the user can step back.
export const inspectorHistory = reactive<InspectorEntry[]>([])
let lastInsideInteraction = 0

export function markInspectorInteraction(): void {
  lastInsideInteraction = Date.now()
}

export function openInspector(key: string, title: string, component: Component, props: Record<string, unknown> = {}, subtitle?: string): void {
  const fromInside = Date.now() - lastInsideInteraction < 1500
  if (inspector.open && fromInside && inspector.key && inspector.key !== key && inspector.component) {
    inspectorHistory.push({ key: inspector.key, title: inspector.title, subtitle: inspector.subtitle, component: inspector.component, props: inspector.props })
    if (inspectorHistory.length > 20) inspectorHistory.shift()
  } else if (!fromInside) {
    inspectorHistory.splice(0)
  }
  Object.assign(inspector, { open: true, title, subtitle, component: markRaw(component), props, key })
}

export function backInspector(): void {
  const prev = inspectorHistory.pop()
  if (!prev) return
  Object.assign(inspector, { open: true, ...prev })
}

export function closeInspector(): void {
  inspector.open = false
  inspector.key = ''
  inspectorHistory.splice(0)
}
