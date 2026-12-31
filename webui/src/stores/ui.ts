import { markRaw, reactive, type Component } from 'vue'

export type ThemePref = 'auto' | 'light' | 'dark'
export type UiMode = 'simple' | 'expert'

export type PaletteId = 'sky' | 'lavender' | 'mint' | 'neutral' | 'rose'

export interface PaletteOption {
  id: PaletteId
  name: string
  shortName: string
  desc: string
  lightSwatches: [string, string]
  darkSwatches: [string, string]
  themeColors: [string, string]
}

export const DEFAULT_PALETTE: PaletteId = 'sky'

export const PALETTES: readonly PaletteOption[] = [
  { id: 'sky', name: '晴空蓝', shortName: '晴空', desc: '清爽冰川蓝，与蓝天星空自然融合', lightSwatches: ['#2563eb', '#dbeafe'], darkSwatches: ['#6cb8ff', '#17263d'], themeColors: ['#f7fbff', '#0e1726'] },
  { id: 'lavender', name: '星海紫', shortName: '星海', desc: '柔和薰衣草紫与夜空靛光', lightSwatches: ['#6d4aff', '#ede9fe'], darkSwatches: ['#b69dff', '#221c38'], themeColors: ['#faf8ff', '#151228'] },
  { id: 'mint', name: '薄荷青', shortName: '薄荷', desc: '通透翡翠青绿，护眼工具感', lightSwatches: ['#0f7a68', '#d9f5ee'], darkSwatches: ['#4fd4b8', '#142a28'], themeColors: ['#f6fdfb', '#0d1e1d'] },
  { id: 'neutral', name: '极简灰', shortName: '极简', desc: '克制暖白与深石墨，突出头像与数据', lightSwatches: ['#334155', '#e2e8f0'], darkSwatches: ['#cbd5e1', '#22262e'], themeColors: ['#fafafa', '#121419'] },
  { id: 'rose', name: '樱花粉', shortName: '樱粉', desc: '经典罗马糖果粉与梅紫夜色', lightSwatches: ['#ee4480', '#ffe4ed'], darkSwatches: ['#ff7aa8', '#33233f'], themeColors: ['#fffdfe', '#1e1530'] },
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

export const ui = reactive({
  theme: readPref() as ThemePref,
  palette: readPalette() as PaletteId,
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
}

export function currentPaletteOption(): PaletteOption {
  return PALETTES.find((palette) => palette.id === ui.palette) ?? PALETTES[0]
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

if (media && typeof media.addEventListener === 'function') {
  try {
    media.addEventListener('change', applyTheme)
  } catch {
    /* media query listeners are optional */
  }
}
let resizeFrame: number | undefined
if (typeof window !== 'undefined') {
  window.addEventListener('resize', () => {
    if (resizeFrame !== undefined) return
    resizeFrame = window.setTimeout(() => {
      resizeFrame = undefined
      ui.width = window.innerWidth
    }, 100)
  })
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
