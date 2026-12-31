<script setup lang="ts">
import { computed, nextTick, onBeforeUnmount, onMounted, ref } from 'vue'
import { Check, ChevronDown, ChevronRight } from '@lucide/vue'
import { api } from '@/api/client'
import type { LoadBalancingData } from '@/api/types'
import { goPage } from '@/links'
import { system, modeLabel } from '@/stores/system'
import { toast } from '@/stores/ui'
import { errorDetail, errorTitle } from '@/utils/errors'

defineProps<{ compact?: boolean; align?: 'left' | 'right' | 'center' }>()

const MODES: { value: LoadBalancingData['mode']; label: string; desc: string }[] = [
  { value: 'smart', label: '智能调度', desc: '按近期成功率和速度打分排序，保留 20% 探索' },
  { value: 'order', label: '顺序调度', desc: '按配置的渠道顺序依次尝试' },
  { value: 'priority', label: '优先级调度', desc: '模型专属顺序优先，其次是统一的渠道/账号顺序' },
]

const open = ref(false)
const busy = ref(false)
const root = ref<HTMLElement | null>(null)
const trigger = ref<HTMLButtonElement | null>(null)
const menu = ref<HTMLElement | null>(null)
const activeIndex = ref(0)
const currentIndex = computed(() => Math.max(0, MODES.findIndex((m) => m.value === system.loadBalancing?.mode)))

function onDoc(e: MouseEvent): void {
  if (open.value && root.value && !root.value.contains(e.target as Node)) open.value = false
}
function focusActive(): void {
  nextTick(() => menu.value?.querySelector<HTMLButtonElement>(`[data-mode="${MODES[activeIndex.value].value}"]`)?.focus())
}
function toggleMenu(): void {
  open.value = !open.value
  if (open.value) {
    activeIndex.value = currentIndex.value
    focusActive()
  }
}
function closeMenu(focusTrigger = false): void {
  open.value = false
  if (focusTrigger) nextTick(() => trigger.value?.focus())
}
function onKey(e: KeyboardEvent): void {
  if (!open.value) {
    if (!root.value?.contains(document.activeElement)) return
    if (e.key === 'ArrowDown') {
      e.preventDefault()
      toggleMenu()
    }
    return
  }
  if (e.key === 'Escape') {
    e.preventDefault()
    closeMenu(true)
  } else if (e.key === 'ArrowDown' || e.key === 'ArrowUp') {
    e.preventDefault()
    activeIndex.value = (activeIndex.value + (e.key === 'ArrowDown' ? 1 : MODES.length - 1)) % MODES.length
    focusActive()
  } else if (e.key === 'Home' || e.key === 'End') {
    e.preventDefault()
    activeIndex.value = e.key === 'Home' ? 0 : MODES.length - 1
    focusActive()
  }
}
onMounted(() => document.addEventListener('mousedown', onDoc))
onMounted(() => document.addEventListener('keydown', onKey))
onBeforeUnmount(() => {
  document.removeEventListener('mousedown', onDoc)
  document.removeEventListener('keydown', onKey)
})

async function choose(mode: LoadBalancingData['mode']): Promise<void> {
  const cur = system.loadBalancing
  if (!cur || mode === cur.mode) {
    closeMenu(true)
    return
  }
  busy.value = true
  try {
    const res = await api.patch<LoadBalancingData>('/load-balancing', { mode }, { ifMatch: cur.revision })
    system.loadBalancing = res.data
    toast(`已切换为${modeLabel(mode)}`, 'success')
    closeMenu(true)
  } catch (err) {
    toast(errorTitle(err), 'error', errorDetail(err))
  } finally {
    busy.value = false
  }
}
</script>

<template>
  <span ref="root" class="lbm" :class="[{ compact }, `a-${align || 'left'}`]">
    <button ref="trigger" type="button" class="trigger" :class="{ on: open }" :disabled="!system.loadBalancing" aria-haspopup="listbox" :aria-expanded="open" @click.stop="toggleMenu">
      <span class="tag">{{ modeLabel(system.loadBalancing?.mode) }}</span>
      <ChevronDown class="chev" />
    </button>
    <Transition name="pop">
      <div ref="menu" v-if="open" class="menu glass" role="listbox" aria-label="调度方式" @click.stop>
        <p class="title">调度方式</p>
        <button v-for="m in MODES" :key="m.value" type="button" class="opt" :data-mode="m.value" role="option" :aria-selected="system.loadBalancing?.mode === m.value" :disabled="busy" @click="choose(m.value)">
          <span class="check"><Check v-if="system.loadBalancing?.mode === m.value" /></span>
          <span class="txt">
            <span class="l">{{ m.label }}</span>
            <span class="d">{{ m.desc }}</span>
          </span>
        </button>
        <button type="button" class="more" @click="closeMenu(), goPage('/routing')">渠道顺序与亲和设置 <ChevronRight /></button>
      </div>
    </Transition>
  </span>
</template>

<style scoped>
.lbm {
  position: relative;
  display: inline-flex;
}
.trigger {
  display: inline-flex;
  align-items: center;
  gap: 5px;
  padding: 3px 6px 3px 4px;
  border: 0.5px solid transparent;
  border-radius: 999px;
  background: color-mix(in srgb, var(--glass-bg) 68%, var(--fill-2));
  box-shadow: var(--glass-specular);
  transition: background 0.18s, border-color 0.18s, transform 0.18s var(--ease-out);
}
.trigger:hover .tag,
.trigger.on .tag {
  background: color-mix(in srgb, var(--accent-soft) 24%, transparent);
}
.trigger:hover,
.trigger.on {
  border-color: color-mix(in srgb, var(--accent-line) 48%, var(--glass-border));
}
.trigger:active {
  transform: scale(0.96);
}
.tag {
  padding: 2px 8px;
  border-radius: 999px;
  font-size: 11.5px;
  color: var(--accent);
  background: color-mix(in srgb, var(--accent-soft) 16%, transparent);
  transition: background 0.15s;
}
.chev {
  width: 12px;
  height: 12px;
  color: var(--text-3);
}
.menu {
  position: absolute;
  top: calc(100% + 8px);
  z-index: 60;
  width: 300px;
  padding: 7px;
  border: 0.5px solid var(--glass-border);
  border-radius: 20px;
  background: color-mix(in srgb, var(--glass-bg-strong) 88%, var(--popover));
  box-shadow: var(--shadow-lg), var(--glass-specular);
  backdrop-filter: var(--glass-blur);
  -webkit-backdrop-filter: var(--glass-blur);
  text-align: left;
  white-space: normal;
  color: var(--text);
}
@media (prefers-reduced-transparency: reduce) {
  .menu {
    background: var(--surface-solid);
    backdrop-filter: none;
    -webkit-backdrop-filter: none;
  }
}
.a-left .menu {
  left: 0;
}
.a-right .menu {
  right: 0;
}
.a-center .menu {
  left: 50%;
  transform: translateX(-50%);
}
.title {
  padding: 6px 8px 4px;
  font-size: 11px;
  font-weight: 600;
  color: var(--text-3);
}
.opt {
  display: flex;
  align-items: flex-start;
  gap: 8px;
  width: 100%;
  padding: 8px 9px;
  border-radius: 13px;
  text-align: left;
}
.opt:hover:not(:disabled) {
  background: color-mix(in srgb, var(--accent-soft) 12%, var(--fill-2));
  box-shadow: var(--glass-specular);
}
.opt[aria-selected='true'] {
  background: color-mix(in srgb, var(--accent-soft) 16%, var(--fill-2));
  box-shadow: inset 3px 0 0 var(--accent);
}
.check {
  width: 16px;
  display: grid;
  place-items: center;
  color: var(--accent);
  flex-shrink: 0;
  padding-top: 1px;
}
.check svg {
  width: 14px;
  height: 14px;
}
.txt {
  display: flex;
  flex-direction: column;
  gap: 1px;
}
.l {
  font-size: 13px;
  font-weight: 550;
}
.d {
  font-size: 11.5px;
  color: var(--text-3);
  line-height: 1.45;
}
.more {
  display: flex;
  align-items: center;
  justify-content: space-between;
  width: 100%;
  margin-top: 4px;
  padding: 10px 8px 8px;
  border-top: 0.5px solid var(--hairline);
  font-size: 12px;
  color: var(--accent);
}
.more svg {
  width: 13px;
  height: 13px;
}
@media (prefers-reduced-transparency: reduce) {
  .trigger,
  .opt[aria-selected='true'] {
    background: var(--surface-solid);
  }
}
.pop-enter-active,
.pop-leave-active {
  transition: opacity 0.16s, transform 0.2s var(--ease-out);
}
.pop-enter-from,
.pop-leave-to {
  opacity: 0;
  transform: translateY(-4px);
}
.a-center .pop-enter-from,
.a-center .pop-leave-to {
  transform: translateX(-50%) translateY(-4px);
}
</style>
