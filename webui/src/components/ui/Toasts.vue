<script setup lang="ts">
import { CircleCheck, CircleX, Info, TriangleAlert, X } from '@lucide/vue'
import { dismissToast, inspector, toasts, ui } from '@/stores/ui'

const icons = { info: Info, success: CircleCheck, warning: TriangleAlert, error: CircleX }
</script>

<template>
  <Teleport to="body">
    <div class="toasts" :class="{ shifted: inspector.open && ui.width >= 1280 }" aria-live="polite">
      <TransitionGroup name="toast">
        <div v-for="t in toasts" :key="t.id" class="toast glass" :class="`t-${t.tone}`">
          <component :is="icons[t.tone]" class="ic" />
          <div class="body">
            <p class="title">{{ t.title }}</p>
            <p v-if="t.detail" class="detail">{{ t.detail }}</p>
          </div>
          <button class="close" aria-label="关闭" @click="dismissToast(t.id)"><X /></button>
        </div>
      </TransitionGroup>
    </div>
  </Teleport>
</template>

<style scoped>
.toasts {
  position: fixed;
  top: calc(var(--topbar-h) + 10px);
  right: 14px;
  z-index: 4000;
  display: flex;
  flex-direction: column;
  gap: 10px;
  width: min(360px, calc(100vw - 28px));
  pointer-events: none;
}
.toasts.shifted {
  right: calc(var(--inspector-w) + 14px);
}
.toast {
  pointer-events: auto;
  display: flex;
  align-items: flex-start;
  gap: 10px;
  padding: 12px 13px;
  border: 0.5px solid color-mix(in srgb, var(--text-1) 11%, transparent);
  border-radius: 999px;
  background: color-mix(in srgb, var(--rome-glass) 88%, transparent);
  -webkit-backdrop-filter: blur(24px) saturate(150%);
  backdrop-filter: blur(24px) saturate(150%);
  box-shadow: 0 14px 34px color-mix(in srgb, #4b2d52 18%, transparent), 0 3px 10px color-mix(in srgb, #4b2d52 9%, transparent), inset 0 1px 0 var(--rome-glass-highlight);
  transform-origin: top right;
}
.ic {
  width: 17px;
  height: 17px;
  flex-shrink: 0;
  margin-top: 1px;
}
.t-info .ic { color: var(--purple); }
.t-success .ic { color: var(--green); }
.t-warning .ic { color: var(--orange); }
.t-error .ic { color: var(--red); }
.body {
  flex: 1;
  min-width: 0;
}
.title {
  font-weight: 600;
  font-size: 12.5px;
}
.detail {
  margin-top: 2px;
  font-size: 12px;
  color: var(--text-2);
  word-break: break-word;
}
.close {
  width: 24px;
  height: 24px;
  align-items: center;
  justify-content: center;
  border-radius: 50%;
  color: var(--text-3);
  display: flex;
  transition: background 0.2s ease, color 0.2s ease;
}
.close:hover {
  color: var(--text-1);
  background: var(--fill-2);
}
.close svg {
  width: 14px;
  height: 14px;
}
.toast-enter-active,
.toast-leave-active {
  transition: all 0.42s cubic-bezier(0.22, 1.25, 0.36, 1);
}
.toast-enter-from {
  opacity: 0;
  transform: translateX(28px) scale(0.82);
}
.toast-leave-to {
  opacity: 0;
  transform: translateX(18px) scale(0.86);
}
@media (max-width: 767px) {
  .toasts {
    top: auto;
    bottom: calc(var(--tabbar-h) + env(safe-area-inset-bottom) + 10px);
    right: 14px;
    left: 14px;
    width: auto;
    align-items: center;
  }
  .toast {
    width: min(100%, 420px);
    border-radius: 22px;
    transform-origin: bottom center;
  }
}
</style>
