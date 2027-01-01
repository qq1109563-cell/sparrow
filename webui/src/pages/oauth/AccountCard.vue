<script lang="ts">
import { num, quotaLabel, usageValue, type UsageSection } from './meta'

/** Prefer the first metered window in provider order, then a balance. */
export function primaryQuota(sections: UsageSection[] = []) {
  let balance = ''
  let note = ''
  let firstQuota: { label: string; left: number; note: string } | null = null
  for (const section of sections) {
    if (section.id === 'claudeReset') continue
    for (const item of section.items) {
      if (item.label === '套餐' || item.label === '资源包' || item.label.includes('重置卡')) continue
      const label = quotaLabel(section, item)
      const used = num(item.usedPercent)
      const left = num(item.remainingPercent) ?? (used === null ? null : 100 - used)
      if (left !== null && !firstQuota) firstQuota = { label, left: Math.max(0, Math.min(100, left)), note: item.note || '' }
      if (!note && (item.note === 'failed' || item.note === 'timeout')) note = item.note
      if (!balance && usageValue(item)) balance = label + ' · ' + usageValue(item)
    }
  }
  return firstQuota ? { ...firstQuota, note: firstQuota.note || note } : { label: balance || '暂无额度数据', left: null, note }
}
</script>

<script setup lang="ts">
import { computed, nextTick, ref } from 'vue'
import { ChevronRight, LogIn } from '@lucide/vue'
import ProviderIcon from '@/components/ProviderIcon.vue'
import Badge from '@/components/ui/Badge.vue'
import Meter from '@/components/ui/Meter.vue'
import Switch from '@/components/ui/Switch.vue'
import { pctValue } from '@/utils/format'
import { accountState, providerMeta, type AccountSummary } from './meta'
import { accountRestrictions } from '@/utils/oauthPause'

const props = defineProps<{ account: AccountSummary; selected?: boolean; dragging?: boolean; busy?: string; row?: boolean; priority?: number; total?: number; priorityBusy?: boolean }>()
const emit = defineEmits<{ toggle: [on: boolean]; open: []; relogin: []; setPriority: [rank: number]; priorityEditing: [editing: boolean] }>()
const editingPriority = ref(false)
const priorityDraft = ref('')
const priorityInput = ref<HTMLInputElement | null>(null)
let prioritySubmitted = false
function beginPriorityEdit(): void {
  if (props.priorityBusy || (props.total ?? 0) <= 1 || props.priority === undefined) return
  priorityDraft.value = String(props.priority)
  prioritySubmitted = false
  editingPriority.value = true
  emit('priorityEditing', true)
  void nextTick(() => { priorityInput.value?.focus(); priorityInput.value?.select() })
}
function finishPriority(commit: boolean): void {
  if (!editingPriority.value || prioritySubmitted) return
  prioritySubmitted = true
  let next = props.priority ?? 1
  if (commit) {
    const total = Math.max(1, props.total ?? 1)
    const raw = String(priorityDraft.value ?? '').trim()
    const parsed = Number(raw)
    const validInteger = /^[+-]?\d+$/.test(raw) && !Number.isNaN(parsed)
    if (validInteger) next = Math.min(total, Math.max(1, parsed))
  }
  editingPriority.value = false
  if (commit && next !== props.priority) emit('setPriority', next)
  emit('priorityEditing', false)
}
function onPriorityKeydown(event: KeyboardEvent): void {
  if (event.key === 'Enter') { event.preventDefault(); finishPriority(true) }
  else if (event.key === 'Escape') { event.preventDefault(); finishPriority(false) }
}
const state = computed(() => accountState(props.account))
const quota = computed(() => primaryQuota(props.account.card?.usageSections))
const blocked = computed(() => props.account.provider === 'antigravity' && props.account.disabledReason === '渠道开关已关闭')
const needsRelogin = computed(() => accountRestrictions(props.account).some((fact) => fact.scope === 'account' && fact.kind === 'auth_error'))
const staleQuota = computed(() => quota.value.note === 'failed' || quota.value.note === 'timeout')
const exhausted = computed(() => quota.value.left === 0 && !staleQuota.value)
</script>

<template>
  <article
    :class="[row ? 'arow' : 'ac', { selected, dragging }]"
    :aria-label="providerMeta(account.provider).label + '，' + account.displayName + '，' + state.label"
    aria-keyshortcuts="Alt+ArrowUp Alt+ArrowDown" tabindex="0" @click="emit('open')"
  >
    <div class="who">
      <div class="priority-control" @click.stop @pointerdown.stop @keydown.stop>
        <input v-if="editingPriority" ref="priorityInput" v-model="priorityDraft" type="number" inputmode="numeric" min="1" :max="total || undefined" class="prio-input num" :aria-label="account.displayName + '，优先级数字，当前 ' + priority" @keydown="onPriorityKeydown" @blur="finishPriority(true)" />
        <button v-else-if="priority !== undefined" type="button" class="prio-badge num" :disabled="priorityBusy || (total ?? 0) <= 1" title="点击修改优先级（数字越小越优先）" :aria-label="account.displayName + '，当前优先级 ' + priority" @click="beginPriorityEdit">#{{ priority }}</button>
      </div>
      <ProviderIcon :provider="account.provider" :size="38" :state="state.key === 'disabled' ? 'disabled' : state.key === 'invalid' ? 'error' : 'idle'" />
      <div class="identity">
        <p class="name truncate" :title="account.displayName">{{ account.displayName }}</p>
      </div>
    </div>
    <div class="quota">
      <div class="caption">
        <span class="truncate" :title="quota.label">{{ quota.label }}</span>
        <b v-if="exhausted" class="num exhausted">已耗尽</b>
        <b v-else-if="quota.left !== null" class="num">剩余 {{ pctValue(quota.left) }}</b>
        <span v-if="staleQuota" class="stale">刷新失败（旧数据）</span>
      </div>
      <Meter v-if="quota.left !== null" :value="quota.left" remaining :aria-label="quota.label + '剩余'" />
    </div>
    <div class="controls" @click.stop @pointerdown.stop @keydown.stop>
      <Badge :tone="state.tone" dot>{{ state.label }}</Badge>
      <button v-if="needsRelogin" type="button" class="relogin" :aria-label="account.displayName + '重新授权'" @click="emit('relogin')"><LogIn />重新授权</button>
      <Switch :model-value="account.enabled" :disabled="blocked && !account.enabled" :loading="busy === 'toggle'"
        :label="'启用账号 ' + account.displayName" :title="blocked ? '需要先开启 Antigravity 授权' : account.enabled ? '停用账号' : '启用账号'"
        @update:model-value="emit('toggle', $event)" />
      <button type="button" class="act" :aria-label="account.displayName + ' 详情'" @click="emit('open')">详情<ChevronRight /></button>
    </div>
  </article>
</template>

<style scoped>
.ac, .arow {
  display: grid;
  align-items: center;
  min-width: 0;
  gap: 12px;
  padding: 16px 18px;
  border-radius: 20px;
  border: 1px solid var(--glass-border);
  background: var(--glass-bg);
  box-shadow: var(--glass-specular), var(--shadow-sm);
  backdrop-filter: var(--glass-blur);
  cursor: pointer;
  user-select: none;
  -webkit-user-select: none;
  -webkit-touch-callout: none;
}
.ac { grid-template-columns: minmax(0, 1fr) auto; }
.ac .quota { grid-area: 2 / 1 / 3 / -1; }
@media (max-width: 420px) {
  .ac { grid-template-columns: minmax(0, 1fr); }
  .ac .controls { grid-column: 1; justify-content: flex-start; flex-wrap: wrap; }
  .ac .quota { grid-area: 3 / 1; }
}
.arow { grid-template-columns: var(--cols); }
article:hover, article.selected { border-color: var(--accent); box-shadow: var(--shadow-md); }
article.dragging { opacity: .6; border-style: dashed; }
article:focus-visible, .act:focus-visible { outline: 2px solid var(--accent); outline-offset: 2px; }
.who, .controls, .act, .caption { display: flex; align-items: center; gap: 10px; min-width: 0; }
.priority-control { display: inline-flex; flex: 0 0 auto; align-items: center; min-width: 34px; }
.prio-badge, .prio-input { min-height: 28px; border: 1px solid var(--glass-border); border-radius: 999px; color: var(--text-2); background: var(--fill-2); font-size: 11px; font-weight: 700; }
.prio-badge { min-width: 44px; min-height: 40px; padding: 0 10px; cursor: text; }
.prio-badge:hover:not(:disabled), .prio-badge:focus-visible { color: var(--accent); border-color: var(--accent-line); background: var(--accent-soft); }
.prio-badge:disabled { cursor: default; opacity: .6; }
.prio-input { width: 64px; min-height: 40px; padding: 0 8px; text-align: center; outline: none; }
.prio-input:focus { border-color: var(--accent); box-shadow: 0 0 0 3px var(--accent-soft); }
.identity, .quota { min-width: 0; }
.name { font-size: 14px; font-weight: 600; }
.caption { justify-content: space-between; color: var(--text-2); font-size: 12px; }
.caption b { color: var(--text); white-space: nowrap; }
.caption .exhausted { color: var(--red); }
.stale { flex: 0 0 auto; color: var(--orange); font-size: 11px; white-space: nowrap; }
.quota { display: grid; gap: 6px; grid-template-columns: minmax(0, 1fr); }
.controls { justify-content: flex-end; }
.act { gap: 1px; border-radius: 10px; min-height: 36px; padding: 0 6px; color: var(--text); font-size: 13px; }
.act:hover { background: var(--accent-soft); }
.act svg { width: 15px; height: 15px; }
.relogin { display: inline-flex; align-items: center; gap: 4px; min-height: 32px; padding: 0 8px; border-radius: 9px; color: var(--accent); font-size: 12px; font-weight: 600; }
.relogin:hover { background: var(--accent-soft); }
.relogin svg { width: 14px; height: 14px; }
.ac, .arow { touch-action: pan-y; }
@media (max-width: 767px) { .prio-input { font-size: 16px; } }

/* Keep white account cards distinct from Snow's white page surface. */
:root[data-theme='light'][data-palette='snow'] .ac,
:root[data-theme='light'][data-palette='snow'] .arow {
  border-color: color-mix(in srgb, var(--text) 18%, var(--glass-border));
  box-shadow: inset 0 1px 0 rgb(255 255 255 / 96%), 0 1px 0 rgb(15 23 42 / 5%), var(--shadow-sm);
}
:root[data-theme='light'][data-palette='snow'] article:hover,
:root[data-theme='light'][data-palette='snow'] article.selected,
:root[data-theme='light'][data-palette='snow'] article:focus-visible {
  border-color: color-mix(in srgb, var(--accent) 58%, var(--text) 18%);
  box-shadow: inset 0 0 0 1px color-mix(in srgb, var(--accent) 22%, transparent), 0 2px 0 rgb(15 23 42 / 6%), var(--shadow-md);
}
</style>
