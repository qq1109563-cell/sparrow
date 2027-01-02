import assert from 'node:assert/strict'
import { existsSync, readFileSync } from 'node:fs'
import { test } from 'node:test'
import ts from 'typescript'

const sourceRoot = new URL('../src/', import.meta.url)

function read(relativePath) {
  const url = new URL(relativePath, sourceRoot)
  assert.ok(existsSync(url), relativePath + ' must exist')
  return readFileSync(url, 'utf8')
}

function evalTs(relativePath, requireImpl = () => ({})) {
  const js = ts.transpileModule(read(relativePath), {
    compilerOptions: { module: ts.ModuleKind.CommonJS, target: ts.ScriptTarget.ES2022 },
  }).outputText
  const mod = { exports: {} }
  new Function('require', 'exports', 'module', js)(requireImpl, mod.exports, mod)
  return mod.exports
}

test('liquid-glass runtime gracefully falls back in Node/SSR and respects standard mode & mobile lens cap', async () => {
  const runtime = await import(new URL('../src/liquid-glass/runtime.ts', import.meta.url).href)

  assert.equal(runtime.supportsWebGL2(), false)
  assert.equal(runtime.shouldEnableWebGLGlass('standard'), false)
  assert.equal(runtime.shouldEnableWebGLGlass('auto'), false)
  assert.equal(runtime.shouldEnableWebGLGlass('liquid'), false)
  assert.equal(await runtime.loadLiquidGlassRuntime(), null)

  let invalidations = 0
  const unsub = runtime.onGlassInvalidate(() => {
    invalidations++
  })
  runtime.invalidateAllGlass()
  assert.equal(invalidations, 1)
  unsub()
  runtime.invalidateAllGlass()
  assert.equal(invalidations, 1)

  const prevWindow = globalThis.window
  Object.defineProperty(globalThis, 'window', {
    configurable: true,
    writable: true,
    value: { innerWidth: 390 },
  })
  const symbols = []
  try {
    for (let i = 0; i < 6; i++) {
      const id = Symbol('lens-' + i)
      symbols.push(id)
      assert.equal(runtime.acquireClearLensBudget(id), true, `lens #${i + 1} should fit mobile budget`)
    }
    const overflow = Symbol('lens-overflow')
    assert.equal(runtime.acquireClearLensBudget(overflow), false, '7th clear lens on mobile should fall back to CSS')
    runtime.releaseClearLensBudget(symbols[0])
    assert.equal(runtime.acquireClearLensBudget(overflow), true, 'releasing one lens frees a mobile slot')
    runtime.releaseClearLensBudget(overflow)
  } finally {
    for (const id of symbols) runtime.releaseClearLensBudget(id)
    if (prevWindow === undefined) delete globalThis.window
    else globalThis.window = prevWindow
  }
})

test('liquid-glass surface math produces finite parameters across frosted/hybrid/clear and light/dark', () => {
  const surface = evalTs('liquid-glass/surface.ts', (id) => {
    if (id === './engine') {
      return {
        clamp: (v, lo = 0, hi = 1) => (v < lo ? lo : v > hi ? hi : v),
        lerp: (a, b, t) => a + (b - a) * t,
      }
    }
    return {}
  })

  for (const mode of ['frosted', 'hybrid', 'clear']) {
    for (const dark of [false, true]) {
      for (const floating of [false, true]) {
        const face = surface.faceOf(mode, 160, 44, dark, floating, 0.5)
        assert.equal(face.dark, dark)
        assert.ok(Number.isFinite(face.shine) && face.shine > 0)
        assert.ok(Number.isFinite(face.bezel) && face.bezel > 0)
        assert.ok(Number.isFinite(face.shadow.sigma) && face.shadow.sigma > 0)
      }
    }
  }
  assert.equal(surface.labelsOn([0.1, 0.1, 0.1], 0.9), 'light')
  assert.equal(surface.labelsOn([0.95, 0.95, 0.95], 0.9), 'dark')
  assert.equal(surface.labelsOn([0.5, 0.5, 0.5], 0.2), null)
})

test('glassMode store, AppearanceSection, and LiquidGlassLayer wiring obey handoff & fallback contracts', () => {
  const ui = read('stores/ui.ts')
  assert.match(ui, /export type GlassMode = ['"]auto['"] \| ['"]liquid['"] \| ['"]standard['"]/)
  assert.match(ui, /localStorage\.getItem\(['"]sparrow\.glass['"]\)/)
  assert.match(ui, /export function setGlassMode\(/)
  assert.match(ui, /sparrow:glass-invalidate/)

  const appearance = read('pages/settings/AppearanceSection.vue')
  assert.match(appearance, /玻璃渲染/)
  assert.match(appearance, /setGlassMode/)
  assert.match(appearance, /ui\.glassMode/)

  const base = read('styles/base.css')
  assert.match(base, /\[data-glass-host\]\[data-glass-ready\]/)
  assert.match(base, /\[data-glass-host\]\[data-glass-ready\]::before/)

  const btn = read('components/ui/Btn.vue')
  assert.doesNotMatch(btn, /LiquidGlassLayer/, 'Btn should use crisp precision CSS without WebGL2 halo')
  assert.match(btn, /border-radius:\s*10px/)

  const empty = read('components/ui/Empty.vue')
  assert.doesNotMatch(empty, /LiquidGlassLayer/, 'Empty action button should use crisp precision CSS')

  const tabbar = read('components/shell/TabBar.vue')
  assert.match(tabbar, /LiquidGlassLayer/)
  assert.match(tabbar, /surface="frosted"/)
  assert.match(tabbar, /:floating="true"/)
})
