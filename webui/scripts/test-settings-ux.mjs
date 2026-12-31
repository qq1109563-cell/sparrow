import assert from 'node:assert/strict'
import { existsSync, readFileSync } from 'node:fs'
import { test } from 'node:test'
import * as Vue from 'vue'
import { compileScript, compileTemplate, parse } from 'vue/compiler-sfc'
import ts from 'typescript'

const paths = {
  disclosure: new URL('../src/components/ui/Disclosure.vue', import.meta.url),
  nav: new URL('../src/nav.ts', import.meta.url),
  sidebar: new URL('../src/components/shell/Sidebar.vue', import.meta.url),
  presets: new URL('../src/pages/settings/PresetsCard.vue', import.meta.url),
  settings: new URL('../src/pages/settings/SettingsPage.vue', import.meta.url),
  fields: new URL('../src/pages/settings/fields.ts', import.meta.url),
  ui: new URL('../src/stores/ui.ts', import.meta.url),
  palette: new URL('../src/components/shell/CommandPalette.vue', import.meta.url),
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
  const scriptCompiled = compileScript(descriptor, { id: 'test-disclosure-runtime' })
  const templateCompiled = compileTemplate({
    source: descriptor.template.content,
    filename: paths.disclosure.pathname,
    id: 'test-disclosure-runtime',
    compilerOptions: { bindingMetadata: scriptCompiled.bindings },
  })
  assert.deepEqual(templateCompiled.errors, [], 'Disclosure template must compile without errors')
  const js = ts.transpileModule(scriptCompiled.content, {
    compilerOptions: { module: ts.ModuleKind.CommonJS, target: ts.ScriptTarget.ES2022 },
  }).outputText
  const tplJs = ts.transpileModule(templateCompiled.code, {
    compilerOptions: { module: ts.ModuleKind.CommonJS, target: ts.ScriptTarget.ES2022 },
  }).outputText
  const mod = { exports: {} }
  const tplMod = { exports: {} }
  const VueStub = {
    ...Vue,
    Transition: { inheritAttrs: false, setup(_props, { slots }) { return () => slots.default?.() } },
  }
  function require(id) {
    if (id === 'vue') return VueStub
    if (id === '@lucide/vue') return { ChevronDown: { render: () => Vue.h('svg') } }
    return {}
  }
  new Function('require', 'exports', 'module', js)(require, mod.exports, mod)
  new Function('require', 'exports', 'module', tplJs)(require, tplMod.exports, tplMod)
  const Disclosure = mod.exports.default
  Disclosure.render = tplMod.exports.render

  function makeNode(tag) {
    return { tag, props: {}, children: [], parent: null, style: { display: '' }, classList: { add() {}, remove() {} } }
  }
  const renderer = Vue.createRenderer({
    createElement: (tag) => makeNode(tag),
    createText: (text) => ({ tag: '#text', text, parent: null }),
    createComment: (text) => ({ tag: '#comment', text, parent: null }),
    insert(child, parent, anchor) {
      child.parent = parent
      if (!parent.children) parent.children = []
      const idx = anchor ? parent.children.indexOf(anchor) : -1
      if (idx >= 0) parent.children.splice(idx, 0, child)
      else parent.children.push(child)
    },
    remove(child) {
      if (!child.parent?.children) return
      const idx = child.parent.children.indexOf(child)
      if (idx >= 0) child.parent.children.splice(idx, 1)
      child.parent = null
    },
    setText(node, text) { node.text = text },
    setElementText(node, text) { node.children = [{ tag: '#text', text, parent: node }] },
    patchProp(el, key, _prev, next) { el.props[key] = next },
    parentNode: (node) => node.parent,
    nextSibling(node) {
      const siblings = node.parent?.children || []
      const idx = siblings.indexOf(node)
      return idx >= 0 ? siblings[idx + 1] ?? null : null
    },
  })

  function findNode(root, predicate) {
    if (!root) return null
    if (predicate(root)) return root
    for (const child of root.children || []) {
      const found = findNode(child, predicate)
      if (found) return found
    }
    return null
  }

  function mount(props) {
    const emitted = []
    const root = makeNode('root')
    const state = Vue.reactive({ ...props })
    const app = renderer.createApp({
      setup: () => () => Vue.h(Disclosure, {
        ...state,
        'onUpdate:open': (v) => emitted.push(v),
      }),
    })
    app.mount(root)
    return {
      state,
      emitted,
      button: () => findNode(root, (n) => n.tag === 'button'),
      region: () => findNode(root, (n) => n.props?.role === 'region'),
      unmount: () => app.unmount(),
    }
  }

  // 1. Uncontrolled default closed: clicking trigger button must toggle aria-expanded & v-show region
  const uncontrolled = mount({ title: '高级选项' })
  try {
    assert.equal(uncontrolled.button().props['aria-expanded'], false)
    assert.equal(uncontrolled.region().style.display, 'none')
    uncontrolled.button().props.onClick()
    await Vue.nextTick()
    assert.equal(uncontrolled.button().props['aria-expanded'], true)
    assert.equal(uncontrolled.region().style.display, '')
    assert.deepEqual(uncontrolled.emitted, [true])
    uncontrolled.button().props.onClick()
    await Vue.nextTick()
    assert.equal(uncontrolled.button().props['aria-expanded'], false)
    assert.equal(uncontrolled.region().style.display, 'none')
    assert.deepEqual(uncontrolled.emitted, [true, false])
  } finally { uncontrolled.unmount() }

  // 2. Uncontrolled with defaultOpen: true
  const openedByDefault = mount({ title: '条件组', defaultOpen: true })
  try {
    assert.equal(openedByDefault.button().props['aria-expanded'], true)
    assert.notEqual(openedByDefault.region().style.display, 'none')
    openedByDefault.button().props.onClick()
    await Vue.nextTick()
    assert.equal(openedByDefault.button().props['aria-expanded'], false)
    assert.equal(openedByDefault.region().style.display, 'none')
    assert.deepEqual(openedByDefault.emitted, [false])
  } finally { openedByDefault.unmount() }

  // 3. Controlled v-model:open
  const controlled = mount({ title: '受控区', open: false })
  try {
    assert.equal(controlled.button().props['aria-expanded'], false)
    assert.equal(controlled.region().style.display, 'none')
    controlled.button().props.onClick()
    await Vue.nextTick()
    assert.equal(controlled.button().props['aria-expanded'], false)
    assert.equal(controlled.region().style.display, 'none')
    assert.deepEqual(controlled.emitted, [true])
    controlled.state.open = true
    await Vue.nextTick()
    assert.equal(controlled.button().props['aria-expanded'], true)
    assert.equal(controlled.region().style.display, '')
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
  assert.equal((visibleSource.match(/hidden\s*:\s*true/g) || []).length, 1, 'only translation should be hidden')
  assert.match(advancedSource, /key\s*:\s*['"]translation['"][\s\S]*?hidden\s*:\s*true/)
})

test('simple navigation keeps six常驻 items and separates three core extras', () => {
  const source = read(paths.nav, 'nav.ts')
  assert.equal((source.match(/simpleCore:\s*true/g) || []).length, 6)
  for (const key of ['overview', 'live', 'oauth', 'channels', 'keys', 'settings']) {
    const keyIndex = source.indexOf("key: '" + key + "'")
    assert.ok(keyIndex >= 0, 'missing simple navigation key ' + key)
    assert.match(source.slice(keyIndex, keyIndex + 180), /simpleCore:\s*true/)
  }
  const coreSource = source.slice(source.indexOf('export const coreNavGroups'), source.indexOf('export const advancedNavGroups'))
  for (const key of ['analytics', 'models', 'routing']) {
    assert.match(coreSource, new RegExp(`key:\\s*['"]${key}['"]`))
    const item = coreSource.match(new RegExp(`key:\\s*['"]${key}['"][^}]*`))?.[0] || ''
    assert.doesNotMatch(item, /simpleCore:\s*true/)
  }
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
  const presetsMatch = source.match(/const\s+PRESETS[\s\S]*?=\s*\[([\s\S]*?)\n\]/)
  assert.ok(presetsMatch, 'PresetsCard must define PRESETS array')
  const presetIds = [...presetsMatch[1].matchAll(/\bid\s*:\s*['"]([^'"]+)['"]/g)].map((match) => match[1])
  assert.deepEqual(sorted(presetIds), sorted(['personal', 'reasoning', 'pool']))

  const pathsInSource = [...source.matchAll(/['"](\/settings\/[a-z-]+)['"]/g)].map((match) => match[1])
  assert.ok(pathsInSource.length > 0, 'PresetsCard must declare backend setting paths')
  for (const path of pathsInSource) assert.ok(legalPresetPaths.has(path), 'illegal preset backend path: ' + path)
  assert.match(source, /ifMatch\s*:\s*revision/)
  assert.match(source, /api\.patch\(/)
  assert.match(source, /api\.get</)
})

test('SettingsPage provides 3+11 layers, cross-layer search and legacy deep links', () => {
  const source = read(paths.settings, 'SettingsPage.vue')
  assert.match(source, /<SearchField\b|<input\b[^>]*\btype\s*=\s*['"]search['"]/i)
  assert.match(source, /基础设置（3）/)
  assert.match(source, /专家参数（11）/)
  assert.match(source, /const BASIC = \[([\s\S]*?)\] as const/)
  assert.match(source, /const EXPERT = \[([\s\S]*?)\] as const/)
  const basicBlock = [...source.matchAll(/const BASIC = \[([\s\S]*?)\] as const/g)][0]?.[1] || ''
  const expertBlock = [...source.matchAll(/const EXPERT = \[([\s\S]*?)\] as const/g)][0]?.[1] || ''
  const basicIds = [...basicBlock.matchAll(/id:\s*['"]([^'"]+)['"]/g)].map((match) => match[1])
  const expertIds = [...expertBlock.matchAll(/id:\s*['"]([^'"]+)['"]/g)].map((match) => match[1])
  assert.equal(basicIds.length, 3)
  assert.equal(expertIds.length, 11)
  assert.deepEqual(basicIds, ['appearance', 'quota-monitor', 'web-ui'])
  assert.deepEqual(expertIds, ['retry-timeouts', 'channel-switches', 'notifications', 'cooldown', 'scoring', 'affinity', 'cch', 'concurrency', 'api-key-limits', 'api-key-guard', 'openai-ws'])
  assert.match(source, /PresetsCard/)
  assert.match(source, /(?:route|to|location)\.query\.section|query\[['"]section['"]\]/)
  assert.match(source, /sectionAliases[\s\S]*retry:\s*['"]retry-timeouts['"]/ )
  assert.match(source, /sectionAliases[\s\S]*timeouts:\s*['"]retry-timeouts['"]/ )
  assert.match(source, /sectionAliases[\s\S]*runtime:\s*['"]web-ui['"]/ )
  assert.match(source, /terms\.value\.every\(term => text\.includes\(term\)\)/)
  assert.match(source, /showExpert = computed/)

  const activeNav = source.match(/\.nav\s+button\.on\s*\{([\s\S]*?)\}/)
  assert.ok(activeNav, 'SettingsPage must keep a .nav button.on rule')
  const usesAccentSoft = /background\s*:[^;]*--accent-soft/.test(activeNav[1]) && /color\s*:\s*var\(\s*--accent\s*\)/.test(activeNav[1])
  const usesSolidPrimary = /background\s*:[^;]*--rome-primary-solid/.test(activeNav[1]) && /color\s*:\s*var\(\s*--rome-primary-contrast\s*\)/.test(activeNav[1])
  assert.ok(usesAccentSoft || usesSolidPrimary, '.nav button.on must use a high-contrast background/foreground pair')
})

test('CommandPalette exposes basic and expert settings commands for cross-layer search', () => {
  const source = read(paths.palette, 'CommandPalette.vue')
  const commands = [...source.matchAll(/id:\s*['"]settings:([^'"]+)['"]/g)].map((match) => match[1])
  assert.equal(commands.length, 14)
  assert.deepEqual(commands.slice(0, 3), ['appearance', 'quota', 'webui'])
  assert.deepEqual(commands.slice(3), ['retry', 'channel-switches', 'notifications', 'cooldown', 'scoring', 'affinity', 'cch', 'concurrency', 'apikey', 'keyguard', 'websocket'])
  assert.match(source, /c\.label\.toLowerCase\(\)\.includes\(q\)/)
  assert.match(source, /keywords/)
})

test('settings fields retain backend keys and expose advanced layering', () => {
  const source = read(paths.fields, 'fields.ts')
  for (const key of requiredFieldKeys) {
    assert.match(source, new RegExp('\\bkey\\s*:\\s*[\'\"]' + key + '[\'\"]'), 'missing backend field key: ' + key)
  }
  assert.match(source, /advanced\??\s*:\s*boolean/)
  assert.match(source, /advanced\s*:\s*true/)
})
