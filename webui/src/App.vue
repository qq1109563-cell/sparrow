<script setup lang="ts">
import { nextTick, onMounted, ref, watch } from 'vue'
import { useRoute } from 'vue-router'
import { routeTitle } from './router'

const route = useRoute()
const routeAnnouncement = ref('')

async function focusMainContent(): Promise<void> {
  await nextTick()
  const content = document.querySelector<HTMLElement>('.content')
  if (!content) return
  if (!content.hasAttribute('tabindex')) content.tabIndex = -1
  content.focus({ preventScroll: true })
  routeAnnouncement.value = ''
  await nextTick()
  routeAnnouncement.value = `已切换到${routeTitle(route)}`
}

onMounted(() => {
  void focusMainContent()
})

watch(
  () => route.fullPath,
  () => {
    void focusMainContent()
  },
  { flush: 'post' },
)
</script>

<template>
  <div class="sr-only" aria-live="polite" aria-atomic="true">{{ routeAnnouncement }}</div>
  <RouterView />
</template>

<style scoped>
.sr-only {
  position: absolute;
  width: 1px;
  height: 1px;
  padding: 0;
  margin: -1px;
  overflow: hidden;
  clip: rect(0, 0, 0, 0);
  white-space: nowrap;
  border: 0;
}
</style>
