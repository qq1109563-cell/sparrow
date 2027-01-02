<script setup lang="ts">
import { computed, onBeforeUnmount, onMounted } from 'vue'
import { ui } from '@/stores/ui'
import { refreshSystem } from '@/stores/system'
import { refreshCatalog } from '@/stores/catalog'
import Sidebar from './Sidebar.vue'
import Topbar from './Topbar.vue'
import TabBar from './TabBar.vue'
import Inspector from './Inspector.vue'
import CommandPalette from './CommandPalette.vue'
import Toasts from '@/components/ui/Toasts.vue'
import DialogHost from '@/components/ui/DialogHost.vue'

const mobile = computed(() => ui.width < 768)
const rail = computed(() => ui.width < 1280)

let timer: number | undefined
onMounted(() => {
  refreshSystem()
  refreshCatalog(true)
  timer = window.setInterval(() => {
    if (document.visibilityState !== 'visible') return
    refreshSystem()
    refreshCatalog()
  }, 30_000)
})
onBeforeUnmount(() => window.clearInterval(timer))
</script>

<template>
  <div class="shell" :class="{ mobile }">
    <div class="atmosphere" aria-hidden="true" />
    <a class="skip-link" href="#main-content">跳到主要内容</a>
    <Sidebar v-if="!mobile" :rail="rail" />
    <div class="main">
      <Topbar />
      <main id="main-content" class="content" tabindex="-1">
        <RouterView v-slot="{ Component, route }">
          <Transition name="page-fade" mode="out-in">
            <component :is="Component" :key="route.path" />
          </Transition>
        </RouterView>
      </main>
    </div>
    <Inspector />
    <TabBar v-if="mobile" />
    <CommandPalette />
    <DialogHost />
    <Toasts />
  </div>
</template>

<style scoped>
.shell {
  position: relative;
  display: flex;
  height: 100dvh;
  width: 100%;
  min-width: 0;
  overflow: hidden;
  isolation: isolate;
  background: transparent;
}
.skip-link {
  position: fixed;
  top: max(12px, env(safe-area-inset-top));
  left: 50%;
  z-index: 100;
  padding: 9px 14px;
  border: 1px solid var(--glass-border);
  border-radius: var(--radius-pill, 999px);
  color: var(--text-inverse);
  background: var(--accent);
  border-color: var(--accent-line);
  box-shadow: var(--glass-specular), var(--shadow-md);
  transform: translate(-50%, -180%);
  transition: transform 0.2s var(--ease-out);
}
.skip-link:focus-visible {
  transform: translate(-50%, 0);
}
.atmosphere {
  position: fixed;
  inset: 0;
  z-index: -1;
  pointer-events: none;
  background-color: var(--bg);
  background-image:
    radial-gradient(ellipse 46% 42% at 8% 8%, var(--bg-glow-1, transparent), transparent 72%),
    radial-gradient(ellipse 42% 46% at 92% 12%, var(--bg-glow-2, transparent), transparent 74%),
    radial-gradient(ellipse 54% 42% at 50% 96%, var(--bg-glow-3, transparent), transparent 78%),
    var(--rome-scene),
    var(--bg-gradient);
  background-position: center;
  background-size: cover;
  background-repeat: no-repeat;
  transform: translateZ(0);
}
.atmosphere::after {
  content: '';
  position: absolute;
  inset: 0;
  background: color-mix(in srgb, var(--bg) 12%, transparent);
}
:root[data-theme='dark'] .atmosphere::after {
  background: color-mix(in srgb, var(--bg) 24%, transparent);
}
.main {
  flex: 1;
  min-width: 0;
  min-height: 0;
  height: 100%;
  display: flex;
  flex-direction: column;
}
.content {
  flex: 1;
  min-height: 0;
  min-width: 0;
  overflow-y: auto;
  overflow-x: hidden;
  overscroll-behavior: contain;
  scroll-padding-block: 16px;
  scrollbar-gutter: stable;
  -webkit-overflow-scrolling: touch;
  touch-action: pan-y;
}
.content:focus {
  outline: none;
  box-shadow: none;
}
.shell.mobile {
  height: auto;
  min-height: 100dvh;
  overflow: visible;
}
.mobile .main {
  height: auto;
  overflow: visible;
}
.mobile .content {
  overflow: visible;
  overscroll-behavior: auto;
  scrollbar-gutter: auto;
  padding-bottom: calc(var(--tabbar-h, 64px) + 24px + env(safe-area-inset-bottom));
  scroll-padding-bottom: calc(var(--tabbar-h, 64px) + 24px + env(safe-area-inset-bottom));
}
@media (max-width: 1279px) and (min-width: 768px) {
  .content {
    scroll-padding-inline: 12px;
  }
}
@media (prefers-reduced-transparency: reduce) {
  .skip-link {
    box-shadow: var(--shadow-md);
  }
}
.page-fade-enter-active,
.page-fade-leave-active {
  transition: opacity 0.14s var(--ease-out), transform 0.14s var(--ease-out);
}
.page-fade-enter-from {
  opacity: 0;
  transform: translateY(4px);
}
.page-fade-leave-to {
  opacity: 0;
  transform: translateY(-2px);
}
@media (prefers-reduced-motion: reduce) {
  .content {
    scroll-behavior: auto;
  }
  .page-fade-enter-active,
  .page-fade-leave-active {
    transition: none;
  }
}
</style>
