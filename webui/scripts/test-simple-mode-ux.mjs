import assert from 'node:assert/strict'
import { existsSync, readFileSync } from 'node:fs'
import { test } from 'node:test'

const paths = {
  ui: new URL('../src/stores/ui.ts', import.meta.url),
  nav: new URL('../src/nav.ts', import.meta.url),
  sidebar: new URL('../src/components/shell/Sidebar.vue', import.meta.url),
  tabbar: new URL('../src/components/shell/TabBar.vue', import.meta.url),
  onboarding: new URL('../src/pages/overview/OnboardingCard.vue', import.meta.url),
  overview: new URL('../src/pages/overview/OverviewPage.vue', import.meta.url),
  data: new URL('../src/pages/overview/data.ts', import.meta.url),
  snippet: new URL('../src/pages/keys/ConnectSnippetPanel.vue', import.meta.url),
  secret: new URL('../src/pages/keys/SecretModal.vue', import.meta.url),
  keyCreate: new URL('../src/pages/keys/KeyCreateModal.vue', import.meta.url),
  providers: new URL('../src/utils/providers.ts', import.meta.url),
  channels: new URL('../src/pages/channels/ChannelCreateModal.vue', import.meta.url),
}
function read(url, label) {
  assert.ok(existsSync(url), label + ' must exist')
  return readFileSync(url, 'utf8')
}

test('UI mode persists simple/expert and migrates legacy advanced preferences once', () => {
  const source = read(paths.ui, 'ui.ts')
  assert.match(source, /export type UiMode = ['"]simple['"] \| ['"]expert['"]/ )
  assert.match(source, /localStorage\.getItem\(['"]sparrow\.mode['"]\)/)
  assert.match(source, /stored === ['"]simple['"] \|\| stored === ['"]expert['"]/ )
  assert.match(source, /sparrow\.settings\.advanced/)
  assert.match(source, /sparrow\.sidebar\.advanced/)
  assert.match(source, /legacy\.some\(\(value\) => value === ['"]1['"] \|\| value === ['"]true['"]\)/)
  assert.match(source, /localStorage\.setItem\(['"]sparrow\.mode['"], mode\)/)
  assert.match(source, /export function setMode\(mode: UiMode\)/)
  assert.match(source, /export function toggleMode\(\)/)
})

test('Sidebar keeps six simple items, exposes more and advanced collapsible groups, and reveals active routes', () => {
  const nav = read(paths.nav, 'nav.ts')
  const sidebar = read(paths.sidebar, 'Sidebar.vue')
  assert.equal((nav.match(/simpleCore:\s*true/g) || []).length, 6)
  assert.match(sidebar, /items\.filter\(\(item\) => item\.simpleCore\)/)
  assert.match(sidebar, /label: ['"]更多功能['"]/) 
  assert.match(sidebar, /advancedGroups\.value/)
  assert.match(sidebar, /group\.collapsible && !isGroupExpanded\(group\)/)
  assert.match(sidebar, /const advancedStorageKey = ['"]sparrow\.sidebar\.advanced['"]/) 
  assert.match(sidebar, /localStorage\.getItem\(advancedStorageKey\)/)
  assert.match(sidebar, /localStorage\.setItem\(advancedStorageKey, expanded \? ['"]1['"] : ['"]0['"]\)/)
  assert.match(sidebar, /if \(routeInMore\.value \|\| routeInAdvanced\.value\) ui\.tempRevealRoute = route\.path/)
  assert.match(sidebar, /ui\.isExpert \|\| moreExpanded\.value \|\| routeInMore\.value/)
  assert.match(sidebar, /ui\.isExpert \|\| advancedExpanded\.value \|\| routeInAdvanced\.value/)
  const tabbar = read(paths.tabbar, 'TabBar.vue')
  assert.match(tabbar, /const ADVANCED_STORAGE_KEY = ['"]sparrow\.sidebar\.advanced['"]/) 
  assert.match(tabbar, /localStorage\.setItem\(ADVANCED_STORAGE_KEY, advancedOpen\.value \? ['"]1['"] : ['"]0['"]\)/)
})

test('OnboardingCard contains exactly three steps and derives completion from upstream, key and successful request state', () => {
  const source = read(paths.onboarding, 'OnboardingCard.vue')
  const data = read(paths.data, 'overview data.ts')
  const stepBlock = source.match(/const steps = computed\(\(\) => \[([\s\S]*?)\]\)/)?.[1] || ''
  assert.equal((stepBlock.match(/title:/g) || []).length, 3)
  assert.match(source, /hasUpstream\.value/)
  assert.match(source, /hasApiKey\.value/)
  assert.match(source, /hasSuccessRequest\.value/)
  assert.match(source, /completed = computed/)
  assert.match(source, /已完成 \{\{ completed \}\} \/ 3/)
  assert.match(source, /ConnectSnippetPanel :secret="null"/)
  assert.match(data, /export const hasUpstream = computed/)
  assert.match(data, /export const hasApiKey = computed/)
  assert.match(data, /export const hasSuccessRequest = computed/)
  assert.match(data, /ov\.sawSuccess \|\|/)
  assert.match(data, /lifetime\.value\?\.successCount/)
  const overview = read(paths.overview, 'OverviewPage.vue')
  assert.match(overview, /const complete = computed/)
  assert.match(overview, /!dismissed\.value && !complete\.value/)
})

test('ConnectSnippetPanel generates origin, v1 and MCP URLs and never persists plaintext keys', () => {
  const source = read(paths.snippet, 'ConnectSnippetPanel.vue')
  assert.match(source, /cleanPublicUrl\(value: string \| null \| undefined\)/)
  assert.match(source, /const v1Origin = computed/)
  assert.match(source, /const mcpUrl = computed/)
  assert.match(source, /const keyText = computed\(\(\) => props\.secret \|\| ['"]<YOUR_API_KEY>['"]\)/)
  assert.match(source, /api\.get<Schemas\['WebUiSettingsData'\]>\(['"]\/settings\/web-ui['"]\)/)
  assert.doesNotMatch(source, /localStorage|sessionStorage|document\.cookie/)
  assert.match(source, /真实 API Key 只会在创建后的一次性弹窗中出现/)
  const secret = read(paths.secret, 'SecretModal.vue')
  assert.match(secret, /一次性 API Key 密钥/)
  assert.match(secret, /关闭后无法再次查看/)
  const create = read(paths.keyCreate, 'KeyCreateModal.vue')
  assert.match(create, /secret\.value = ['"]['"]/)
  assert.match(create, /emit\(['"]created['"], created, res\.data\.secret\)/)
})

test('Provider avatar set keeps eleven Rome head imports and channel picker filters to Rome-supported providers', () => {
  const providers = read(paths.providers, 'providers.ts')
  const imports = [...providers.matchAll(/^import .* from ['"]@\/assets\/rome\/([^'"]+_h\.webp)['"]/gm)].map((match) => match[1])
  assert.equal(imports.length, 13)
  assert.deepEqual(imports, ['s_claude_h.webp', 's_gpt_h.webp', 's_ds_h.webp', 's_qwen_h.webp', 's_kimi_h.webp', 's_minimax_h.webp', 's_gemini_h.webp', 's_grok_h.webp', 's_glm_h.webp', 's_doubao_h.webp', 's_workbuddy_h.webp', 's_opencode_h.webp', 's_opendesign_h.webp'])
  assert.match(providers, /const ROME_FACES: Record<string, string> = \{/)
  assert.match(providers, /export function romeFaceUrl\(/)
  assert.match(providers, /export function providerAvatar\(/)
  const channels = read(paths.channels, 'ChannelCreateModal.vue')
  assert.match(channels, /import \{ romeFaceUrl \} from ['"]@\/utils\/providers['"]/)
  assert.match(channels, /const EXTRA_VISIBLE_PROVIDERS = new Set\(\['opencode-go', 'opendesign'\]\)/)
  assert.match(channels, /Boolean\(romeFaceUrl\(p\.id\)\) \|\| EXTRA_VISIBLE_PROVIDERS\.has\(p\.id\)/)
  assert.match(channels, /v-for="p in providers"/)
  assert.match(channels, /ProviderIcon :provider="p.id"/)
})


// Evaluate the TS utilities in memory with Vite assets and date formatting stubbed.
async function loadUtility(url, dependencies) {
  const { default: ts } = await import('typescript')
  const source = read(url, url.pathname).replace(/^const urls = import\.meta\.glob.*$/m, 'const urls = {}')
  const { outputText } = ts.transpileModule(source, {
    compilerOptions: { module: ts.ModuleKind.CommonJS, target: ts.ScriptTarget.ES2022 },
  })
  const exports = {}
  function resolve(id) {
    if (id.endsWith('.webp')) return { default: id }
    assert.ok(Object.hasOwn(dependencies, id), 'unexpected import ' + id)
    return dependencies[id]
  }
  new Function('exports', 'require', outputText)(exports, resolve)
  return exports
}

test('OpenDesign OAuth alias resolves to the registered SVG', async () => {
  const icons = new URL('../src/assets/provider-icons/', import.meta.url)
  const manifest = JSON.parse(read(new URL('manifest.json', icons), 'provider manifest'))
  const { channelProvider } = await loadUtility(paths.providers, {
    '@/assets/provider-icons/manifest.json': { default: manifest },
  })
  assert.equal(channelProvider('oauth:open-design:u1'), 'opendesign')
  assert.equal(manifest.opendesign, 'opendesign.svg')
  assert.ok(existsSync(new URL(manifest.opendesign, icons)))
})

test('reset cards show expiry by label or note, while regular windows count down', async () => {
  const { usageTimeText, usageTimeTitle } = await loadUtility(new URL('oauthPause.ts', paths.providers), {
    '@/utils/format': { dateTime: at => at.slice(0, 10) },
  })
  const resetsAt = '2030-01-01T12:00:00Z'
  const countdown = () => '1 小时后重置'
  for (const item of [{ label: '重置卡', resetsAt }, { note: 'resetsAt=最近到期', resetsAt }]) {
    assert.equal(usageTimeText(item, countdown), '2030-01-01 到期')
    assert.equal(usageTimeTitle(item), '到期：2030-01-01')
  }
  assert.equal(usageTimeText({ label: '5 小时', resetsAt }, countdown), countdown())
})

test('resetting AddAccountModal clears the previous proxy target', () => {
  const source = read(new URL('../src/pages/oauth/AddAccountModal.vue', import.meta.url), 'AddAccountModal')
  const reset = source.match(/function reset\(\): void \{([\s\S]*?)^\}/m)?.[1] || ''
  assert.match(reset, /^\s*proxyTarget\.value\s*=\s*(['"])\1\s*;?\s*$/m)
})
