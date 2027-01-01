<script setup lang="ts">
import { computed, ref, watch } from 'vue'
import { useRoute } from 'vue-router'
import { ChevronDown, SlidersHorizontal } from '@lucide/vue'
import { visibleNavGroups as sourceNavGroups, type NavGroup, type NavItem } from '@/nav'
import { eventLink } from '@/api/events'
import { live, qps } from '@/stores/live'
import { goPage } from '@/links'
import Spark from '@/components/ui/Spark.vue'
import { system } from '@/stores/system'
import { duration } from '@/utils/format'
import { setMode, ui } from '@/stores/ui'
import BrandMark from './BrandMark.vue'
import StatusDot from '@/components/ui/StatusDot.vue'

defineProps<{ rail?: boolean }>()

const route = useRoute()
const advancedStorageKey = 'sparrow.sidebar.advanced'

function readAdvancedExpanded(): boolean {
  if (typeof window === 'undefined') return false
  try {
    return window.localStorage.getItem(advancedStorageKey) === '1'
  } catch {
    return false
  }
}

const advancedExpanded = ref(readAdvancedExpanded())
const moreExpanded = ref(false)
const coreGroups = computed(() => sourceNavGroups.filter((group) => !group.advanced))
const advancedGroups = computed(() => sourceNavGroups.filter((group) => group.advanced))
const simpleGroups = computed(() => coreGroups.value.map((group) => ({ ...group, items: group.items.filter((item) => item.simpleCore) })).filter((group) => group.items.length))
const moreItems = computed(() => coreGroups.value.flatMap((group) => group.items.filter((item) => !item.simpleCore)))
const advancedItems = computed(() => advancedGroups.value.flatMap((group) => group.items))
const navGroups = computed<NavGroup[]>(() => [
  ...simpleGroups.value,
  ...(moreItems.value.length ? [{ label: '更多功能', items: moreItems.value, collapsible: true } satisfies NavGroup] : []),
  ...advancedGroups.value,
])
const routeInMore = computed(() => moreItems.value.some((item) => active(item)))
const routeInAdvanced = computed(() => advancedItems.value.some((item) => active(item)))

watch(advancedExpanded, (expanded) => {
  if (typeof window === 'undefined') return
  try {
    window.localStorage.setItem(advancedStorageKey, expanded ? '1' : '0')
  } catch {
    // Storage can be unavailable in privacy-restricted browser contexts.
  }
})

watch(
  () => route.path,
  () => {
    if (routeInMore.value) moreExpanded.value = true
    if (routeInAdvanced.value) advancedExpanded.value = true
    if (routeInMore.value || routeInAdvanced.value) ui.tempRevealRoute = route.path
  },
  { immediate: true },
)
watch(() => ui.isExpert, (expert) => {
  if (expert) { moreExpanded.value = true; advancedExpanded.value = true }
})

function active(item: NavItem): boolean {
  if (item.to === '/') return route.path === '/'
  return route.path === item.to || route.path.startsWith(item.to + '/')
}

function isGroupExpanded(group: NavGroup): boolean {
  if (group.advanced) return ui.isExpert || advancedExpanded.value || routeInAdvanced.value
  return !group.collapsible || ui.isExpert || moreExpanded.value || routeInMore.value
}

function groupId(index: number): string {
  return `sidebar-nav-group-${index}`
}

function toggleGroup(group: NavGroup) {
  if (group.advanced) advancedExpanded.value = !advancedExpanded.value
  else moreExpanded.value = !moreExpanded.value
}

function toggleMode(): void {
  setMode(ui.isExpert ? 'simple' : 'expert')
}

const inFlight = computed(() => live.inFlight.size)
const linkTone = computed(() => (eventLink.state === 'open' ? 'green' : eventLink.state === 'retrying' ? 'orange' : 'gray'))
const linkText = computed(
  () =>
    ({ open: '实时已连接', connecting: '正在连接…', retrying: '重新连接中…', unauthorized: '登录已过期', closed: '未连接', idle: '未连接' })[
      eventLink.state
    ],
)

function openLive() {
  goPage('/live')
}

function handleStatusKeydown(event: KeyboardEvent) {
  if (event.key === 'Enter' || event.key === ' ') {
    event.preventDefault()
    openLive()
  }
}

const pulse = computed(() => {
  void qps.version
  const n = qps.ok.length
  const spark: number[] = []
  for (let i = n - 300; i < n; i += 10) {
    let s = 0
    for (let j = i; j < i + 10; j++) s += (qps.ok[j] || 0) + (qps.err[j] || 0)
    spark.push(s)
  }
  const perMinute = Math.round(spark.slice(-6).reduce((a, b) => a + b, 0))
  return { spark, perMinute }
})
</script>

<template>
  <aside class="sidebar glass" :class="{ rail }">
    <div class="brand">
      <BrandMark :size="rail ? 30 : 26" />
      <span v-if="!rail" class="name">Sparrow</span>
    </div>

    <nav class="nav">
      <div v-for="(group, groupIndex) in navGroups" :key="group.label" class="group" :class="{ collapsed: group.collapsible && !isGroupExpanded(group) }">
        <button
          v-if="!rail && group.collapsible"
          class="group-toggle"
          type="button"
          :aria-expanded="isGroupExpanded(group)"
          :aria-controls="groupId(groupIndex)"
          @click="toggleGroup(group)"
        >
          <span class="group-label">{{ group.label }}</span>
          <span class="group-meta">
            <span class="group-count mono">{{ group.items.length }}</span>
            <ChevronDown class="group-chevron" :class="{ rotated: isGroupExpanded(group) }" aria-hidden="true" />
          </span>
        </button>
        <p v-else-if="!rail" class="group-label">{{ group.label }}</p>
        <button
          v-else-if="group.collapsible"
          class="group-toggle-rail"
          type="button"
          :aria-expanded="isGroupExpanded(group)"
          :aria-controls="groupId(groupIndex)"
          :aria-label="`${group.label}，${isGroupExpanded(group) ? '收起' : '展开'}`"
          :title="`${group.label}，${isGroupExpanded(group) ? '收起' : '展开'}`"
          @click="toggleGroup(group)"
        >
          <ChevronDown class="group-chevron" :class="{ rotated: isGroupExpanded(group) }" aria-hidden="true" />
        </button>
        <div v-else class="group-sep" />
        <div v-show="isGroupExpanded(group)" :id="groupId(groupIndex)" class="group-items">
        <RouterLink
          v-for="item in group.items"
          :key="item.key"
          :to="item.to"
          class="item"
          :class="{ on: active(item) }"
          :aria-current="active(item) ? 'page' : undefined"
          :aria-label="rail ? item.label : undefined"
          :title="rail ? item.label : undefined"
        >
          <component :is="item.icon" class="ic" :style="{ color: item.tint }" />
          <span v-if="!rail" class="label">{{ item.label }}</span>
          <template v-if="!rail">
            <span v-if="item.key === 'live' && inFlight" class="count mono">{{ inFlight }}</span>
          </template>
        </RouterLink>
        </div>
      </div>
    </nav>

    <div class="foot">
      <button v-if="!rail" class="mode-toggle" type="button" :aria-pressed="ui.isExpert" @click="toggleMode"><SlidersHorizontal /> <span>{{ ui.isExpert ? '专家模式' : '极简模式' }}</span></button>
      <div v-if="rail" class="rail-dot" role="button" tabindex="0" :aria-label="`${linkText}，打开实时请求`" :title="linkText" @click="openLive" @keydown="handleStatusKeydown">
        <StatusDot :tone="linkTone" :pulse="eventLink.state === 'open'" />
      </div>
      <div
        v-else
        class="status-card"
        role="button"
        tabindex="0"
        aria-label="打开实时请求"
        title="打开实时请求"
        @click="openLive"
        @keydown="handleStatusKeydown"
      >
        <div class="sc-top">
          <StatusDot :tone="linkTone" :pulse="eventLink.state === 'open'" :size="6" />
          <span class="sc-state">{{ linkText }}</span>
          <span class="sc-rate"><b class="num">{{ pulse.perMinute }}</b> 次/分</span>
        </div>
        <Spark class="sc-spark" :values="pulse.spark" :color="linkTone === 'green' ? 'var(--teal)' : 'var(--text-3)'" :height="22" />
        <div class="sc-bottom">
          <button class="sc-ver mono" type="button" title="版本更新" @click.stop="goPage('/updates')" @keydown.stop>
            v{{ system.overview?.version ?? '—' }}
            <i v-if="system.overview?.update?.available" class="sc-new" />
          </button>
          <span class="sc-up">{{ system.overview ? `已运行 ${duration(system.overview.uptimeSeconds)}` : '' }}</span>
        </div>
      </div>
    </div>
  </aside>
</template>

<style scoped>
.sidebar {
  position: relative;
  display: flex;
  flex-direction: column;
  width: var(--sidebar-w);
  flex-shrink: 0;
  height: 100%;
  overflow: hidden;
  background: var(--rome-glass);
  border-right: 1px solid var(--rome-glass-border);
  box-shadow: inset 0 1px 0 var(--rome-glass-highlight), var(--shadow-md);
  backdrop-filter: blur(14px) saturate(1.4);
  -webkit-backdrop-filter: blur(14px) saturate(1.4);
  isolation: isolate;
}
.sidebar::before {
  position: absolute;
  inset: 0 0 auto;
  height: 34%;
  pointer-events: none;
  content: '';
  background: linear-gradient(180deg, var(--rome-glass-highlight), transparent 72%);
  opacity: 0.7;
}
.sidebar > * {
  position: relative;
  z-index: 1;
}
.sidebar.rail {
  width: var(--sidebar-rail-w);
}
.brand {
  position: relative;
  display: flex;
  align-items: center;
  gap: 10px;
  height: var(--topbar-h);
  padding: 0 16px;
  flex-shrink: 0;
  color: var(--text);
  background: linear-gradient(112deg, color-mix(in srgb, var(--rome-glass-highlight) 78%, transparent), transparent 72%);
  border-bottom: 1px solid color-mix(in srgb, var(--rome-glass-border) 72%, transparent);
  transition: background 0.3s ease, border-color 0.3s ease, color 0.3s ease;
}
.brand::after {
  position: absolute;
  inset: auto 16px 0;
  height: 1px;
  pointer-events: none;
  content: '';
  background: linear-gradient(90deg, var(--accent-line), transparent 68%);
  opacity: 0.42;
  transition: opacity 0.3s ease, background 0.3s ease;
}
.brand :deep(.mark) {
  border-color: color-mix(in srgb, var(--accent-line) 48%, var(--rome-glass-border));
  box-shadow:
    inset 0 1px 0 var(--rome-glass-highlight),
    inset 0 -1px 2px color-mix(in srgb, var(--rome-primary-contrast) 20%, transparent),
    0 8px 18px -10px color-mix(in srgb, var(--accent) 48%, transparent),
    0 2px 4px color-mix(in srgb, var(--rome-primary-contrast) 20%, transparent);
  transition: border-color 0.3s ease, background 0.3s ease, box-shadow 0.3s ease, transform 0.35s var(--ease-spring, cubic-bezier(0.34, 1.56, 0.64, 1));
}
.brand:hover :deep(.mark) {
  border-color: var(--accent-line);
  box-shadow:
    inset 0 1px 0 var(--rome-glass-highlight),
    inset 0 -1px 2px color-mix(in srgb, var(--rome-primary-contrast) 20%, transparent),
    0 10px 22px -10px color-mix(in srgb, var(--accent) 58%, transparent),
    0 2px 4px color-mix(in srgb, var(--rome-primary-contrast) 20%, transparent);
}
.rail .brand {
  justify-content: center;
  padding: 0;
}
.rail .brand::after {
  inset-inline: 10px;
}
.name {
  font-family: var(--font-display);
  font-weight: 700;
  font-size: 16px;
  letter-spacing: -0.01em;
}
.nav {
  flex: 1;
  overflow-y: auto;
  padding: 8px 12px 14px;
}
.rail .nav {
  padding: 6px 8px 14px;
}
.group + .group {
  margin-top: 12px;
}
.group-label {
  padding: 0 10px 6px;
  font-size: 11px;
  font-weight: 600;
  letter-spacing: 0.1em;
  line-height: 1.2;
  color: var(--text-3);
  text-transform: uppercase;
}
.group-toggle {
  display: flex;
  align-items: center;
  justify-content: space-between;
  width: 100%;
  margin: 0;
  padding: 0;
  border: 0;
  color: inherit;
  background: transparent;
  text-align: left;
  cursor: pointer;
}
.group-toggle:hover .group-label,
.group-toggle:focus-visible .group-label {
  color: var(--text);
}
.group-toggle:focus-visible {
  outline: 2px solid var(--accent-line);
  outline-offset: 2px;
  border-radius: var(--radius-md, 10px);
}
.group-meta {
  display: inline-flex;
  align-items: center;
  gap: 6px;
  padding: 0 8px 6px 0;
}
.group-count {
  display: inline-grid;
  min-width: 20px;
  height: 17px;
  padding: 0 5px;
  place-items: center;
  border: 1px solid var(--rome-glass-border);
  border-radius: var(--radius-pill, 999px);
  color: var(--text-3);
  background: color-mix(in srgb, var(--rome-glass-highlight) 55%, transparent);
  font-size: 10px;
  line-height: 1;
}
.group-chevron {
  width: 14px;
  height: 14px;
  color: var(--text-3);
  transition: transform 0.22s var(--ease-out, cubic-bezier(0.22, 1, 0.36, 1));
}
.group-chevron.rotated {
  transform: rotate(180deg);
}
.group-sep {
  height: 0.5px;
  margin: 8px 10px;
  background: var(--border);
}
.group-toggle-rail {
  position: relative;
  display: grid;
  width: calc(100% - 20px);
  height: 28px;
  margin: 4px 10px;
  padding: 0;
  place-items: center;
  border: 0;
  color: var(--text-3);
  background: transparent;
  cursor: pointer;
}
.group-toggle-rail::before {
  position: absolute;
  inset: 50% 0 auto;
  height: 0.5px;
  pointer-events: none;
  content: '';
  background: var(--border);
}
.group-toggle-rail:hover,
.group-toggle-rail:focus-visible {
  color: var(--text);
  background: color-mix(in srgb, var(--accent-soft) 64%, transparent);
  border-radius: var(--radius-pill, 999px);
}
.group-toggle-rail:focus-visible {
  outline: 2px solid var(--accent-line);
  outline-offset: 2px;
}
.group:first-child .group-sep {
  display: none;
}
.item {
  position: relative;
  display: flex;
  align-items: center;
  gap: 9px;
  height: 36px;
  margin: 0;
  padding: 0 11px;
  overflow: hidden;
  border: 1px solid transparent;
  border-radius: var(--radius-pill, 999px);
  color: var(--text);
  font-size: 13px;
  transition:
    background 0.24s var(--ease-out, cubic-bezier(0.22, 1, 0.36, 1)),
    border-color 0.24s ease,
    box-shadow 0.24s ease,
    transform 0.3s var(--ease-spring, cubic-bezier(0.34, 1.56, 0.64, 1));
}
.group-items {
  display: flex;
  flex-direction: column;
  gap: 4px;
}
.item > * {
  position: relative;
  z-index: 1;
}
.rail .item {
  justify-content: center;
  height: 38px;
  margin: 3px 0;
  padding: 0;
}
.item:hover {
  background: color-mix(in srgb, var(--accent-soft) 82%, var(--rome-glass));
  border-color: var(--accent-line);
  transform: translateX(2px);
}
.item:focus-visible {
  position: relative;
  z-index: 2;
}
.item.on {
  background: var(--rome-primary-solid);
  border-color: transparent;
  color: var(--rome-primary-contrast);
  font-weight: 650;
  box-shadow: 0 8px 18px -12px var(--accent-glow, color-mix(in srgb, var(--accent) 55%, transparent));
}
.item.on .ic {
  color: var(--rome-primary-contrast) !important;
}
.item.on .count {
  background: var(--rome-primary-contrast);
  color: var(--rome-primary-solid);
}
.item.on::before {
  display: none;
}
.item.on::after {
  position: absolute;
  inset: 2px;
  z-index: 0;
  pointer-events: none;
  content: '';
  border-radius: inherit;
  box-shadow: inset 0 1px 0 color-mix(in srgb, var(--rome-primary-contrast) 42%, transparent);
}

:global(:root[data-theme='light'][data-palette='snow']) .sidebar {
  border-right-color: color-mix(in srgb, var(--border-strong) 88%, var(--accent-line));
  box-shadow: inset -1px 0 0 color-mix(in srgb, var(--border-strong) 36%, transparent), inset 0 1px 0 var(--rome-glass-highlight), var(--shadow-md);
}
:global(:root[data-theme='light'][data-palette='snow']) .brand {
  background: linear-gradient(112deg, color-mix(in srgb, var(--accent-soft) 42%, transparent), transparent 72%);
  border-bottom-color: color-mix(in srgb, var(--border-strong) 72%, transparent);
}
:global(:root[data-theme='light'][data-palette='snow']) .brand::after {
  opacity: 0.62;
}
:global(:root[data-theme='light'][data-palette='snow']) .item:hover {
  background: color-mix(in srgb, var(--accent-soft) 94%, var(--surface-solid));
  border-color: color-mix(in srgb, var(--accent-line) 78%, var(--border-strong));
}
:global(:root[data-theme='light'][data-palette='snow']) .item.on {
  background: color-mix(in srgb, var(--rome-primary-solid) 92%, var(--accent));
  box-shadow: 0 8px 18px -12px color-mix(in srgb, var(--accent) 62%, transparent), inset 0 0 0 1px color-mix(in srgb, var(--rome-primary-contrast) 22%, transparent);
}
.ic {
  width: 16px;
  height: 16px;
  flex-shrink: 0;
}
.rail .ic {
  width: 18px;
  height: 18px;
}
.label {
  flex: 1;
  min-width: 0;
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
}
.count {
  min-width: 20px;
  height: 17px;
  padding: 0 5px;
  border-radius: var(--radius-pill, 999px);
  background: color-mix(in srgb, var(--teal) 18%, transparent);
  color: var(--teal);
  font-size: 10.5px;
  display: grid;
  place-items: center;
}
/* The footer spans the sidebar's full width, separated by a hairline like the collapsed rail. */
.mode-toggle { display:flex; align-items:center; gap:7px; width:100%; min-height:36px; margin-bottom:8px; padding:0 10px; border:1px solid var(--border); border-radius:999px; color:var(--text-2); background:var(--fill-2); font-size:12px; cursor:pointer; }
.mode-toggle:hover { color:var(--text); border-color:var(--accent-line); background:var(--accent-soft); }
.mode-toggle svg { width:14px; height:14px; }
.foot {
  flex-shrink: 0;
  padding: 10px 10px 12px;
  border-top: 1px solid var(--rome-glass-border);
}
.rail .foot {
  padding: 12px 0;
  display: flex;
  justify-content: center;
  border-top: 1px solid var(--rome-glass-border);
}
.rail-dot {
  display: grid;
  place-items: center;
  width: 28px;
  height: 28px;
  border: 1px solid var(--rome-glass-border);
  border-radius: var(--radius-pill, 999px);
  background: var(--rome-glass);
  box-shadow: inset 0 1px 0 var(--rome-glass-highlight), var(--shadow-sm);
  cursor: pointer;
  transition: transform 0.24s var(--ease-spring), border-color 0.2s ease, background 0.2s ease;
}
.rail-dot:hover {
  border-color: color-mix(in srgb, var(--accent-line) 72%, var(--rome-glass-border));
  background: color-mix(in srgb, var(--accent-soft) 64%, var(--rome-glass));
  transform: translateY(-1px);
}
.rail-dot:focus-visible {
  outline: 2px solid var(--accent-line);
  outline-offset: 3px;
}
.status-card {
  position: relative;
  display: flex;
  flex-direction: column;
  gap: 6px;
  padding: 11px 12px 12px;
  cursor: pointer;
  border: 1px solid var(--rome-glass-border);
  border-radius: max(16px, var(--radius-xl, 14px));
  background: var(--rome-glass);
  box-shadow:
    inset 0 1px 0 var(--rome-glass-highlight),
    var(--shadow-md);
  transition:
    background 0.24s ease,
    border-color 0.24s ease,
    box-shadow 0.24s ease,
    transform 0.3s var(--ease-spring, cubic-bezier(0.34, 1.56, 0.64, 1));
}
.status-card:hover {
  background: color-mix(in srgb, var(--accent-soft) 58%, var(--rome-glass));
  border-color: color-mix(in srgb, var(--accent-line) 82%, var(--rome-glass-border));
  box-shadow:
    inset 0 1px 0 var(--rome-glass-highlight),
    var(--shadow-lg);
  transform: translateY(-1px);
}
.status-card:focus-visible {
  outline: 2px solid var(--accent-line);
  outline-offset: 3px;
}
@media (prefers-reduced-motion: reduce) {
  .item,
  .group-chevron,
  .status-card,
  .rail-dot {
    transition: none;
  }
}
@media (prefers-reduced-transparency: reduce) {
  .rail-dot {
    background: var(--surface-solid);
  }
}
.sc-top {
  display: flex;
  align-items: center;
  gap: 7px;
  font-size: 11.5px;
}
.sc-state {
  flex: 1;
  color: var(--text-2);
}
.sc-rate {
  color: var(--text-3);
  font-size: 11px;
}
.sc-rate b {
  font-size: 12.5px;
  font-weight: 650;
  color: var(--text);
}
.sc-spark {
  margin: 0 -2px;
}
.sc-bottom {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 6px;
}
.sc-ver {
  position: relative;
  padding: 1px 6px;
  border-radius: var(--radius-md, 10px);
  font-size: 10.5px;
  color: var(--text-2);
  background: color-mix(in srgb, var(--accent-soft) 52%, var(--rome-glass));
}
.sc-ver:hover {
  color: var(--text-inverse);
  background: var(--accent);
}
.sc-new {
  position: absolute;
  top: -2px;
  right: -2px;
  width: 6px;
  height: 6px;
  border-radius: 50%;
  background: var(--green);
}
.sc-up {
  font-size: 11px;
  color: var(--text-3);
  white-space: nowrap;
}

@media (prefers-reduced-transparency: reduce) {
  .sidebar {
    background: var(--surface-solid);
    backdrop-filter: none;
    -webkit-backdrop-filter: none;
  }

  .sidebar::before {
    display: none;
  }

  .status-card,
  .rail-dot {
    background: var(--surface-solid);
    backdrop-filter: none;
    -webkit-backdrop-filter: none;
  }
}
</style>
