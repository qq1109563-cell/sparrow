import { createRouter, createWebHistory, type RouteLocationNormalizedLoaded } from 'vue-router'
import { nextTick } from 'vue'
import { loadSession, session, setSignedOutHandler } from '@/stores/session'
import { findNav, navItems } from '@/nav'
import { modulePages } from '@/pageRegistry'
import { closeInspector } from '@/stores/ui'

export const router = createRouter({
  history: createWebHistory('/ui/'),
  routes: [
    { path: '/login', name: 'login', component: () => import('@/pages/LoginPage.vue'), meta: { public: true, title: '登录' } },
    {
      path: '/',
      component: () => import('@/components/shell/AppShell.vue'),
      children: [
        { path: '', name: 'overview', component: () => import('@/pages/overview/OverviewPage.vue'), meta: { title: '概览' } },
        { path: 'live', name: 'live', component: () => import('@/pages/live/LivePage.vue'), meta: { title: '实时请求' } },
        { path: 'devices', name: 'devices', component: () => import('@/pages/DevicesPage.vue'), meta: { title: '登录设备' } },
        ...navItems
          .filter((item) => modulePages[item.key])
          .map((item) => ({ path: item.to.slice(1), name: item.key, component: modulePages[item.key], meta: { title: item.label } })),
        { path: 'planned/:key', redirect: (to: { params: Record<string, unknown> }) => findNav(String(to.params.key))?.to || '/' },
      ],
    },
    { path: '/:rest(.*)*', redirect: '/' },
  ],
})

const CHUNK_LOAD_ERROR = /(?:failed to fetch dynamically imported module|importing a module script failed|loading chunk .* failed|chunkloaderror)/i
const CHUNK_RELOAD_KEY = 'sparrow:router-chunk-reload'
let chunkReloadAttempted = false

function clearChunkReloadMarker(): void {
  try {
    window.sessionStorage.removeItem(CHUNK_RELOAD_KEY)
  } catch {
    // Storage can be unavailable in privacy-restricted contexts.
  }
}

router.onError((error, to) => {
  if (!CHUNK_LOAD_ERROR.test(String(error))) return

  let canReload = !chunkReloadAttempted
  try {
    canReload = canReload && window.sessionStorage.getItem(CHUNK_RELOAD_KEY) !== '1'
    if (canReload) window.sessionStorage.setItem(CHUNK_RELOAD_KEY, '1')
  } catch {
    // The in-memory marker still limits this to one reload when storage is unavailable.
  }

  if (canReload) {
    chunkReloadAttempted = true
    window.location.assign(router.resolve(to).href)
  }
})

router.beforeEach(async (to) => {
  if (session.status === 'unknown') {
    try {
      await loadSession()
    } catch {
      /* network failure: treat as anonymous so the login page can explain */
    }
  }
  if (to.meta.public) {
    if (to.name === 'login' && session.status === 'authenticated') return { name: 'overview' }
    return true
  }
  if (session.status !== 'authenticated') {
    return { name: 'login', query: to.fullPath !== '/' ? { next: to.fullPath } : {} }
  }
  return true
})

export function routeTitle(route: RouteLocationNormalizedLoaded): string {
  return typeof route.meta.title === 'string' && route.meta.title.trim() ? route.meta.title : 'Sparrow'
}

async function scrollContent(to: RouteLocationNormalizedLoaded, from: RouteLocationNormalizedLoaded): Promise<void> {
  await nextTick()
  const content = document.querySelector<HTMLElement>('.content')
  if (!content) return

  if (to.hash) {
    let hashId = to.hash.slice(1)
    try {
      hashId = decodeURIComponent(hashId)
    } catch {
      // Keep the raw fragment when a URL contains an invalid escape sequence.
    }
    const target = document.getElementById(hashId)
    if (target) {
      target.scrollIntoView({ block: 'start' })
      return
    }
  }

  const navigationChanged = to.fullPath.split('#', 1)[0] !== from.fullPath.split('#', 1)[0]
  if (navigationChanged) content.scrollTo({ top: 0, left: 0 })
}

router.afterEach((to, from) => {
  if (to.path !== from.path) {
    closeInspector()
  }
  // Pages share one scrolling container. Query changes reset it, while hash navigation targets its anchor.
  void scrollContent(to, from)
  const title = routeTitle(to)
  document.title = title === 'Sparrow' ? title : `${title} · Sparrow`
  clearChunkReloadMarker()
})

setSignedOutHandler(() => {
  const current = router.currentRoute.value
  if (!current.meta.public) router.replace({ name: 'login', query: { next: current.fullPath, expired: '1' } })
})
