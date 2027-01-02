import type * as EngineMod from './engine'
import type * as SnapshotMod from './dom-snapshot'
import type * as AdaptMod from './glass-adapt'
import type * as SurfaceMod from './surface'

export interface LiquidGlassRuntime {
  engineMod: typeof EngineMod
  snapshotMod: typeof SnapshotMod
  adaptMod: typeof AdaptMod
  surfaceMod: typeof SurfaceMod
}

let runtimePromise: Promise<LiquidGlassRuntime | null> | null = null
let cachedSupport: boolean | null = null
const invalidateListeners = new Set<() => void>()

export function supportsWebGL2(): boolean {
  if (cachedSupport !== null) return cachedSupport
  if (typeof window === 'undefined' || typeof document === 'undefined') {
    cachedSupport = false
    return false
  }
  try {
    const canvas = document.createElement('canvas')
    const gl = canvas.getContext('webgl2', { alpha: true, antialias: false })
    cachedSupport = Boolean(gl)
    if (gl) {
      gl.getExtension('WEBGL_lose_context')?.loseContext()
    }
  } catch {
    cachedSupport = false
  }
  return cachedSupport
}

export function prefersReducedTransparency(): boolean {
  if (typeof window === 'undefined' || typeof window.matchMedia !== 'function') return false
  try {
    return window.matchMedia('(prefers-reduced-transparency: reduce)').matches
  } catch {
    return false
  }
}

export function prefersReducedMotion(): boolean {
  if (typeof window === 'undefined' || typeof window.matchMedia !== 'function') return false
  try {
    return window.matchMedia('(prefers-reduced-motion: reduce)').matches
  } catch {
    return false
  }
}

export function shouldEnableWebGLGlass(mode: 'auto' | 'liquid' | 'standard'): boolean {
  if (mode === 'standard') return false
  if (prefersReducedTransparency()) return false
  return supportsWebGL2()
}

export function loadLiquidGlassRuntime(): Promise<LiquidGlassRuntime | null> {
  if (typeof window === 'undefined' || !supportsWebGL2()) return Promise.resolve(null)
  if (!runtimePromise) {
    runtimePromise = Promise.all([
      import('./engine'),
      import('./dom-snapshot'),
      import('./glass-adapt'),
      import('./surface'),
    ])
      .then(([engineMod, snapshotMod, adaptMod, surfaceMod]) => ({
        engineMod,
        snapshotMod,
        adaptMod,
        surfaceMod,
      }))
      .catch(() => {
        runtimePromise = null
        return null
      })
  }
  return runtimePromise
}

export function onGlassInvalidate(fn: () => void): () => void {
  invalidateListeners.add(fn)
  return () => {
    invalidateListeners.delete(fn)
  }
}

export function invalidateAllGlass(): void {
  for (const fn of invalidateListeners) {
    try {
      fn()
    } catch {
      /* listener cleaned up */
    }
  }
}

// Track active clear lenses on mobile viewports to stay within GPU fill-rate budget.
const activeMobileClearLenses = new Set<symbol>()
const MOBILE_MAX_CLEAR_LENSES = 6

export function acquireClearLensBudget(id: symbol): boolean {
  if (typeof window === 'undefined') return false
  if (window.innerWidth >= 768) return true
  if (activeMobileClearLenses.has(id)) return true
  if (activeMobileClearLenses.size >= MOBILE_MAX_CLEAR_LENSES) return false
  activeMobileClearLenses.add(id)
  return true
}

export function releaseClearLensBudget(id: symbol): void {
  activeMobileClearLenses.delete(id)
}
