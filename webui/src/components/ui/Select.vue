<script lang="ts">
let selectId = 0
</script>

<script setup lang="ts" generic="T extends string | number | null">
import { computed, nextTick, onBeforeUnmount, ref, watch } from 'vue'
import { Check, ChevronDown, Search } from '@lucide/vue'
import { focusableElements } from '@/utils/focusTrap'

const props = defineProps<{
  modelValue: T
  options: { value: T; label: string; disabled?: boolean; hint?: string }[]
  placeholder?: string
  disabled?: boolean
  width?: string
  searchable?: boolean
}>()
const emit = defineEmits<{ 'update:modelValue': [value: T] }>()

const open = ref(false)
const query = ref('')
const active = ref(-1)
const trigger = ref<HTMLElement | null>(null)
const panel = ref<HTMLElement | null>(null)
const searchInput = ref<HTMLInputElement | null>(null)
const pos = ref({ left: 0, top: 0, width: 0, up: false, maxHeight: 420 })
const listboxId = `sparrow-select-${++selectId}`

const current = computed(() => props.options.find((o) => o.value === props.modelValue))
const withSearch = computed(() => props.searchable ?? props.options.length > 10)
const visible = computed(() => {
  const q = query.value.trim().toLowerCase()
  return q ? props.options.filter((o) => o.label.toLowerCase().includes(q) || String(o.value ?? '').toLowerCase().includes(q)) : props.options
})

function place(): void {
  const el = trigger.value
  if (!el) return
  const r = el.getBoundingClientRect()
  const below = Math.max(0, window.innerHeight - r.bottom - 8)
  const above = Math.max(0, r.top - 8)
  const measuredHeight = panel.value?.getBoundingClientRect().height ?? 340
  const up = above > below && below < measuredHeight
  const maxHeight = Math.max(1, Math.min(420, up ? above : below))
  const width = Math.min(Math.max(r.width, 180), window.innerWidth - 16)
  const left = Math.min(Math.max(8, r.left), window.innerWidth - width - 8)
  pos.value = { left, top: up ? r.top - 6 : r.bottom + 6, width, up, maxHeight }
}

function firstEnabled(list = visible.value): number {
  return list.findIndex((o) => !o.disabled)
}

function moveActive(step: number, edge?: 'start' | 'end'): void {
  const list = visible.value
  if (!list.length) {
    active.value = -1
    return
  }
  if (edge) {
    active.value = edge === 'start' ? firstEnabled(list) : [...list].map((o, i) => ({ o, i })).reverse().find(({ o }) => !o.disabled)?.i ?? -1
  } else {
    let idx = active.value
    for (let k = 0; k < list.length; k++) {
      idx = (idx + step + list.length) % list.length
      if (!list[idx]?.disabled) {
        active.value = idx
        break
      }
    }
  }
  nextTick(scrollActive)
}

function scrollActive(): void {
  if (active.value < 0) return
  panel.value?.querySelector<HTMLElement>(`#${listboxId}-option-${active.value}`)?.scrollIntoView({ block: 'nearest' })
}

function show(): void {
  if (props.disabled) return
  place()
  query.value = ''
  const selected = visible.value.findIndex((o) => o.value === props.modelValue && !o.disabled)
  active.value = selected >= 0 ? selected : firstEnabled()
  open.value = true
  nextTick(() => {
    if (withSearch.value) searchInput.value?.focus()
    else panel.value?.focus()
    place()
    scrollActive()
  })
}

function close(): void {
  open.value = false
}

function pick(o: { value: T; disabled?: boolean }): void {
  if (o.disabled) return
  emit('update:modelValue', o.value)
  close()
  trigger.value?.focus()
}

function onKey(e: KeyboardEvent): void {
  if (e.isComposing || e.keyCode === 229) return
  if (!open.value) {
    if (e.key === 'Enter' || e.key === ' ' || e.key === 'ArrowDown') {
      e.preventDefault()
      show()
    }
    return
  }
  if (e.key === 'Escape') {
    e.preventDefault()
    e.stopPropagation()
    close()
    trigger.value?.focus()
  } else if (e.key === 'Tab') {
    close()
    const trig = trigger.value
    const modal = trig?.closest<HTMLElement>('[aria-modal="true"]') ?? null
    if (trig && modal) {
      e.preventDefault()
      const items = focusableElements(modal)
      const idx = items.indexOf(trig)
      if (idx >= 0 && items.length > 0) {
        const nextIdx = (idx + (e.shiftKey ? -1 : 1) + items.length) % items.length
        items[nextIdx]?.focus()
      } else {
        trig.focus()
      }
    } else if (trig) {
      trig.focus()
    }
  } else if (e.key === 'ArrowDown' || e.key === 'ArrowUp') {
    e.preventDefault()
    moveActive(e.key === 'ArrowDown' ? 1 : -1)
  } else if (e.key === 'Home' || e.key === 'End') {
    e.preventDefault()
    moveActive(0, e.key === 'Home' ? 'start' : 'end')
  } else if (e.key === 'Enter') {
    e.preventDefault()
    const o = visible.value[active.value]
    if (o) pick(o)
  }
}

function onDoc(e: MouseEvent): void {
  const t = e.target as Node
  if (trigger.value?.contains(t) || panel.value?.contains(t)) return
  close()
}

watch(open, (v) => {
  if (v) {
    document.addEventListener('mousedown', onDoc, true)
    window.addEventListener('resize', close)
    window.addEventListener('scroll', place, true)
  } else {
    document.removeEventListener('mousedown', onDoc, true)
    window.removeEventListener('resize', close)
    window.removeEventListener('scroll', place, true)
  }
})
watch(query, () => {
  active.value = firstEnabled()
  nextTick(scrollActive)
})
onBeforeUnmount(() => {
  document.removeEventListener('mousedown', onDoc, true)
  window.removeEventListener('resize', close)
  window.removeEventListener('scroll', place, true)
})
</script>

<template>
  <button
    ref="trigger"
    type="button"
    class="ctl trig"
    :class="{ disabled, open }"
    :style="{ width }"
    :disabled="disabled"
    aria-haspopup="listbox"
    :aria-expanded="open"
    :aria-controls="listboxId"
    @click="open ? close() : show()"
    @keydown="onKey"
  >
    <span class="val" :class="{ ph: !current }">{{ current?.label ?? placeholder ?? '请选择' }}</span>
    <ChevronDown class="chev" />
  </button>
  <Teleport to="body">
    <div
      v-if="open"
      ref="panel"
      :id="listboxId"
      class="sel-pop"
      :class="{ up: pos.up }"
      :style="{ left: `${pos.left}px`, top: `${pos.top}px`, minWidth: `${pos.width}px`, maxHeight: `${pos.maxHeight}px` }"
      role="listbox"
      tabindex="-1"
      data-select-open
      :aria-activedescendant="!withSearch && active >= 0 ? `${listboxId}-option-${active}` : undefined"
      @keydown="onKey"
    >
      <label v-if="withSearch" class="sel-search">
        <Search />
        <input
          ref="searchInput"
          v-model="query"
          placeholder="搜索…"
          aria-label="搜索选项"
          role="combobox"
          aria-autocomplete="list"
          aria-expanded="true"
          :aria-controls="listboxId"
          :aria-activedescendant="active >= 0 ? `${listboxId}-option-${active}` : undefined"
        />
      </label>
      <div class="sel-list">
        <button
          v-for="(o, i) in visible"
          :key="`${typeof o.value}:${String(o.value)}`"
          :id="`${listboxId}-option-${i}`"
          type="button"
          class="opt"
          :class="{ on: o.value === modelValue, act: i === active }"
          :disabled="o.disabled"
          tabindex="-1"
          role="option"
          :aria-selected="o.value === modelValue"
          :aria-disabled="o.disabled || undefined"
          @mouseenter="active = i"
          @click="pick(o)"
        >
          <span class="ol">{{ o.label }}</span>
          <span v-if="o.hint" class="oh">{{ o.hint }}</span>
          <Check v-if="o.value === modelValue" class="ok" />
        </button>
        <p v-if="!visible.length" class="none">没有匹配的选项</p>
      </div>
    </div>
  </Teleport>
</template>

<style scoped>
.trig {
  display: inline-flex;
  align-items: center;
  gap: 9px;
  padding: 0 11px 0 13px;
  text-align: left;
  cursor: pointer;
}
.val {
  flex: 1;
  min-width: 0;
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
}
.val.ph {
  color: var(--text-3);
}
.chev {
  width: 15px;
  height: 15px;
  flex-shrink: 0;
  color: color-mix(in srgb, var(--accent) 72%, var(--text-2));
  transition: transform 0.15s;
}
.trig.open .chev {
  transform: rotate(180deg);
}
</style>

<style>
.sel-pop {
  position: fixed;
  z-index: 3000;
  max-width: min(420px, calc(100vw - 16px));
  display: flex;
  flex-direction: column;
  overflow: hidden;
  padding: 7px;
  border-radius: 16px;
  background: color-mix(in srgb, var(--popover) 94%, var(--surface-sunken));
  border: 0.75px solid color-mix(in srgb, var(--accent-line) 82%, var(--border-strong));
  -webkit-backdrop-filter: blur(22px) saturate(145%);
  backdrop-filter: blur(22px) saturate(145%);
  box-shadow: var(--shadow-lg), inset 0 0 0 0.5px color-mix(in srgb, white 36%, transparent),
    inset 0 1px 0 color-mix(in srgb, white 24%, transparent);
  color: var(--text);
  font-size: 13px;
}
.sel-pop.up {
  transform: translateY(-100%);
}
.sel-search {
  display: flex;
  align-items: center;
  gap: 6px;
  height: 34px;
  margin: 1px 1px 6px;
  padding: 0 10px;
  border-radius: 999px;
  background: color-mix(in srgb, var(--surface-solid) 78%, var(--fill-3));
  box-shadow: inset 0 0 0 0.75px color-mix(in srgb, var(--accent-line) 72%, var(--border-strong)), inset 0 1px 0 color-mix(in srgb, white 24%, transparent);
  color: color-mix(in srgb, var(--accent) 72%, var(--text-2));
}
.sel-search svg {
  width: 14px;
  height: 14px;
}
.sel-search input {
  flex: 1;
  min-width: 0;
  border: 0;
  outline: 0;
  background: none;
  color: var(--text);
}
.sel-search:focus-within {
  box-shadow: inset 0 0 0 0.9px var(--accent), 0 0 0 3px color-mix(in srgb, var(--accent-soft) 72%, transparent);
}
.sel-list {
  flex: 1 1 auto;
  min-height: 0;
  overflow-y: auto;
}
.sel-pop .opt {
  width: 100%;
  display: flex;
  align-items: center;
  gap: 8px;
  min-height: 36px;
  padding: 0 11px;
  border: 0.5px solid transparent;
  transition: background 0.15s var(--ease-out), border-color 0.15s var(--ease-out);
  border-radius: var(--radius-sm);
  text-align: left;
  color: var(--text);
}
.sel-pop .opt.act {
  background: color-mix(in srgb, var(--accent-soft) 72%, transparent);
  border-color: color-mix(in srgb, var(--accent) 28%, var(--border));
}
.sel-pop .opt.on {
  color: var(--accent);
  font-weight: 600;
}
.sel-pop .opt:disabled {
  opacity: 0.45;
}
.sel-pop .ol {
  flex: 1;
  min-width: 0;
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
}
.sel-pop .oh {
  font-size: 11.5px;
  color: var(--text-3);
}
.sel-pop .ok {
  width: 13px;
  height: 13px;
  padding: 2px;
  border-radius: 999px;
  background: var(--accent);
  color: var(--text-inverse);
  flex-shrink: 0;
}
.sel-pop .none {
  padding: 10px;
  color: var(--text-3);
  text-align: center;
}
@media (prefers-reduced-transparency: reduce) {
  .sel-pop {
    background: var(--surface-solid);
    -webkit-backdrop-filter: none;
    backdrop-filter: none;
  }
}
:root[data-theme='dark'] .sel-pop {
  background: color-mix(in srgb, var(--surface-solid) 97%, var(--accent-soft));
  border-color: color-mix(in srgb, var(--accent-line) 86%, var(--border-strong));
  box-shadow: var(--shadow-lg), inset 0 1px 0 color-mix(in srgb, white 14%, transparent);
}
:root[data-theme='dark'] .sel-pop .opt.act {
  background: color-mix(in srgb, var(--accent-soft) 82%, var(--surface-sunken));
  border-color: color-mix(in srgb, var(--accent) 46%, var(--border));
}
:root[data-theme='dark'] .sel-pop .oh,
:root[data-theme='dark'] .sel-pop .none {
  color: color-mix(in srgb, var(--text-2) 86%, white);
}
</style>
