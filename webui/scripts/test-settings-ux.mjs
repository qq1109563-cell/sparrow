import assert from 'node:assert/strict'
import { existsSync, readFileSync } from 'node:fs'
import { test } from 'node:test'
import * as Vue from 'vue'
import { compileScript, parse } from 'vue/compiler-sfc'
import ts from 'typescript'

const paths = {
  disclosure: new URL('../src/components/ui/Disclosure.vue', import.meta.url),
  nav: new URL('../src/nav.ts', import.meta.url),
  sidebar: new URL('../src/components/shell/Sidebar.vue', import.meta.url),
  presets: new URL('../src/pages/settings/PresetsCard.vue', import.meta.url),
  settings: new URL('../src/pages/settings/SettingsPage.vue', import.meta.url),
  fields: new URL('../src/pages/settings/fields.ts', import.meta.url),
}

function read(url, label) {
  assert.ok(existsSync(url), label + ' must exist')
  return readFileSync(url, 'utf8')
}

function literalKeys(source) {
  return [...source.matchAll(/\bkey\s*:\s*['"]([^'"]+)['"]/g)].map((match) => match[1])
}

function sorted(values) {
  return [...values].sort()
}

const coreKeys = ['overview', 'live', 'analytics', 'oauth', 'channels', 'keys', 'models', 'routing', 'settings']
const advancedKeys = [
  'media', 'proxies', 'search', 'mcp', 'imaging', 'errorRules', 'network', 'alerts', 'blacklist',
  'promptRules', 'retention', 'devices', 'updates', 'translation',
]
const allVisibleKeys = [...coreKeys, ...advancedKeys.filter((key) => key !== 'translation')]
const legalPresetPaths = new Set(['/settings/timeouts', '/settings/affinity', '/settings/quota-monitor', '/settings/concurrency'])
const requiredFieldKeys = [
  'connect', 'firstByte', 'idle', 'total', 'uploadMinKBps', 'emaAlpha', 'ttlMinutes', 'mode', 'enabled',
  'intervalSeconds', 'thresholdPercent', 'responsesUpstreamWsForOAuth',
]

test('Disclosure provides an accessible, reduced-motion and reduced-transparency disclosure primitive', () => {
  const source = read(paths.disclosure, 'Disclosure.vue')
  assert.match(source, /aria-expanded/)
  assert.match(source, /aria-controls/)
  assert.match(source, /prefers-reduced-motion\s*:\s*reduce/)
  assert.match(source, /prefers-reduced-transparency\s*:\s*reduce/)
})

test('Disclosure supports uncontrolled, defaultOpen and controlled modes in Vue 3 runtime', async () => {
  const source = read(paths.disclosure, 'Disclosure.vue')
  const { descriptor } = parse(source, { filename: paths.disclosure.pathname })
  const js = ts.transpileModule(compileScript(descriptor, { id: 'test-disclosure-runtime' }).content, {
    compilerOptions: { module: ts.ModuleKind.CommonJS, target: ts.ScriptTarget.ES2022 },
  }).outputText
  const mod = { exports: {} }
  function require(id) {
    if (id === 'vue') return Vue
    if (id === '@lucide/vue') return { ChevronDown: {} }
    return {}
  }
  new Function('require', 'exports', 'module', js)(require, mod.exports, mod)
  const Disclosure = mod.exports.default
  Disclosure.render = () => null
  const renderer = Vue.createRenderer({
    createElement: () => ({}), createText: () => ({}), createComment: () => ({}),
    insert() {}, remove() {}, setText() {}, setElementText() {}, patchProp() {},
    parentNode: () => null, nextSibling: () => null,
  })

  function mount(props) {
    const emitted = []
    let instance
    const state = Vue.reactive({ ...props })
    const app = renderer.createApp({
      setup: () => () => Vue.h(Disclosure, {
        ...state,
        'onUpdate:open': (v) => emitted.push(v),
        ref: (value) => { if (value) instance = value.$ },
      }),
    })
    app.mount({})
    return { state, emitted, setupState: () => instance.setupState, unmount: () => app.unmount() }
  }

  // 1. Uncontrolled default closed: omitted `open` must stay undefined (not coerced to false)
  const uncontrolled = mount({ title: '高级选项' })
  try {
    assert.equal(uncontrolled.setupState().isOpen, false)
    uncontrolled.setupState().toggle()
    await Vue.nextTick()
    assert.equal(uncontrolled.setupState().isOpen, true)
    assert.deepEqual(uncontrolled.emitted, [true])
    uncontrolled.setupState().toggle()
    await Vue.nextTick()
    assert.equal(uncontrolled.setupState().isOpen, false)
    assert.deepEqual(uncontrolled.emitted, [true, false])
  } finally { uncontrolled.unmount() }

  // 2. Uncontrolled with defaultOpen: true
  const openedByDefault = mount({ title: '条件组', defaultOpen: true })
  try {
    assert.equal(openedByDefault.setupState().isOpen, true)
    openedByDefault.setupState().toggle()
    await Vue.nextTick()
    assert.equal(openedByDefault.setupState().isOpen, false)
    assert.deepEqual(openedByDefault.emitted, [false])
  } finally { openedByDefault.unmount() }

  // 3. Controlled v-model:open
  const controlled = mount({ title: '受控区', open: false })
  try {
    assert.equal(controlled.setupState().isOpen, false)
    controlled.setupState().toggle()
    await Vue.nextTick()
    assert.equal(controlled.setupState().isOpen, false)
    assert.deepEqual(controlled.emitted, [true])
    controlled.state.open = true
    await Vue.nextTick()
    assert.equal(controlled.setupState().isOpen, true)
  } finally { controlled.unmount() }
})

test('navigation keeps nine core items and every original advanced route', () => {
  const source = read(paths.nav, 'nav.ts')
  const coreStart = source.indexOf('export const coreNavGroups')
  const advancedStart = source.indexOf('export const advancedNavGroups')
  const combinedStart = source.indexOf('export const navGroups')
  assert.ok(coreStart >= 0, 'nav.ts must define coreNavGroups')
  assert.ok(advancedStart > coreStart, 'nav.ts must define advancedNavGroups after coreNavGroups')
  assert.ok(combinedStart > advancedStart, 'nav.ts must combine core and advanced groups')

  const coreSource = source.slice(coreStart, advancedStart)
  const advancedSource = source.slice(advancedStart, combinedStart)
  assert.doesNotMatch(coreSource, /collapsible\s*:\s*true/)
  assert.deepEqual(sorted(literalKeys(coreSource)), sorted(coreKeys), 'core navigation keys changed')
  assert.match(advancedSource, /collapsible\s*:\s*true/)
  assert.deepEqual(sorted(literalKeys(advancedSource)), sorted(advancedKeys), 'advanced navigation keys changed')

  const visibleSource = source.slice(coreStart, combinedStart)
  const visibleKeys = literalKeys(visibleSource).filter((key) => key !== 'translation')
  assert.deepEqual(sorted(visibleKeys), sorted(allVisibleKeys), 'visible navigation routes must remain complete')
  assert.match(advancedSource, /key\s*:\s*['"]translation['"][\s\S]*?hidden\s*:\s*true/)
})

test('Sidebar persists advanced navigation collapse and keeps active-item contrast tokens', () => {
  const source = read(paths.sidebar, 'Sidebar.vue')
  assert.match(source, /['"]sparrow\.sidebar\.advanced['"]/)
  assert.match(source, /localStorage\.getItem\(/)
  assert.match(source, /localStorage\.setItem\(/)

  const activeBlock = source.match(/\.item\.on\s*\{([\s\S]*?)\}/)
  assert.ok(activeBlock, 'Sidebar must keep a .item.on rule')
  assert.match(activeBlock[1], /background\s*:\s*var\(\s*--rome-primary-solid\s*\)/)
  assert.match(activeBlock[1], /color\s*:\s*var\(\s*--rome-primary-contrast\s*\)/)
})

test('PresetsCard exposes exactly three safe presets and revision-checked writes', () => {
  const source = read(paths.presets, 'PresetsCard.vue')
  const presetsBlock = source.slice(source.indexOf('const PRESETS'))
  const presetIds = [...presetsBlock.matchAll(/\bid\s*:\s*['"](personal|reasoning|pool)['"]/g)].map((match) => match[1])
  assert.deepEqual(sorted(presetIds), sorted(['personal', 'reasoning', 'pool']))

  const pathsInSource = [...source.matchAll(/['"](\/settings\/[a-z-]+)['"]/g)].map((match) => match[1])
  assert.ok(pathsInSource.length > 0, 'PresetsCard must declare backend setting paths')
  for (const path of pathsInSource) assert.ok(legalPresetPaths.has(path), 'illegal preset backend path: ' + path)
  assert.match(source, /ifMatch\s*:\s*revision/)
  assert.match(source, /api\.patch\(/)
  assert.match(source, /api\.get</)
})

test('SettingsPage provides search, common/advanced settings, presets and legacy section deep links', () => {
  const source = read(paths.settings, 'SettingsPage.vue')
  assert.match(source, /<SearchField\b|<input\b[^>]*\btype\s*=\s*['"]search['"]/i)
  assert.match(source, /sparrow\.settings\.advanced/)
  assert.match(source, /常用/)
  assert.match(source, /高级/)
  assert.match(source, /PresetsCard/)
  assert.match(source, /(?:route|to|location)\.query\.section|query\[['"]section['"]\]/)

  const activeNav = source.match(/\.nav\s+button\.on\s*\{([\s\S]*?)\}/)
  assert.ok(activeNav, 'SettingsPage must keep a .nav button.on rule')
  const usesAccentSoft = /background\s*:[^;]*--accent-soft/.test(activeNav[1]) && /color\s*:\s*var\(\s*--accent\s*\)/.test(activeNav[1])
  const usesSolidPrimary = /background\s*:[^;]*--rome-primary-solid/.test(activeNav[1]) && /color\s*:\s*var\(\s*--rome-primary-contrast\s*\)/.test(activeNav[1])
  assert.ok(usesAccentSoft || usesSolidPrimary, '.nav button.on must use a high-contrast background/foreground pair')
})

test('settings fields retain backend keys and expose advanced layering', () => {
  const source = read(paths.fields, 'fields.ts')
  for (const key of requiredFieldKeys) {
    assert.match(source, new RegExp('\\bkey\\s*:\\s*[\'\"]' + key + '[\'\"]'), 'missing backend field key: ' + key)
  }
  assert.match(source, /advanced\??\s*:\s*boolean/)
  assert.match(source, /advanced\s*:\s*true/)
})
