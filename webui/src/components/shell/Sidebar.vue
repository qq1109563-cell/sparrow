<script setup lang="ts">
import { computed, ref, watch } from 'vue'
import { useRoute } from 'vue-router'
import { ChevronDown } from '@lucide/vue'
import { visibleNavGroups as sourceNavGroups, type NavGroup, type NavItem } from '@/nav'
import { eventLink } from '@/api/events'
import { live, qps } from '@/stores/live'
import { goPage } from '@/links'
import { system } from '@/stores/system'
import { duration } from '@/utils/format'
import { ui } from '@/stores/ui'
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
  let perMinute = 0
  for (let i = Math.max(0, n - 60); i < n; i++) {
    perMinute += (qps.ok[i] || 0) + (qps.err[i] || 0)
  }
  return { perMinute: Math.round(perMinute) }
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
      <div
        v-if="rail"
        class="rail-dot"
        role="button"
        tabindex="0"
        :aria-label="`${linkText}，打开实时请求`"
        :title="linkText"
        @click="openLive"
        @keydown="handleStatusKeydown"
      >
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
  background: var(--sidebar);
  border-right: 1px solid var(--hairline);
  box-shadow: none;
  backdrop-filter: blur(16px) saturate(1.4);
  -webkit-backdrop-filter: blur(16px) saturate(1.4);
  isolation: isolate;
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
  border-bottom: 1px solid var(--hairline);
}
.brand :deep(.mark) {
  border-color: var(--hairline);
  box-shadow: none;
  transition: transform 0.22s var(--ease-out);
}
.brand:hover :deep(.mark) {
  transform: scale(1.03);
}
.rail .brand {
  justify-content: center;
  padding: 0;
}
.name {
  font-family: var(--font-display);
  font-weight: 700;
  font-size: 15.5px;
  letter-spacing: -0.015em;
}
.nav {
  flex: 1;
  overflow-y: auto;
  padding: 10px 10px 14px;
}
.rail .nav {
  padding: 8px 8px 14px;
}
.group + .group {
  margin-top: 14px;
}
.group-label {
  padding: 0 10px 5px;
  font-size: 11px;
  font-weight: 600;
  letter-spacing: 0.08em;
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
  border-radius: 8px;
}
.group-meta {
  display: inline-flex;
  align-items: center;
  gap: 5px;
  padding: 0 8px 5px 0;
}
.group-count {
  display: inline-grid;
  min-width: 18px;
  height: 16px;
  padding: 0 5px;
  place-items: center;
  border-radius: 999px;
  color: var(--text-3);
  background: color-mix(in srgb, var(--fill-2) 85%, transparent);
  font-size: 10px;
  line-height: 1;
}
.group-chevron {
  width: 13px;
  height: 13px;
  color: var(--text-3);
  transition: transform 0.2s var(--ease-out, cubic-bezier(0.22, 1, 0.36, 1));
}
.group-chevron.rotated {
  transform: rotate(180deg);
}
.group-sep {
  height: 1px;
  margin: 8px 10px;
  background: var(--hairline);
}
.group-toggle-rail {
  position: relative;
  display: grid;
  width: calc(100% - 16px);
  height: 26px;
  margin: 4px 8px;
  padding: 0;
  place-items: center;
  border: 0;
  border-radius: 8px;
  color: var(--text-3);
  background: transparent;
  cursor: pointer;
}
.group-toggle-rail::before {
  position: absolute;
  inset: 50% 0 auto;
  height: 1px;
  pointer-events: none;
  content: '';
  background: var(--hairline);
}
.group-toggle-rail:hover,
.group-toggle-rail:focus-visible {
  color: var(--text);
  background: color-mix(in srgb, var(--fill-2) 85%, transparent);
}
.group-toggle-rail:focus-visible {
  outline: 2px solid var(--accent-line);
  outline-offset: 2px;
}
.group:first-child .group-sep {
  display: none;
}
.group-items {
  display: flex;
  flex-direction: column;
  gap: 2px;
}
.item {
  position: relative;
  display: flex;
  align-items: center;
  gap: 9px;
  height: 34px;
  margin: 0;
  padding: 0 11px;
  overflow: hidden;
  border: 0;
  border-radius: 9px;
  color: var(--text-2);
  font-size: 13px;
  font-weight: 500;
  transition:
    background 0.16s var(--ease-out, cubic-bezier(0.22, 1, 0.36, 1)),
    color 0.16s ease;
}
.item > * {
  position: relative;
  z-index: 1;
}
.rail .item {
  justify-content: center;
  height: 34px;
  margin: 1px 0;
  padding: 0;
}
.item:hover {
  background: color-mix(in srgb, var(--fill-2) 82%, transparent);
  color: var(--text);
}
.item:focus-visible {
  position: relative;
  z-index: 2;
}
.item.on {
  background: var(--accent-soft);
  color: var(--accent);
  font-weight: 600;
  box-shadow: none;
}
.item.on::before {
  content: '';
  position: absolute;
  left: 2px;
  top: 50%;
  width: 2.5px;
  height: 14px;
  border-radius: 999px;
  background: var(--accent);
  transform: translateY(-50%);
}
.item.on .ic {
  color: var(--accent) !important;
}
.item.on .count {
  background: color-mix(in srgb, var(--accent) 16%, transparent);
  color: var(--accent);
}
.ic {
  width: 16px;
  height: 16px;
  flex-shrink: 0;
}
.rail .ic {
  width: 17px;
  height: 17px;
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
  border-radius: 999px;
  background: color-mix(in srgb, var(--teal) 16%, transparent);
  color: var(--teal);
  font-size: 10.5px;
  display: grid;
  place-items: center;
}
.foot {
  flex-shrink: 0;
  padding: 8px 10px 10px;
  border-top: 1px solid var(--hairline);
}
.rail .foot {
  padding: 10px 0;
  display: flex;
  justify-content: center;
  border-top: 1px solid var(--hairline);
}
.rail-dot {
  display: grid;
  place-items: center;
  width: 30px;
  height: 30px;
  border-radius: 9px;
  background: transparent;
  cursor: pointer;
  transition: background 0.16s ease;
}
.rail-dot:hover {
  background: color-mix(in srgb, var(--fill-2) 85%, transparent);
}
.rail-dot:focus-visible {
  outline: 2px solid var(--accent-line);
  outline-offset: 2px;
}
.status-card {
  position: relative;
  display: flex;
  flex-direction: column;
  gap: 5px;
  padding: 6px 8px;
  cursor: pointer;
  border: 0;
  border-radius: 9px;
  background: transparent;
  box-shadow: none;
  transition: background 0.16s ease;
}
.status-card:hover {
  background: color-mix(in srgb, var(--fill-2) 76%, transparent);
}
.status-card:focus-visible {
  outline: 2px solid var(--accent-line);
  outline-offset: 2px;
}
.sc-top {
  display: flex;
  align-items: center;
  gap: 7px;
  font-size: 11.5px;
}
.sc-state {
  flex: 1;
  min-width: 0;
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
  color: var(--text-2);
}
.sc-rate {
  color: var(--text-3);
  font-size: 11px;
  white-space: nowrap;
}
.sc-rate b {
  font-size: 12px;
  font-weight: 600;
  color: var(--text);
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
  border-radius: 6px;
  font-size: 10.5px;
  color: var(--text-3);
  background: color-mix(in srgb, var(--fill-2) 80%, transparent);
  transition: background 0.15s ease, color 0.15s ease;
}
.sc-ver:hover {
  color: var(--accent);
  background: var(--accent-soft);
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
@media (prefers-reduced-motion: reduce) {
  .brand :deep(.mark),
  .item,
  .group-chevron,
  .status-card,
  .rail-dot,
  .sc-ver {
    transition: none;
  }
}
@media (prefers-reduced-transparency: reduce) {
  .sidebar {
    background: var(--surface-solid);
    backdrop-filter: none;
    -webkit-backdrop-filter: none;
  }
}
</style>
