<script setup lang="ts">
import { computed, onBeforeUnmount, onMounted, ref, watch } from 'vue'
import { ChevronLeft, ChevronRight, ChevronsLeft, ChevronsRight, Copy, Search } from '@lucide/vue'
import { api, ApiError, enc, type Schemas } from '@/api/client'
import { toast } from '@/stores/ui'
import { compact } from '@/utils/format'
import { kindLabel, kindTone } from './status'
import Badge from '@/components/ui/Badge.vue'
import Btn from '@/components/ui/Btn.vue'
import Skeleton from '@/components/ui/Skeleton.vue'

type Item = Schemas['LogBodyItemData']

const props = defineProps<{ id: string; kind: 'request' | 'response' }>()

const items = ref<Item[]>([])
const total = ref(0)
const hasNext = ref(false)
const page = ref(1)
const loading = ref(false)
const error = ref('')
const kindCounts = ref<{ kind: string; count: number }[]>([])
const filter = ref<string>('')
const query = ref('')
const appliedQuery = ref('')
const order = ref<'original' | 'reverse'>('reverse')
const open = ref<Set<string>>(new Set())
const rawView = ref<Set<string>>(new Set())
const full = ref<Record<string, string>>({})
const copiedKey = ref('')
let copiedTimer: number | undefined
let currentSeq = 0

const PAGE = 20
const JSON_FORMAT_LIMIT = 200 * 1024

async function load(reset = true): Promise<void> {
  const seq = ++currentSeq
  if (reset) page.value = 1
  loading.value = true
  error.value = ''
  try {
    const res = await api.get<Item[]>(`/logs/${enc(props.id)}/body`, {
      kind: props.kind,
      itemKind: filter.value || undefined,
      query: appliedQuery.value || undefined,
      sort: order.value,
      page: page.value,
      pageSize: PAGE,
    })
    if (seq !== currentSeq) return
    items.value = res.data
    open.value = new Set()
    rawView.value = new Set()
    total.value = res.meta.total ?? items.value.length
    hasNext.value = Boolean(res.meta.hasNext)
    const counts = (res.meta as { kindCounts?: { kind: string; count: number }[] }).kindCounts
    if (counts && !filter.value) kindCounts.value = counts
  } catch (err) {
    if (seq !== currentSeq) return
    error.value = err instanceof ApiError && err.code === 'RESOURCE_NOT_FOUND' ? '这条请求没有保存正文。' : (err as Error).message
  } finally {
    if (seq === currentSeq) loading.value = false
  }
}

const pages = computed(() => Math.max(1, Math.ceil(total.value / PAGE)))
function goto(n: number): void {
  const next = Math.min(Math.max(1, n), pages.value)
  if (next === page.value) return
  page.value = next
  load(false)
}

function key(item: Item): string {
  return `${item.seq}:${item.id ?? ''}`
}

function toggle(item: Item): void {
  const k = key(item)
  const next = new Set(open.value)
  if (next.has(k)) next.delete(k)
  else next.add(k)
  open.value = next
}

function bodyItemId(item: Item): string {
  return 'body-item-' + item.seq + '-' + (item.id || 'preview')
}

async function loadFull(item: Item): Promise<void> {
  if (!item.id) return
  const seq = currentSeq
  const reqId = props.id
  const reqKind = props.kind
  try {
    const res = await api.get<Item>(`/logs/${enc(reqId)}/body/items/${enc(item.id)}`, { kind: reqKind })
    if (seq !== currentSeq || reqId !== props.id || reqKind !== props.kind) return
    full.value = { ...full.value, [key(item)]: res.data.raw || res.data.text }
  } catch (err) {
    if (seq !== currentSeq || reqId !== props.id || reqKind !== props.kind) return
    toast('加载完整内容失败', 'error', (err as Error).message)
  }
}

function textOf(item: Item): string {
  return full.value[key(item)] ?? item.text
}

function truncated(item: Item): boolean {
  return !full.value[key(item)] && item.size > item.text.length + 16
}

function formattedJson(item: Item): string | null {
  const text = textOf(item)
  if (text.length > JSON_FORMAT_LIMIT) return null
  try {
    return JSON.stringify(JSON.parse(text), null, 2)
  } catch {
    return null
  }
}

function displayText(item: Item): string {
  const formatted = formattedJson(item)
  return formatted && !rawView.value.has(key(item)) ? formatted : textOf(item)
}

function toggleRawView(item: Item): void {
  const k = key(item)
  const next = new Set(rawView.value)
  if (next.has(k)) next.delete(k)
  else next.add(k)
  rawView.value = next
}

function copyWithExecCommand(text: string): boolean {
  const textarea = document.createElement('textarea')
  textarea.value = text
  textarea.setAttribute('readonly', '')
  textarea.style.position = 'fixed'
  textarea.style.left = '-9999px'
  textarea.style.opacity = '0'
  document.body.appendChild(textarea)
  textarea.select()
  textarea.setSelectionRange(0, textarea.value.length)
  try {
    return document.execCommand('copy')
  } catch {
    return false
  } finally {
    document.body.removeChild(textarea)
  }
}

async function copy(item: Item): Promise<void> {
  try {
    await navigator.clipboard.writeText(textOf(item))
    copiedKey.value = key(item)
    window.clearTimeout(copiedTimer)
    copiedTimer = window.setTimeout(() => { copiedKey.value = '' }, 1800)
    toast('已复制', 'success')
  } catch {
    if (copyWithExecCommand(textOf(item))) {
      copiedKey.value = key(item)
      window.clearTimeout(copiedTimer)
      copiedTimer = window.setTimeout(() => { copiedKey.value = '' }, 1800)
      toast('已复制', 'success')
    } else {
      toast('复制失败，请手动选择正文复制', 'error')
    }
  }
}

const chips = computed(() => [{ kind: '', count: kindCounts.value.reduce((a, b) => a + b.count, 0) }, ...kindCounts.value])

watch([filter, order], () => load())
watch(
  () => props.id,
  () => {
    full.value = {}
    open.value = new Set()
    rawView.value = new Set()
    load()
  },
)
onMounted(() => load())
onBeforeUnmount(() => {
  currentSeq++
  window.clearTimeout(copiedTimer)
  window.clearTimeout(searchTimer)
})

let searchTimer: number | undefined
watch(query, (q) => {
  window.clearTimeout(searchTimer)
  searchTimer = window.setTimeout(() => {
    appliedQuery.value = q.trim()
    load()
  }, 320)
})
</script>

<template>
  <div class="viewer">
    <div class="tools viewer-toolbar">
      <div class="search">
        <Search />
        <input v-model="query" placeholder="在正文中搜索" />
      </div>
      <button class="order order-chip" @click="order = order === 'reverse' ? 'original' : 'reverse'">
        {{ order === 'reverse' ? '最新在前' : '最早在前' }}
      </button>
    </div>
    <div v-if="kindCounts.length > 1" class="chips">
      <button v-for="c in chips" :key="c.kind" class="chip" :class="{ on: filter === c.kind }" @click="filter = c.kind">
        {{ c.kind ? kindLabel(c.kind) : '全部' }}<span class="mono">{{ c.count }}</span>
      </button>
    </div>

    <p v-if="error" class="err">{{ error }}</p>
    <div v-else-if="loading && !items.length" class="sk">
      <Skeleton v-for="i in 4" :key="i" h="34px" r="8px" />
    </div>
    <p v-else-if="!items.length" class="none">没有内容</p>

    <div class="items" :class="{ dim: loading }">
      <div v-for="item in items" :key="key(item)" class="item code-card" :class="{ open: open.has(key(item)) }">
        <button
          class="item-head"
          :aria-expanded="open.has(key(item))"
          :aria-controls="bodyItemId(item)"
          @click="toggle(item)"
        >
          <ChevronRight class="chev" aria-hidden="true" />
          <Badge :tone="kindTone(item.kind)">{{ kindLabel(item.kind) }}</Badge>
          <span class="summary truncate">{{ item.summary }}</span>
          <span class="size mono">{{ compact(item.size) }}</span>
        </button>
        <div v-if="open.has(key(item))" :id="bodyItemId(item)" class="item-body code-body">
          <pre class="code-preview" tabindex="0" aria-label="正文内容">{{ displayText(item) }}</pre>
          <div class="item-actions">
            <Btn v-if="truncated(item)" size="sm" variant="ghost" @click="loadFull(item)">显示完整内容</Btn>
            <Btn v-if="formattedJson(item)" size="sm" variant="ghost" :aria-label="rawView.has(key(item)) ? '格式化 JSON' : '查看 JSON 原文'" @click="toggleRawView(item)">{{ rawView.has(key(item)) ? '格式化' : '原文' }}</Btn>
            <Btn size="sm" variant="ghost" :aria-label="copiedKey === key(item) ? '已复制正文' : '复制正文'" @click="copy(item)"><Copy aria-hidden="true" /> {{ copiedKey === key(item) ? '已复制' : '复制' }}</Btn>
          </div>
        </div>
      </div>
    </div>
    <div v-if="pages > 1" class="pager">
      <span class="pinfo">共 {{ total }} 条 · 第 {{ page }} / {{ pages }} 页</span>
      <Btn icon size="sm" title="第一页" :disabled="page <= 1 || loading" @click="goto(1)"><ChevronsLeft /></Btn>
      <Btn icon size="sm" title="上一页" :disabled="page <= 1 || loading" @click="goto(page - 1)"><ChevronLeft /></Btn>
      <Btn icon size="sm" title="下一页" :disabled="(!hasNext && page >= pages) || loading" @click="goto(page + 1)"><ChevronRight /></Btn>
      <Btn icon size="sm" title="最后一页" :disabled="page >= pages || loading" @click="goto(pages)"><ChevronsRight /></Btn>
    </div>
  </div>
</template>

<style scoped>
.viewer {
  display: flex;
  flex-direction: column;
  gap: 12px;
  min-width: 0;
  color: var(--text);
}
.tools {
  display: flex;
  align-items: center;
  flex-wrap: wrap;
  gap: 8px;
}
.search {
  flex: 1;
  display: flex;
  align-items: center;
  gap: 6px;
  height: 28px;
  padding: 0 9px;
  border-radius: var(--radius-sm);
  background: color-mix(in srgb, var(--surface) 78%, var(--fill-3));
  border: 1px solid color-mix(in srgb, var(--border) 80%, var(--accent) 20%);
  box-shadow: inset 0 1px 0 var(--rome-glass-highlight, rgb(255 255 255 / 35%)), var(--shadow-sm);
}
.search svg {
  width: 13px;
  height: 13px;
  color: var(--text-3);
}
.search input {
  flex: 1;
  min-width: 0;
  border: 0;
  outline: 0;
  background: none;
  font-size: 12.5px;
}
.search input::placeholder {
  color: var(--text-3);
  opacity: 0.82;
}
.order {
  height: 28px;
  padding: 0 10px;
  border-radius: var(--radius-sm);
  font-size: 12px;
  color: var(--text-2);
  background: var(--fill-3);
  box-shadow: inset 0 0 0 0.5px var(--border);
  transition: background 0.15s, color 0.15s, transform 0.15s;
  white-space: nowrap;
}
.order:hover {
  color: var(--text);
  background: var(--surface-hover);
}
.order:active {
  transform: scale(0.98);
}
.chips {
  display: flex;
  flex-wrap: wrap;
  gap: 6px;
}
.chip {
  display: inline-flex;
  align-items: center;
  gap: 5px;
  height: 22px;
  padding: 0 8px;
  border-radius: 999px;
  font-size: 11.5px;
  color: var(--text-2);
  background: var(--fill-3);
  box-shadow: inset 0 0 0 0.5px var(--border);
}
.chip span {
  font-size: 10.5px;
  color: var(--text-3);
}
.chip.on {
  background: var(--accent-soft);
  color: var(--accent);
  box-shadow: inset 0 0 0 0.5px color-mix(in srgb, var(--accent) 40%, transparent);
}
.chip:hover:not(.on) {
  color: var(--accent);
  background: color-mix(in srgb, var(--surface-hover) 72%, var(--accent) 28%);
}
.items {
  display: flex;
  flex-direction: column;
  gap: 4px;
}
.item {
  border-radius: var(--radius-sm);
  background: color-mix(in srgb, var(--surface) 86%, var(--fill-3));
  border: 1px solid color-mix(in srgb, var(--border) 80%, var(--accent) 20%);
  box-shadow: inset 0 1px 0 var(--rome-glass-highlight, rgb(255 255 255 / 30%)), var(--shadow-sm);
  transition: background 0.18s, box-shadow 0.18s;
}
.item.open {
  background: color-mix(in srgb, var(--surface-sunken) 82%, var(--accent) 18%);
  box-shadow: inset 0 0 0 0.5px color-mix(in srgb, var(--accent) 28%, var(--hairline));
}
.item-head:hover {
  background: color-mix(in srgb, var(--surface-hover) 70%, transparent);
}
.item-head {
  display: flex;
  align-items: center;
  gap: 8px;
  width: 100%;
  min-height: 40px;
  padding: 0 10px 0 6px;
  text-align: left;
  color: var(--text);
  border-radius: inherit;
}
.item-head:focus-visible,
.order:focus-visible,
.chip:focus-visible {
  outline: 2px solid var(--accent);
  outline-offset: 2px;
}
.chev {
  width: 14px;
  height: 14px;
  color: var(--text-3);
  flex-shrink: 0;
  transition: transform 0.2s var(--ease-out);
}
.open .chev {
  transform: rotate(90deg);
}
.summary {
  flex: 1;
  min-width: 0;
  font-size: 12.5px;
  color: var(--text-2);
}
.size {
  font-size: 10.5px;
  color: var(--text-3);
}
.item-body {
  padding: 0 10px 12px;
}
pre {
  margin: 0;
  max-height: 420px;
  overflow: auto;
  padding: 14px 15px;
  border-radius: 10px;
  background: color-mix(in srgb, var(--surface-sunken) 88%, var(--accent) 12%);
  border: 1px solid color-mix(in srgb, var(--accent) 18%, var(--border));
  box-shadow: inset 0 1px 0 var(--rome-glass-highlight, rgb(255 255 255 / 24%)), var(--shadow-sm);
  color: var(--text);
  font-family: var(--font-mono);
  font-size: 11.5px;
  line-height: 1.65;
  tab-size: 2;
  white-space: pre;
  word-break: normal;
  overflow-wrap: normal;
  overscroll-behavior: contain;
  color-scheme: light dark;
}
pre:focus-visible {
  outline: 2px solid var(--accent);
  outline-offset: -2px;
}
pre::selection {
  color: var(--text-inverse);
  background: var(--accent);
}
.item-actions {
  display: flex;
  justify-content: flex-end;
  flex-wrap: wrap;
  gap: 4px;
  margin-top: 6px;
}
.err,
.none {
  padding: 18px 0;
  text-align: center;
  font-size: 12.5px;
  color: var(--text-3);
}
.sk {
  display: flex;
  flex-direction: column;
  gap: 4px;
}
.pager {
  display: flex;
  align-items: center;
  justify-content: flex-end;
  gap: 6px;
  padding-top: 8px;
}
.pinfo {
  margin-right: auto;
  font-size: 12px;
  color: var(--text-3);
}
.more {
  display: flex;
  justify-content: center;
  padding: 4px 0 8px;
}
@media (max-width: 480px) {
  .viewer-toolbar {
    flex-wrap: wrap;
  }
  .search {
    flex-basis: 100%;
  }
  .order {
    margin-left: auto;
  }
  .item-head {
    min-height: 44px;
    padding-right: 8px;
  }
  .item-body {
    padding: 0 8px 10px;
  }
  pre {
    max-height: 360px;
    padding: 12px;
    font-size: 11px;
    line-height: 1.55;
    white-space: pre-wrap;
    overflow-wrap: anywhere;
  }
  .pager {
    flex-wrap: wrap;
    justify-content: flex-start;
  }
  .pinfo {
    flex-basis: 100%;
    margin-right: 0;
  }
}
@supports selector(:root[data-theme='light'][data-palette='snow']) {
  :global(:root[data-theme='light'][data-palette='snow']) .viewer-toolbar,
  :global(:root[data-theme='light'][data-palette='snow']) .search,
  :global(:root[data-theme='light'][data-palette='snow']) .order,
  :global(:root[data-theme='light'][data-palette='snow']) .chip,
  :global(:root[data-theme='light'][data-palette='snow']) .item,
  :global(:root[data-theme='light'][data-palette='snow']) pre {
    border: 1px solid var(--border);
  }
  :global(:root[data-theme='light'][data-palette='snow']) .search input::placeholder {
    color: var(--text-2);
    opacity: 0.9;
  }
}
</style>
