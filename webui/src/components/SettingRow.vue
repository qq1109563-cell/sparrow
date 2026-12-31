<script setup lang="ts">
import { useId } from 'vue'

defineProps<{ title: string; hint?: string }>()
const id = useId()
const titleId = `${id}-title`
const hintId = `${id}-hint`
</script>

<template>
  <div class="sr" role="group" :aria-labelledby="titleId" :aria-describedby="hint ? hintId : undefined">
    <div class="sr-txt">
      <p :id="titleId">{{ title }}</p>
      <p v-if="hint" :id="hintId" class="sr-hint">{{ hint }}</p>
    </div>
    <div class="sr-ctl"><slot :title-id="titleId" :hint-id="hintId" /></div>
  </div>
</template>

<style scoped>
/* Rows may be teleported in from provider panels, so separators cannot rely on siblings:
   every row draws its own top line and the container (overflow: hidden) clips the first. */
.sr {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 12px;
  padding: 8px 12px;
  margin-top: -0.5px;
  border-top: 0.5px solid var(--hairline);
  transition: background 0.18s var(--ease-out);
  min-width: 0;
}
.sr:hover {
  background: color-mix(in srgb, var(--accent-soft) 48%, var(--glass-bg));
  border-top-color: color-mix(in srgb, var(--accent-line) 68%, var(--hairline));
}
.sr-txt {
  min-width: 0;
  font-size: 13px;
  line-height: 1.35;
  color: var(--text);
}
.sr-hint {
  margin-top: 2px;
  font-size: 11px;
  line-height: 1.35;
  color: color-mix(in srgb, var(--text-2) 82%, var(--text-3));
}
.sr-ctl {
  display: flex;
  align-items: center;
  gap: 6px;
  flex-shrink: 0;
}
@media (prefers-reduced-transparency: reduce) {
  .sr:hover {
    background: var(--fill-2);
  }
}
:root[data-theme='dark'] .sr-hint {
  color: color-mix(in srgb, var(--text-2) 92%, var(--text-3));
}
</style>
