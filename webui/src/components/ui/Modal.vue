<script lang="ts">
// Escape closes only the most recently opened dialog.
const openStack: symbol[] = []
const handlers = new Map<symbol, () => void>()
let listening = false

function onKey(e: KeyboardEvent): void {
  if (e.key !== 'Escape' || e.isComposing || e.keyCode === 229 || !openStack.length || e.defaultPrevented) return
  if (document.querySelector('[data-select-open]')) return
  const active = document.activeElement
  if (active instanceof HTMLInputElement && active.matches('[data-search-field]') && active.value) return
  e.stopImmediatePropagation()
  e.preventDefault()
  handlers.get(openStack[openStack.length - 1])?.()
}

function pushDialog(id: symbol, onEscape: () => void): void {
  handlers.set(id, onEscape)
  openStack.push(id)
  if (!listening) {
    window.addEventListener('keydown', onKey)
    listening = true
  }
}

function popDialog(id: symbol): void {
  handlers.delete(id)
  const i = openStack.indexOf(id)
  if (i >= 0) openStack.splice(i, 1)
  if (!openStack.length && listening) {
    window.removeEventListener('keydown', onKey)
    listening = false
  }
}
</script>

<script setup lang="ts">
import { nextTick, onBeforeUnmount, ref, watch } from 'vue'
import { X } from '@lucide/vue'
import { acquireScrollLock } from '@/utils/scrollLock'

const props = withDefaults(
  defineProps<{ open: boolean; title?: string; subtitle?: string; width?: 'sm' | 'md' | 'lg' | 'xl'; dismissible?: boolean; layer?: number }>(),
  { width: 'md', dismissible: true, layer: 85 },
)
const emit = defineEmits<{ close: [] }>()

const dialogId = Symbol('modal')
const dialogEl = ref<HTMLElement | null>(null)
const previousFocus = ref<HTMLElement | null>(null)
let releaseScrollLock: (() => void) | null = null
const titleId = `modal-title-${Math.random().toString(36).slice(2)}`

function focusableElements(): HTMLElement[] {
  const root = dialogEl.value
  if (!root) return []
  return Array.from(
    root.querySelectorAll<HTMLElement>(
      'a[href], button:not([disabled]), input:not([disabled]), select:not([disabled]), textarea:not([disabled]), [tabindex]:not([tabindex="-1"])',
    ),
  ).filter((element) => !element.hasAttribute('inert') && element.getClientRects().length > 0)
}

function restoreFocus(): void {
  const target = previousFocus.value
  previousFocus.value = null
  if (!target?.isConnected) return
  try {
    target.focus({ preventScroll: true })
  } catch {
    target.focus()
  }
}

function focusInitialElement(): void {
  const target = focusableElements()[0] || dialogEl.value
  if (!target) return
  try {
    target.focus({ preventScroll: true })
  } catch {
    target.focus()
  }
}

function onDialogKeydown(event: KeyboardEvent): void {
  if (event.key !== 'Tab' || openStack[openStack.length - 1] !== dialogId) return
  const focusables = focusableElements()
  if (!focusables.length) {
    event.preventDefault()
    dialogEl.value?.focus()
    return
  }
  const first = focusables[0]
  const last = focusables[focusables.length - 1]
  const active = document.activeElement
  if (event.shiftKey && (active === first || !dialogEl.value?.contains(active))) {
    event.preventDefault()
    last.focus()
  } else if (!event.shiftKey && (active === last || !dialogEl.value?.contains(active))) {
    event.preventDefault()
    first.focus()
  }
}

watch(
  () => props.open,
  (open) => {
    if (open) {
      previousFocus.value = document.activeElement instanceof HTMLElement ? document.activeElement : null
      pushDialog(dialogId, () => props.dismissible && emit('close'))
      releaseScrollLock = acquireScrollLock()
      void nextTick(() => focusInitialElement())
    } else {
      popDialog(dialogId)
      releaseScrollLock?.()
      releaseScrollLock = null
      restoreFocus()
    }
  },
  { immediate: true },
)
onBeforeUnmount(() => {
  popDialog(dialogId)
  releaseScrollLock?.()
  releaseScrollLock = null
  if (props.open) restoreFocus()
})
</script>

<template>
  <Teleport to="body">
    <Transition name="modal">
      <div v-if="open" class="wrap" :style="{ zIndex: layer }" @mousedown.self="dismissible && emit('close')">
        <div
          ref="dialogEl"
          class="modal"
          :class="`w-${width}`"
          role="dialog"
          aria-modal="true"
          tabindex="-1"
          :aria-labelledby="title ? titleId : undefined"
          @keydown="onDialogKeydown"
        >
          <div class="sheet-grabber" aria-hidden="true" />
          <header v-if="title || $slots.header" :id="title ? titleId : undefined" class="head">
            <slot name="header">
              <div class="titles">
                <p class="title">{{ title }}</p>
                <p v-if="subtitle" class="sub">{{ subtitle }}</p>
              </div>
            </slot>
            <button v-if="dismissible" type="button" class="close" aria-label="关闭" @click="emit('close')"><X /></button>
          </header>
          <div class="body"><slot /></div>
          <footer v-if="$slots.footer" class="foot"><slot name="footer" /></footer>
        </div>
      </div>
    </Transition>
  </Teleport>
</template>

<style scoped>
.wrap {
  position: fixed;
  inset: 0;
  z-index: 85;
  isolation: isolate;
  display: flex;
  align-items: center;
  justify-content: center;
  padding: 18px;
  background: color-mix(in srgb, var(--overlay) 72%, var(--bg));
  -webkit-backdrop-filter: blur(18px) saturate(120%);
  backdrop-filter: blur(18px) saturate(120%);
}
.modal {
  position: relative;
  display: flex;
  flex-direction: column;
  width: 100%;
  max-height: min(88dvh, 860px);
  border: 1px solid var(--border-strong);
  border-radius: 18px;
  background: color-mix(in srgb, var(--popover) 98%, var(--bg));
  box-shadow: var(--shadow-lg), inset 0 1px 0 var(--rome-glass-highlight);
  overflow: hidden;
}
:root[data-theme='dark'] .modal {
  border-color: var(--border-strong);
  box-shadow: var(--shadow-lg), inset 0 1px 0 var(--rome-glass-highlight);
}
:root[data-theme='light'][data-palette='snow'] .modal {
  border: 1px solid var(--border-strong);
  background: var(--surface-solid);
  box-shadow: var(--shadow-lg);
}
.sheet-grabber {
  display: none;
  width: 36px;
  height: 4px;
  margin: 9px auto 0;
  border-radius: 999px;
  background: color-mix(in srgb, var(--text-1) 25%, transparent);
}
.w-sm { max-width: 400px; }
.w-md { max-width: 520px; }
.w-lg { max-width: 720px; }
.w-xl { max-width: 960px; }
.head {
  display: flex;
  align-items: flex-start;
  gap: 10px;
  padding: 18px 20px 14px;
  border-bottom: 1px solid var(--hairline);
  flex-shrink: 0;
}
.titles {
  flex: 1;
  min-width: 0;
}
.title {
  font-size: 15px;
  font-weight: 600;
  letter-spacing: -0.01em;
}
.sub {
  margin-top: 3px;
  font-size: 12.5px;
  color: var(--text-2);
}
.close {
  position: relative;
  width: 44px;
  height: 44px;
  margin: -8px -8px 0 0;
  padding: 8px;
  border-radius: 8px;
  display: grid;
  place-items: center;
  flex-shrink: 0;
  color: var(--text-2);
  background: transparent;
  transition: color 0.16s var(--ease-out);
}
.close::before {
  position: absolute;
  inset: 8px;
  z-index: 0;
  border-radius: 8px;
  background: transparent;
  border: 1px solid transparent;
  content: '';
  transition: background 0.16s var(--ease-out), border-color 0.16s var(--ease-out);
}
.close:hover {
  color: var(--text);
}
.close:hover::before {
  background: var(--fill-2);
  border-color: var(--border);
}
.close svg {
  position: relative;
  z-index: 1;
  width: 15px;
  height: 15px;
}
.close:focus-visible {
  outline: none;
}
.close:focus-visible::before {
  outline: 2px solid var(--accent);
  outline-offset: 2px;
}
.body {
  flex: 1;
  min-height: 0;
  overflow-y: auto;
  padding: 20px;
  overscroll-behavior: contain;
}
.foot {
  display: flex;
  justify-content: flex-end;
  flex-wrap: wrap;
  gap: 8px;
  padding: 12px 20px 18px;
  border-top: 1px solid var(--hairline);
  flex-shrink: 0;
}
.modal-enter-active,
.modal-leave-active {
  transition: opacity 0.24s var(--ease-out);
}
.modal-enter-active .modal,
.modal-leave-active .modal {
  transition: transform 0.42s cubic-bezier(0.22, 1.25, 0.36, 1), opacity 0.24s var(--ease-out);
}
.modal-enter-from,
.modal-leave-to {
  opacity: 0;
}
.modal-enter-from .modal,
.modal-leave-to .modal {
  transform: scale(0.92) translateY(14px);
  opacity: 0;
}
@media (max-width: 767px) {
  .wrap {
    align-items: flex-end;
    padding: 0;
  }
  .modal {
    max-width: none;
    max-height: 90dvh;
    border-radius: 22px 22px 0 0;
    padding-bottom: env(safe-area-inset-bottom);
    background: var(--surface-solid);
    -webkit-backdrop-filter: none;
    backdrop-filter: none;
  }
  .sheet-grabber {
    display: block;
  }
  .head {
    padding: 10px 16px;
  }
  .body {
    padding: 14px 16px;
  }
  .foot {
    padding: 10px 16px 14px;
  }
  .modal-enter-from .modal,
  .modal-leave-to .modal {
    transform: translateY(100%);
  }
}
@media (prefers-reduced-transparency: reduce) {
  .wrap {
    background: color-mix(in srgb, var(--text-1) 28%, var(--surface-solid));
    -webkit-backdrop-filter: none;
    backdrop-filter: none;
  }
  .modal {
    background: var(--popover);
    -webkit-backdrop-filter: none;
    backdrop-filter: none;
  }
}
@media (prefers-reduced-motion: reduce) {
  .modal-enter-active,
  .modal-leave-active,
  .modal-enter-active .modal,
  .modal-leave-active .modal,
  .close {
    transition-duration: 0.01ms;
  }
  .modal-enter-from .modal,
  .modal-leave-to .modal {
    transform: none;
  }
}
</style>
