<script setup lang="ts">
import { computed, nextTick, onBeforeUnmount, onMounted, ref, watch } from 'vue'
import { ChevronLeft, X } from '@lucide/vue'
import { backInspector, closeInspector, inspector, inspectorHistory, markInspectorInteraction, ui } from '@/stores/ui'
import { trapFocusTab } from '@/utils/focusTrap'

// Details float over the page (like a drawer) so opening one never reflows the list underneath.
const mode = computed(() => (ui.width >= 768 ? 'overlay' : 'sheet'))
const panel = ref<HTMLElement | null>(null)
const closeButton = ref<HTMLButtonElement | null>(null)
const grabber = ref<HTMLButtonElement | null>(null)
let previousFocus: HTMLElement | null = null
let lockedBodyStyles: { overflow: string; overscrollBehavior: string } | null = null
let dragStartY: number | null = null
let dragOffset = 0

function restoreFocus(): void {
  const target = previousFocus
  previousFocus = null
  if (target?.isConnected) target.focus()
}

function lockBody(): void {
  if (lockedBodyStyles) return
  lockedBodyStyles = { overflow: document.body.style.overflow, overscrollBehavior: document.body.style.overscrollBehavior }
  document.body.style.overflow = 'hidden'
  document.body.style.overscrollBehavior = 'none'
}

function unlockBody(): void {
  if (!lockedBodyStyles) return
  document.body.style.overflow = lockedBodyStyles.overflow
  document.body.style.overscrollBehavior = lockedBodyStyles.overscrollBehavior
  lockedBodyStyles = null
}

function onGrabberPointerDown(e: PointerEvent): void {
  if (mode.value !== 'sheet') return
  dragStartY = e.clientY
  dragOffset = 0
  grabber.value?.setPointerCapture(e.pointerId)
}

function onGrabberPointerMove(e: PointerEvent): void {
  if (dragStartY === null || !panel.value) return
  dragOffset = Math.max(0, e.clientY - dragStartY)
  panel.value.style.setProperty('--sheet-drag-offset', dragOffset + 'px')
}

function onGrabberPointerUp(): void {
  if (dragStartY === null) return
  const shouldClose = dragOffset > 72
  dragStartY = null
  dragOffset = 0
  panel.value?.style.removeProperty('--sheet-drag-offset')
  if (shouldClose) closeInspector()
}

watch(() => inspector.open, async (open) => {
  if (open) {
    previousFocus = document.activeElement instanceof HTMLElement ? document.activeElement : null
    if (mode.value === 'sheet') lockBody()
    await nextTick()
    ;(closeButton.value ?? panel.value)?.focus()
  } else {
    unlockBody()
    await nextTick()
    restoreFocus()
  }
})
watch(mode, (nextMode) => {
  if (inspector.open && nextMode === 'sheet') lockBody()
  else if (nextMode === 'overlay') unlockBody()
})

function onPanelKeydown(e: KeyboardEvent): void {
  if (e.key === 'Tab' && inspector.open && !ui.paletteOpen) {
    trapFocusTab(e, panel.value)
  }
}

function hasOpenModal(): boolean {
  return Boolean(document.querySelector('[role="dialog"].modal, .modal-wrap'))
}

function onKey(e: KeyboardEvent): void {
  if (e.key === 'Escape' && !e.isComposing && e.keyCode !== 229 && !e.defaultPrevented && inspector.open && !ui.paletteOpen && !hasOpenModal()) {
    e.preventDefault()
    e.stopImmediatePropagation()
    closeInspector()
  }
}
onMounted(() => window.addEventListener('keydown', onKey))
onBeforeUnmount(() => {
  window.removeEventListener('keydown', onKey)
  unlockBody()
})
</script>

<template>
  <Transition name="backdrop">
    <div v-if="inspector.open" class="backdrop" @click="closeInspector" />
  </Transition>
  <aside ref="panel" class="inspector" :class="[mode, { open: inspector.open }]" :role="inspector.open ? 'dialog' : undefined" :aria-modal="inspector.open ? 'true' : undefined" :aria-hidden="!inspector.open" :inert="!inspector.open || undefined" tabindex="-1" aria-label="详情" @pointerdown.capture="markInspectorInteraction" @keydown="onPanelKeydown">
    <div class="inner">
      <header class="head">
        <button v-if="inspectorHistory.length" type="button" class="back" :title="`返回 ${inspectorHistory[inspectorHistory.length - 1].title}`" @click="backInspector">
          <ChevronLeft />
        </button>
        <div class="titles">
          <p class="title">{{ inspector.title }}</p>
          <p v-if="inspector.subtitle" class="sub mono" :data-private="inspector.key.startsWith('account:') ? '' : undefined">{{ inspector.subtitle }}</p>
        </div>
        <button ref="closeButton" type="button" class="close" aria-label="关闭" @click="closeInspector"><X /></button>
      </header>
      <button v-if="mode === 'sheet'" ref="grabber" class="grabber" type="button" aria-label="关闭详情面板" @pointerdown="onGrabberPointerDown" @pointermove="onGrabberPointerMove" @pointerup="onGrabberPointerUp" @pointercancel="onGrabberPointerUp" @click="onGrabberPointerUp" />
      <div class="body">
        <component :is="inspector.component" v-if="inspector.component && inspector.open" :key="inspector.key" v-bind="inspector.props" />
      </div>
    </div>
  </aside>
</template>

<style scoped>
.inspector {
  position: relative;
  display: flex;
  flex-direction: column;
  background: color-mix(in srgb, var(--popover) 82%, transparent);
  z-index: 50;
  backdrop-filter: saturate(180%) blur(24px);
  -webkit-backdrop-filter: saturate(180%) blur(24px);
  overflow: hidden;
}
.inspector::before {
  content: '';
  position: absolute;
  z-index: 2;
  top: 18px;
  left: 0;
  bottom: 18px;
  width: 1px;
  pointer-events: none;
  background: linear-gradient(180deg, transparent, color-mix(in srgb, var(--accent) 32%, var(--surface-solid)) 18%, color-mix(in srgb, var(--accent-soft) 64%, transparent) 78%, transparent);
  opacity: 0.9;
}
.inner {
  display: flex;
  flex-direction: column;
  height: 100%;
  min-width: 0;
}
.inspector.overlay {
  position: fixed;
  top: 14px;
  right: 14px;
  bottom: 14px;
  width: min(var(--inspector-w), 92vw);
  border: 1px solid color-mix(in srgb, var(--glass-border) 88%, transparent);
  border-radius: 24px;
  box-shadow: var(--shadow-lg), var(--glass-specular);
  transform: translateX(calc(100% + 28px));
  transition: transform 0.34s var(--ease-out);
}
.inspector.overlay.open {
  transform: none;
}
.inspector.sheet {
  position: fixed;
  left: 0;
  right: 0;
  bottom: 0;
  top: max(env(safe-area-inset-top), 7dvh);
  border-radius: 24px 24px 0 0;
  border: 1px solid color-mix(in srgb, var(--glass-border) 88%, transparent);
  border-bottom: 0;
  box-shadow: var(--shadow-lg), var(--glass-specular);
  transform: translateY(calc(102% + var(--sheet-drag-offset, 0px)));
  transition: transform 0.36s var(--ease-out);
  padding-bottom: env(safe-area-inset-bottom);
}
.inspector.sheet::after {
  content: none;
  position: absolute;
  top: 8px;
  left: 50%;
  width: 38px;
  height: 5px;
  border-radius: 999px;
  background: color-mix(in srgb, var(--accent) 62%, var(--text-3));
  transform: translateX(-50%);
  pointer-events: none;
}
.grabber {
  position: absolute;
  z-index: 3;
  top: 5px;
  left: 50%;
  width: 54px;
  height: 22px;
  padding: 0;
  border: 0;
  border-radius: 999px;
  background: linear-gradient(var(--accent), var(--accent)) center / 38px 5px no-repeat;
  transform: translateX(-50%);
  touch-action: none;
  cursor: grab;
}
.grabber:active { cursor: grabbing; }
.inspector.sheet.open {
  transform: translateY(var(--sheet-drag-offset, 0px));
}
.head {
  position: sticky;
  top: 0;
  z-index: 1;
  display: flex;
  align-items: center;
  gap: 10px;
  height: calc(var(--topbar-h) + 4px);
  padding: 0 14px 0 20px;
  flex-shrink: 0;
  border-bottom: 0.5px solid color-mix(in srgb, var(--border) 74%, transparent);
  background: color-mix(in srgb, var(--popover) 72%, transparent);
  backdrop-filter: saturate(180%) blur(20px);
  -webkit-backdrop-filter: saturate(180%) blur(20px);
}
.titles {
  flex: 1;
  min-width: 0;
}
.title {
  font-weight: 650;
  font-size: 13.5px;
  white-space: nowrap;
  overflow: hidden;
  text-overflow: ellipsis;
}
.sub {
  font-size: 11px;
  color: var(--text-3);
  white-space: nowrap;
  overflow: hidden;
  text-overflow: ellipsis;
}
.back {
  width: 28px;
  height: 28px;
  margin-left: -6px;
  border-radius: 50%;
  display: grid;
  place-items: center;
  flex-shrink: 0;
  color: var(--text-inverse);
}
.back:hover {
  background: color-mix(in srgb, var(--accent-soft) 72%, var(--fill-2));
}
.back svg {
  width: 18px;
  height: 18px;
}
.close {
  width: 30px;
  height: 30px;
  border-radius: 50%;
  display: grid;
  place-items: center;
  color: var(--text-2);
  background: color-mix(in srgb, var(--accent-soft) 58%, var(--fill-2));
  box-shadow: var(--glass-specular), var(--shadow-md);
}
.close:hover {
  background: var(--fill);
}
.close svg {
  width: 15px;
  height: 15px;
}
.body {
  flex: 1;
  overflow-y: auto;
  overscroll-behavior: contain;
  scroll-behavior: smooth;
  -webkit-overflow-scrolling: touch;
}
.backdrop {
  position: fixed;
  inset: 0;
  z-index: 45;
  background: color-mix(in srgb, var(--overlay) 82%, transparent);
  backdrop-filter: blur(10px) saturate(115%);
  -webkit-backdrop-filter: blur(10px) saturate(115%);
}
.backdrop-enter-active,
.backdrop-leave-active {
  transition: opacity 0.25s;
}
.backdrop-enter-from,
.backdrop-leave-to {
  opacity: 0;
}
@media (max-width: 767px) {
  .inspector::before {
    top: 18px;
    bottom: auto;
    width: 42px;
    height: 1px;
    left: 50%;
    background: linear-gradient(90deg, transparent, color-mix(in srgb, var(--accent) 32%, var(--surface-solid)), transparent);
    transform: translateX(-50%);
  }
  .head {
    height: calc(var(--topbar-h) + 8px);
    padding-top: 6px;
  }
}
@media (prefers-reduced-motion: reduce) {
  .inspector.overlay,
  .inspector.sheet,
  .backdrop-enter-active,
  .backdrop-leave-active {
    transition: none;
  }
  .body { scroll-behavior: auto; }
}
@media (prefers-reduced-transparency: reduce) {
  .inspector,
  .head {
    background: var(--surface-solid);
    backdrop-filter: none;
    -webkit-backdrop-filter: none;
  }
  .backdrop {
    background: var(--overlay);
    backdrop-filter: none;
    -webkit-backdrop-filter: none;
  }
}
</style>
