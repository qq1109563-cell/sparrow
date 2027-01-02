import assert from 'node:assert/strict'
import { readdirSync, readFileSync, statSync } from 'node:fs'
import { test } from 'node:test'

const srcRoot = new URL('../src/', import.meta.url)
const tokensPath = new URL('../src/styles/tokens.css', import.meta.url)
const uiPath = new URL('../src/stores/ui.ts', import.meta.url)
const indexPath = new URL('../index.html', import.meta.url)
const providersPath = new URL('../src/utils/providers.ts', import.meta.url)
const providerIconPath = new URL('../src/components/ProviderIcon.vue', import.meta.url)
const brandMarkPath = new URL('../src/components/shell/BrandMark.vue', import.meta.url)
const topbarPath = new URL('../src/components/shell/Topbar.vue', import.meta.url)
const commandPalettePath = new URL('../src/components/shell/CommandPalette.vue', import.meta.url)

const palettes = ['sky', 'lavender', 'mint', 'neutral', 'rose', 'snow']
const themes = ['light', 'dark']
const requiredVariables = [
  '--bg', '--surface-solid', '--text', '--text-2', '--text-3', '--accent',
  '--accent-soft', '--accent-line', '--accent-glow', '--accent-shadow',
  '--rome-title', '--rome-title-edge', '--rome-primary-solid', '--rome-primary-hover',
  '--rome-primary-contrast', '--rome-glass-edge', '--rome-glass-shadow',
  '--chart-primary', '--tooltip-bg', '--tooltip-border', '--tooltip-shadow',
  '--banner-overlay', '--text-green', '--text-red', '--text-orange',
]
const contrastVariables = ['--text', '--text-2', '--text-3', '--accent', '--text-green', '--text-red', '--text-orange']

function read(url) {
  return readFileSync(url, 'utf8')
}

function parseCssBlocks(css) {
  const blocks = []
  const blockPattern = /([^{}]+)\{([^{}]*)\}/g
  let match
  while ((match = blockPattern.exec(css)) !== null) {
    const header = match[1].replace(/\/\*[\s\S]*?\*\//g, '').trim()
    if (!header) continue
    const declarations = new Map()
    const declarationPattern = /(--[\w-]+)\s*:\s*([^;{}]+)(?:;|$)/g
    let declaration
    while ((declaration = declarationPattern.exec(match[2].replace(/\/\*[\s\S]*?\*\//g, ''))) !== null) {
      declarations.set(declaration[1], declaration[2].trim())
    }
    for (const selector of header.split(',').map((item) => item.trim()).filter(Boolean)) {
      blocks.push({ selector, declarations })
    }
  }
  return blocks
}

function normalizeSelector(selector) {
  return selector.replace(/[\"']/g, "'").replace(/\s+/g, '')
}

function selectorFor(theme, palette) {
  return ":root[data-theme='" + theme + "'][data-palette='" + palette + "']"
}

function findBlock(blocks, selector) {
  return blocks.find((block) => normalizeSelector(block.selector) === selector)
}

function hexColor(value, variable, selector) {
  const match = value.match(/^#([0-9a-f]{3}|[0-9a-f]{6})$/i)
  assert.ok(match, selector + ' ' + variable + ' must be a hex color, got ' + JSON.stringify(value))
  const digits = match[1].length === 3
    ? match[1].split('').map((digit) => digit + digit).join('')
    : match[1]
  return [0, 2, 4].map((offset) => Number.parseInt(digits.slice(offset, offset + 2), 16))
}

function relativeLuminance([red, green, blue]) {
  const linearize = (channel) => {
    const normalized = channel / 255
    return normalized <= 0.03928 ? normalized / 12.92 : ((normalized + 0.055) / 1.055) ** 2.4
  }
  return 0.2126 * linearize(red) + 0.7152 * linearize(green) + 0.0722 * linearize(blue)
}

function mixRgb(a, b, ratioA) {
  return a.map((channel, index) => Math.round(channel * ratioA + b[index] * (1 - ratioA)))
}

function contrastRatio(foreground, background) {
  const foregroundLuminance = relativeLuminance(foreground)
  const backgroundLuminance = relativeLuminance(background)
  const lighter = Math.max(foregroundLuminance, backgroundLuminance)
  const darker = Math.min(foregroundLuminance, backgroundLuminance)
  return (lighter + 0.05) / (darker + 0.05)
}

function paletteBlocks() {
  const blocks = parseCssBlocks(read(tokensPath))
  return themes.flatMap((theme) => palettes.map((palette) => {
    const selector = selectorFor(theme, palette)
    const block = findBlock(blocks, selector)
    assert.ok(block, 'missing ' + selector)
    return { theme, palette, selector, block }
  }))
}

test('tokens.css defines all palette/theme blocks and light/dark fallbacks', () => {
  const blocks = parseCssBlocks(read(tokensPath))
  for (const theme of themes) {
    const fallback = ":root[data-theme='" + theme + "']"
    assert.equal(blocks.filter((block) => normalizeSelector(block.selector) === fallback).length, 1, 'expected one fallback block for ' + theme)
  }
  for (const theme of themes) {
    for (const palette of palettes) {
      const selector = selectorFor(theme, palette)
      assert.equal(blocks.filter((block) => normalizeSelector(block.selector) === selector).length, 1, 'expected one block for ' + selector)
    }
  }
})

test('every palette/theme block contains the complete core token set', () => {
  for (const { selector, block } of paletteBlocks()) {
    for (const variable of requiredVariables) assert.ok(block.declarations.has(variable), selector + ' is missing ' + variable)
  }
})

test('palette/theme foreground tokens meet WCAG AA contrast on their surfaces', () => {
  for (const { selector, block } of paletteBlocks()) {
    const surface = hexColor(block.declarations.get('--surface-solid'), '--surface-solid', selector)
    for (const variable of contrastVariables) {
      const foreground = hexColor(block.declarations.get(variable), variable, selector)
      const ratio = contrastRatio(foreground, surface)
      assert.ok(ratio >= 4.5, selector + ' ' + variable + ' contrast ' + ratio.toFixed(2) + ':1 is below 4.5:1 on --surface-solid')
    }
    const primary = hexColor(block.declarations.get('--rome-primary-solid'), '--rome-primary-solid', selector)
    const primaryContrast = hexColor(block.declarations.get('--rome-primary-contrast'), '--rome-primary-contrast', selector)
    const primaryRatio = contrastRatio(primaryContrast, primary)
    assert.ok(primaryRatio >= 4.5, selector + ' --rome-primary-contrast contrast ' + primaryRatio.toFixed(2) + ':1 is below 4.5:1 on --rome-primary-solid')
    const accent = hexColor(block.declarations.get('--accent'), '--accent', selector)
    const textInverse = hexColor(block.declarations.get('--text-inverse'), '--text-inverse', selector)
    const inverseRatio = contrastRatio(textInverse, accent)
    assert.ok(inverseRatio >= 4.5, selector + ' --text-inverse contrast ' + inverseRatio.toFixed(2) + ':1 is below 4.5:1 on --accent')
    const red = hexColor(block.declarations.get('--red'), '--red', selector)
    const textRed = hexColor(block.declarations.get('--text-red'), '--text-red', selector)
    const text = hexColor(block.declarations.get('--text'), '--text', selector)
    const dangerFg = mixRgb(textRed, text, 0.76)
    const dangerHoverBg = mixRgb(red, surface, 0.24)
    const dangerHoverRatio = contrastRatio(dangerFg, dangerHoverBg)
    assert.ok(dangerHoverRatio >= 4.5, selector + ' danger hover contrast ' + dangerHoverRatio.toFixed(2) + ':1 is below 4.5:1')
  }
})

test('ui store declares the six palettes and preserves compatibility storage keys', () => {
  const source = read(uiPath)
  assert.match(source, /export\s+type\s+PaletteId\s*=\s*'sky'\s*\|\s*'lavender'\s*\|\s*'mint'\s*\|\s*'neutral'\s*\|\s*'rose'\s*\|\s*'snow'/)
  const palettesBlock = source.match(/export\s+const\s+PALETTES[\s\S]*?=\s*\[([\s\S]*?)\n\]/)
  assert.ok(palettesBlock, 'ui.ts must define PALETTES array')
  const declaredIds = [...palettesBlock[1].matchAll(/\bid\s*:\s*'([^']+)'/g)].map((m) => m[1])
  assert.deepEqual(declaredIds, palettes)
  assert.match(source, /DEFAULT_PALETTE\s*:\s*PaletteId\s*=\s*'sky'/)
  assert.match(source, /localStorage\.getItem\(\s*['\"]sparrow\.palette['\"]\s*\)/)
  assert.match(source, /localStorage\.setItem\(\s*['\"]sparrow\.palette['\"]\s*,/)
  assert.match(source, /localStorage\.getItem\(\s*['\"]parrot\.theme['\"]\s*\)/)
  assert.match(source, /localStorage\.setItem\(\s*['\"]parrot\.theme['\"]\s*,/)
  assert.match(source, /localStorage\.getItem\(\s*['\"]parrot\.privacy['\"]\s*\)/)
  assert.match(source, /localStorage\.setItem\(\s*['\"]parrot\.privacy['\"]\s*,/)
})

test('index.html applies the stored palette before first render and observes palette changes', () => {
  const source = read(indexPath)
  assert.match(source, /localStorage\.getItem\(\s*['\"]sparrow\.palette['\"]\s*\)/)
  assert.match(source, /root\.dataset\.palette\s*=\s*palette/)
  assert.match(source, /new\s+MutationObserver\s*\(/)
  assert.match(source, /attributeFilter\s*:[\s\S]*['\"]data-palette['\"]/)
  assert.doesNotMatch(source, /catch\s*\([^)]*\)\s*\{\s*root\.dataset\.theme\s*=\s*['\"]dark['\"]/)
})

const forbiddenRomeColors = new Set([
  '#ee4480', '#ff8fb4', '#ff7aa8', '#ffa3c2', '#c42663', '#59122f', '#1e1530',
  '#ff9dbd', '#fff8f9', '#ffe3c8', '#f8e8ee', '#fff6f9', '#fffdfe', '#fdf4f7',
  '#fef9fb', '#f8dde7', '#fbf1f5', '#f0dbe4', '#e3c9d4', '#52243a', '#6e4258',
  '#7a4b63', '#fdebf1', '#ffe4ed', '#c4264a', '#965408', '#2a1a36', '#54405b',
  '#2a1d38', '#241930', '#453056', '#2c1e39', '#3f2c4c', '#33233f', '#4d3050',
  '#b99eae', '#dcc4d1', '#fbeef4', '#ff8b98', '#f5bf65', '#f2b7cb', '#f3b1c9',
  '#f2dbe6', '#fff0f5', '#fff1f6', '#fff3f7', '#fff5f7', '#ffe8f0', '#ffd0e1',
  '#ffe0eb', '#ffe1ec', '#d8a5bb', '#ecd2dd', '#eadcf0', '#ead8f0', '#be8cba',
  '#5a304f', '#6f4b70', '#814467', '#6d3e62', '#9d2857', '#bd356b',
])
const sourceExtensions = new Set(['.css', '.html', '.js', '.mjs', '.ts', '.tsx', '.vue'])

function sourceFiles(directory = srcRoot, relative = '') {
  const files = []
  const base = directory.href.endsWith('/') ? directory : new URL(directory.href + '/')
  for (const entry of readdirSync(directory)) {
    const absolute = new URL(entry, base)
    const nextRelative = relative ? relative + '/' + entry : entry
    if (statSync(absolute).isDirectory()) files.push(...sourceFiles(absolute, nextRelative))
    else if (sourceExtensions.has(entry.slice(entry.lastIndexOf('.')).toLowerCase())) files.push({ absolute, relative: nextRelative })
  }
  return files
}

test('src has no hard-coded Rome pink/plum colors outside the palette token owners', () => {
  const excluded = new Set(['styles/tokens.css', 'stores/ui.ts', 'components/PalettePicker.vue'])
  const hits = []
  for (const file of sourceFiles()) {
    if (excluded.has(file.relative)) continue
    const source = read(file.absolute)
    const pattern = /#[0-9a-f]{6}/gi
    let match
    while ((match = pattern.exec(source)) !== null) {
      if (forbiddenRomeColors.has(match[0].toLowerCase())) {
        const line = source.slice(0, match.index).split('\n').length
        hits.push(file.relative + ':' + line + ':' + match[0])
      }
    }
  }
  assert.deepEqual(hits, [], 'found hard-coded Rome colors outside allowed files\n' + hits.join('\n'))
})


test('character themes register all 8 anime + classic personas with assets, scenes, and boot hydration', () => {
  const uiSource = read(uiPath)
  const indexSource = read(indexPath)
  const romeCss = read(new URL('../src/styles/rome.css', import.meta.url))
  const loginSource = read(new URL('../src/pages/LoginPage.vue', import.meta.url))
  const bannerSource = read(new URL('../src/components/rome/RomeBanner.vue', import.meta.url))
  const pickerSource = read(new URL('../src/components/PalettePicker.vue', import.meta.url))
  const appearanceSource = read(new URL('../src/pages/settings/AppearanceSection.vue', import.meta.url))
  const cmdSource = read(new URL('../src/components/shell/CommandPalette.vue', import.meta.url))
  const charIds = ['rome', 'cyber', 'skyline', 'sakura', 'minimal', 'glass', 'nature', 'cosmos']
  for (const id of charIds) {
    assert.match(uiSource, new RegExp(`id:\\s*'${id}'`), `ui.ts missing character theme ${id}`)
  }
  assert.match(indexSource, /sparrow\.character/)
  assert.match(indexSource, /root\.dataset\.character\s*=\s*character/)
  assert.match(romeCss, /:root\[data-character='minimal'\]\s*\{[\s\S]*--rome-scene:\s*none/)
  for (const id of ['cyber', 'skyline', 'sakura', 'glass', 'nature', 'cosmos']) {
    assert.match(romeCss, new RegExp(`:root\\[data-theme='light'\\]\\[data-character='${id}'\\]`))
    assert.match(romeCss, new RegExp(`:root\\[data-theme='dark'\\]\\[data-character='${id}'\\]`))
    for (const suffix of ['day', 'night', 'hero', 'thumb']) {
      const assetPath = new URL(`../src/assets/characters/${id}_${suffix}.webp`, import.meta.url)
      assert.ok(statSync(assetPath).size > 400, `missing or empty ${id}_${suffix}.webp`)
    }
  }
  assert.match(loginSource, /CHARACTER_THEME_ART/)
  assert.match(loginSource, /minimal-layout/)
  assert.match(bannerSource, /CHARACTER_THEME_ART/)
  assert.match(bannerSource, /is-minimal/)
  assert.match(bannerSource, /has-character[\s\S]*max-width:\s*767px|max-width:\s*767px[\s\S]*has-character/)
  assert.match(pickerSource, /role="dialog"/)
  assert.match(pickerSource, /role="radiogroup"/)
  assert.match(pickerSource, /经典场景/)
  assert.match(pickerSource, /同步推荐配色/)
  assert.match(appearanceSource, /setCharacterTheme\(DEFAULT_CHARACTER_THEME\)/)
  assert.match(appearanceSource, /经典场景/)
  assert.match(appearanceSource, /moveCharacter/)
  assert.match(read(new URL('../src/components/ui/Empty.vue', import.meta.url)), /CHARACTER_THEME_ART/)
  assert.match(cmdSource, /切换二次元人物/)
  assert.match(cmdSource, /切换经典场景/)
})

test('character theme store validates runtime persistence and invalid fallback', async () => {
  const storage = new Map()
  const dataset = {}
  const prevStorage = globalThis.localStorage
  const prevDocument = globalThis.document
  globalThis.localStorage = {
    getItem: (k) => (storage.has(k) ? storage.get(k) : null),
    setItem: (k, v) => { storage.set(k, String(v)) },
    removeItem: (k) => { storage.delete(k) },
  }
  globalThis.document = {
    documentElement: { dataset },
    createElement: () => ({ style: {} }),
  }
  try {
    const mod = await import(`../src/stores/ui.ts?char-test=${Date.now()}`)
    mod.setCharacterTheme('sakura')
    assert.equal(mod.ui.character, 'sakura')
    assert.equal(storage.get('sparrow.character'), 'sakura')
    assert.equal(dataset.character, 'sakura')
    mod.setCharacterTheme('invalid-theme')
    assert.equal(mod.ui.character, 'rome')
    assert.equal(storage.get('sparrow.character'), 'rome')
    assert.equal(dataset.character, 'rome')
  } finally {
    globalThis.localStorage = prevStorage
    globalThis.document = prevDocument
  }
})

test('provider avatar contract exposes official branding preference', () => {
  const source = read(providersPath)
  assert.match(source, /export\s+function\s+brandLogoUrl\s*\(/)
  assert.match(source, /export\s+function\s+providerAvatar\s*\([\s\S]*?preferOfficial\?\s*:\s*boolean/)
})

test('ProviderIcon uses the current character category for official avatars', () => {
  const source = read(providerIconPath)
  assert.match(source, /currentCharacterThemeOption\(\)\.category/)
  assert.match(source, /providerAvatar[\s\S]*preferOfficial/)
})

test('brand mark and topbar respond to ui.character changes', () => {
  const brandMark = read(brandMarkPath)
  const topbar = read(topbarPath)
  for (const source of [brandMark, topbar]) {
    assert.match(source, /currentCharacterThemeOption\(\)/)
    assert.match(source, /ui\.character/)
    assert.match(source, /CHARACTER_THEME_ART/)
  }
  assert.match(brandMark, /characterArt/)
  assert.match(topbar, /characterThemeArt/)
  assert.match(topbar, /<PalettePicker class="topbar-palette" mode="popover"/, 'Topbar must keep direct theme/palette switcher visible')
})

test('CommandPalette includes snow palette keywords', () => {
  const source = read(commandPalettePath)
  assert.match(source, /palette\.id\s*===\s*'snow'/)
  assert.match(source, /snow/)
})
