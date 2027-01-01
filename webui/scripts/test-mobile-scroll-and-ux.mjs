import assert from 'node:assert/strict'
import { existsSync, readFileSync } from 'node:fs'
import { test } from 'node:test'

const sourceRoot = new URL('../src/', import.meta.url)

function read(relativePath) {
  const url = new URL(relativePath, sourceRoot)
  assert.ok(existsSync(url), relativePath + ' must exist')
  return readFileSync(url, 'utf8')
}

function cssBlock(source, marker, endMarker) {
  const start = source.indexOf(marker)
  assert.ok(start >= 0, marker + ' must exist')
  const end = endMarker ? source.indexOf(endMarker, start) : -1
  return source.slice(start, end > start ? end : source.length)
}

test('scrollLock uses real module behavior for nested locks and idempotent release', async () => {
  const previousDocument = globalThis.document
  const style = { overflow: 'scroll', overscrollBehavior: 'auto' }
  Object.defineProperty(globalThis, 'document', { configurable: true, writable: true, value: { body: { style } } })
  try {
    const moduleUrl = new URL('../src/utils/scrollLock.ts?mobile-scroll-test=1', import.meta.url)
    const { acquireScrollLock } = await import(moduleUrl.href)
    const releaseFirst = acquireScrollLock()
    assert.equal(style.overflow, 'hidden')
    assert.equal(style.overscrollBehavior, 'none')
    const releaseSecond = acquireScrollLock()
    releaseFirst()
    assert.equal(style.overflow, 'hidden', 'the first release must not unlock a nested lock')
    assert.equal(style.overscrollBehavior, 'none')
    releaseFirst()
    assert.equal(style.overflow, 'hidden', 'releasing the same lock twice must be idempotent')
    releaseSecond()
    assert.equal(style.overflow, 'scroll', 'the last release restores the original overflow')
    assert.equal(style.overscrollBehavior, 'auto', 'the last release restores the original overscroll behavior')
    const releaseThird = acquireScrollLock()
    assert.equal(style.overflow, 'hidden')
    releaseThird()
    assert.equal(style.overflow, 'scroll')
  } finally {
    if (previousDocument === undefined) delete globalThis.document
    else globalThis.document = previousDocument
  }
})

test('mobile CSS releases the desktop overflow lock and keeps the login page scrollable', () => {
  const base = read('styles/base.css')
  const baseMobile = cssBlock(base, '@media (max-width: 767px)', '::selection')
  assert.match(baseMobile, /html,\s*body[\s\S]*?overflow-x:\s*clip/)
  assert.match(baseMobile, /html,\s*body[\s\S]*?overflow-y:\s*auto/)
  assert.doesNotMatch(baseMobile, /overflow:\s*hidden/)
  const shell = read('components/shell/AppShell.vue')
  const mobileShell = cssBlock(shell, '.shell.mobile {', '@media (max-width: 1279px)')
  assert.match(mobileShell, /\.shell\.mobile[\s\S]*?overflow:\s*visible/)
  assert.match(mobileShell, /\.mobile \.main[\s\S]*?overflow:\s*visible/)
  assert.match(mobileShell, /\.mobile \.content[\s\S]*?overflow:\s*visible/)
  assert.doesNotMatch(mobileShell, /overflow:\s*hidden/)
  const login = read('pages/LoginPage.vue')
  const mobileLogin = cssBlock(login, '@media (max-width: 767px)', '@media (max-width: 480px)')
  assert.match(mobileLogin, /max-height:\s*none/)
  assert.match(mobileLogin, /min-height:\s*100dvh/)
  assert.match(mobileLogin, /overflow:\s*visible/)
  assert.doesNotMatch(mobileLogin, /overflow:\s*hidden/)
  const topbar = read('components/shell/Topbar.vue')
  const topbarMobile = cssBlock(topbar, '@media (max-width: 767px)', '</style>')
  assert.match(topbarMobile, /\.topbar[\s\S]*?position:\s*sticky/)
  assert.match(topbarMobile, /top:\s*0/)
})

test('router resets both the browser window and the content scroller', () => {
  const source = read('router.ts')
  assert.match(source, /window\.scrollTo\(0,\s*0\)/)
  assert.match(source, /content\?\.scrollTo\(\{\s*top:\s*0,\s*left:\s*0\s*\}\)/)
})

test('OAuth page does not install a global touchmove page-scroll interceptor', () => {
  const source = read('pages/oauth/OAuthPage.vue')
  assert.doesNotMatch(source, /(?:window|document)\.addEventListener\(\s*['"]touchmove['"]/) 
  assert.doesNotMatch(source, /(?:window|document)\.removeEventListener\(\s*['"]touchmove['"]/) 
})

test('operation polling accepts AbortSignal and enforces a timeout deadline', () => {
  const source = read('api/operations.ts')
  assert.match(source, /signal\?:\s*AbortSignal/)
  assert.match(source, /timeoutMs\?:\s*number/)
  assert.match(source, /DEFAULT_OPERATION_TIMEOUT_MS/)
  assert.match(source, /window\.setTimeout\(\(\) => \{[\s\S]*?abortReason\.value\s*=\s*['"]timeout['"]/) 
  assert.match(source, /operationTimeoutError\(timeoutMs\)/)
  assert.match(source, /api\.get<Operation>\([^\n]+controller\.signal/)
})

test('SecretModal confirms before closing an uncopied one-time secret', () => {
  const source = read('pages/keys/SecretModal.vue')
  const close = cssBlock(source, 'async function requestClose()', '</script>')
  assert.match(close, /if\s*\(!copied\.value\)/)
  assert.match(close, /await confirmAction\(/)
  assert.match(close, /关闭后无法再次查看/)
  assert.match(close, /if\s*\(!ok\) return/)
  assert.match(close, /emit\('close'\)/)
})

test('BodyViewer formats JSON and has an execCommand clipboard fallback', () => {
  const source = read('pages/live/BodyViewer.vue')
  assert.match(source, /JSON\.parse\(text\)/)
  assert.match(source, /JSON\.stringify\(JSON\.parse\(text\),\s*null,\s*2\)/)
  assert.match(source, /function copyWithExecCommand\(text:\s*string\)/)
  assert.match(source, /document\.execCommand\(\s*['"]copy['"]\s*\)/)
  assert.match(source, /navigator\.clipboard\.writeText/)
})

test('heavy account, error-rule, and settings sections are async components', () => {
  for (const [file, imports] of [
    ['pages/oauth/AccountDetail.vue', 2],
    ['pages/errorRules/ErrorRulesPage.vue', 2],
    ['pages/settings/SettingsPage.vue', 3],
  ]) {
    const source = read(file)
    assert.match(source, /import\s*\{[^}]*defineAsyncComponent/)
    const count = (source.match(/defineAsyncComponent\(\(\) => import\(/g) || []).length
    assert.ok(count >= imports, `${file} should define at least ${imports} async imports`)
  }
})
