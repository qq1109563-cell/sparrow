import assert from 'node:assert/strict'
import { existsSync, readFileSync } from 'node:fs'
import { test } from 'node:test'

const root = new URL('../src/', import.meta.url)

function read(relativePath) {
  const url = new URL(relativePath, root)
  assert.ok(existsSync(url), relativePath + ' must exist')
  return readFileSync(url, 'utf8')
}

function blockBetween(source, startMarker, endMarker) {
  const start = source.indexOf(startMarker)
  assert.ok(start >= 0, startMarker + ' must exist')
  const end = source.indexOf(endMarker, start)
  assert.ok(end > start, endMarker + ' must follow ' + startMarker)
  return source.slice(start, end)
}

test('Modal removes the global keydown listener when the dialog stack becomes empty', () => {
  const source = read('components/ui/Modal.vue')
  const pop = source.slice(source.indexOf('function popDialog'), source.indexOf('</script>'))
  assert.match(pop, /openStack\.splice\(i,\s*1\)/)
  assert.match(pop, /!openStack\.length\s*&&\s*listening/)
  assert.match(pop, /window\.removeEventListener\(\s*['"]keydown['"]\s*,\s*onKey\s*\)/)
  assert.match(pop, /listening\s*=\s*false/)
  assert.match(source, /onBeforeUnmount\(\(\)\s*=>\s*\{[\s\S]*?popDialog\(dialogId\)/)
})

test('Key and proxy creation have duplicate-click guards, and proxy input does not advertise http URLs', () => {
  const key = read('pages/keys/KeyCreateModal.vue')
  assert.match(key, /async function save\(\)[\s\S]*?\{[\s\S]*?if\s*\(saving\.value\)\s*return/)
  const proxy = read('pages/proxies/ProxyAddModal.vue')
  assert.match(proxy, /async function submitForm\(\)[\s\S]*?\{[\s\S]*?if\s*\(running\.value\)\s*return/)
  assert.match(proxy, /async function submitPaste\(\)[\s\S]*?\{[\s\S]*?if\s*\(running\.value\)\s*return/)
  assert.doesNotMatch(proxy, /http:\/\//i)
})

test('Presets avoid guessing from incomplete snapshots and retain revision-conflict retry flow', () => {
  const source = read('pages/settings/PresetsCard.vue')
  const current = blockBetween(source, 'const current = computed', 'const conflictItems')
  assert.match(source, /const incomplete = computed\(\(\)\s*=>\s*Object\.keys\(snapshot\.value\)\.length\s*<\s*Object\.keys\(groupNames\)\.length\)/)
  assert.match(current, /if\s*\(incomplete\.value\)\s*return\s+undefined/)
  assert.match(source, /err instanceof ApiError && err\.code === ['"]REVISION_CONFLICT['"]/) 
  assert.match(source, /async function retryConflicts\(\)/)
  assert.match(source, /<Btn[\s\S]*?@click="retryConflicts"/)
})

test('Retry defaults include recovery fields and API-key guard choices are independent of disclosure state', () => {
  const retry = read('pages/settings/RetrySection.vue')
  assert.match(retry, /function restoreRecommended\(\)[\s\S]*?value\.recovery\[key\]\s*=\s*true/)
  assert.match(retry, /draft\.recovery\[r\.key\]/)
  const guard = read('pages/settings/ApiKeyGuardSection.vue')
  const choice = blockBetween(guard, 'const choice = computed', 'function choose')
  assert.doesNotMatch(choice, /advancedOpen/)
  assert.match(choice, /draft\.value\?\.enabled/)
  const choose = blockBetween(guard, 'function choose', 'function restoreRecommended')
  assert.match(choose, /value === ['"]关闭['"]\)/)
  assert.doesNotMatch(choose, /res\.reset\(\)/)
})

test('Request detail gives explicit conclusions for common 403, 500, 502, 503 and 529 failures', () => {
  const source = read('pages/live/RequestDetail.vue')
  const start = source.indexOf('const failureConclusion = computed')
  const end = source.indexOf('const failureAction = computed', start)
  assert.ok(start >= 0 && end > start)
  const block = source.slice(start, end)
  assert.match(block, /failureStatus\.value === 403/)
  assert.match(block, /\[500, 502, 503\]\.includes\(failureStatus\.value \|\| 0\)/)
  assert.match(block, /failureStatus\.value === 529/)
  assert.match(block, /403 .*权限不足/)
  assert.match(block, /529 .*过载拥挤/)
})

test('Connect snippets use valid cURL continuations, clipboard fallback, and never persist plaintext keys', () => {
  const source = read('pages/keys/ConnectSnippetPanel.vue')
  assert.match(source, /curl \$\{v1Origin\.value\}\/chat\/completions/)
  assert.match(source, /-H "Authorization: Bearer \$\{keyText\.value\}"/)
  assert.match(source, /completions \\\\/)
  assert.match(source, /navigator\.clipboard\?\.writeText/)
  assert.match(source, /document\.execCommand\(\s*['"]copy['"]\s*\)/)
  assert.match(source, /document\.createElement\(\s*['"]textarea['"]\s*\)/)
  assert.doesNotMatch(source, /(?:localStorage|sessionStorage|indexedDB|document\.cookie|Storage\s*\()/)
  assert.match(source, /const keyText = computed\(\(\)\s*=>\s*props\.secret\s*\|\|\s*['"]<YOUR_API_KEY>['"]\)/)
})

test('Login page keeps mobile-safe input sizing and viewport scrolling', () => {
  const source = read('pages/LoginPage.vue')
  assert.match(source, /@media\s*\(max-width:\s*768px\)[\s\S]*?\.key-row input\s*\{[\s\S]*?font-size:\s*16px/)
  assert.match(source, /height:\s*100dvh/)
  assert.match(source, /max-height:\s*100dvh/)
  assert.match(source, /overflow-y:\s*auto/)
})

test('Channel detail and update flow clear every timer on unmount', () => {
  const channel = read('pages/channels/ChannelDetail.vue')
  const channelUnmount = blockBetween(channel, 'onBeforeUnmount(() =>', 'watch(() => props.id')
  assert.match(channelUnmount, /window\.clearInterval\(timer\)/)
  assert.match(channelUnmount, /window\.clearInterval\(ticker\)/)
  assert.match(channelUnmount, /clearRefreshTimers\(\)/)
  assert.match(channel, /for \(const id of refreshTimers\) window\.clearTimeout\(id\)/)
  const update = read('pages/updates/UpdateFlow.vue')
  const updateUnmount = blockBetween(update, 'onBeforeUnmount(() =>', 'function reset')
  assert.match(updateUnmount, /alive\s*=\s*false/)
  assert.match(updateUnmount, /for \(const cancel of pendingDelays\.values\(\)\) cancel\(\)/)
  assert.match(updateUnmount, /pendingDelays\.clear\(\)/)
  assert.match(update, /window\.clearTimeout\(id\)/)
})

test('Provider icons expose an accessible label and retain image-failure fallback state', () => {
  const source = read('components/ProviderIcon.vue')
  assert.match(source, /:aria-label=\"title \?\? tile\.label\"/)
  assert.match(source, /@error=\"failed = true\"/)
  assert.match(source, /failed[\s,}]/)
})

test('MCP snippets use one explicit YOUR_API_KEY placeholder everywhere', () => {
  const source = read('pages/mcp/McpPage.vue')
  assert.match(source, /Bearer <YOUR_API_KEY>/)
  assert.match(source, /&lt;YOUR_API_KEY&gt;/)
  assert.doesNotMatch(source, /YOUR_API_KEY_HERE|<API_KEY>|\{API_KEY\}|sk-[A-Za-z0-9]/)
})
