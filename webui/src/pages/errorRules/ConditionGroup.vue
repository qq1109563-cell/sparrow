<script setup lang="ts">
import { Brackets, Plus, Trash2 } from '@lucide/vue'
import Disclosure from '@/components/ui/Disclosure.vue'
import Segmented from '@/components/ui/Segmented.vue'
import ConditionRow from './ConditionRow.vue'
import { countConds, newCond, newGroup, type Group, type Node } from './model'

const props = withDefaults(defineProps<{
  group: Group
  depth?: number
  providers: { id: string; channelCount: number }[]
  channelOptions: { value: string; label: string; hint?: string }[]
  channelLabel: (id: string) => string
}>(), { depth: 0 })
const emit = defineEmits<{ remove: [] }>()

const MODES = [
  { value: 'all' as const, label: '全部满足' },
  { value: 'any' as const, label: '任一满足' },
]
const MAX_DEPTH = 3

// Stable row keys, so removing a row never hands its half-typed input to the next one.
const ids = new WeakMap<object, number>()
let nextId = 0
function keyOf(item: object): number {
  let id = ids.get(item)
  if (id === undefined) {
    id = ++nextId
    ids.set(item, id)
  }
  return id
}

function addCond(): void {
  props.group.items.push(newCond())
}

function addGroup(): void {
  props.group.items.push(newGroup(props.group.mode === 'all' ? 'any' : 'all', [newCond('message')]))
}

function removeAt(i: number): void {
  props.group.items.splice(i, 1)
  if (!props.group.items.length && props.depth > 0) emit('remove')
}

function groupCount(item: Node): number {
  return item.kind === 'group' ? countConds(item) : 0
}
</script>

<template>
  <div class="grp" :class="[`d${depth}`, group.mode]">
    <div class="g-head">
      <span class="g-lead">{{ depth === 0 ? '满足以下' : '这一组' }}</span>
      <Segmented v-model="group.mode" :options="MODES" size="sm" />
      <span class="g-lead">条件</span>
      <button v-if="depth > 0" type="button" class="g-del" title="删除这一组" aria-label="删除这一组条件" @click="emit('remove')"><Trash2 aria-hidden="true" /></button>
    </div>
    <div class="items">
      <template v-for="(item, i) in group.items" :key="keyOf(item)">
        <div v-if="i > 0" class="joiner" aria-hidden="true"><span>{{ group.mode === 'all' ? '且' : '或' }}</span></div>
        <div v-if="item.kind === 'group'" class="nested-wrap">
          <Disclosure
            :title="item.mode === 'all' ? '条件组 · 全部满足' : '条件组 · 任一满足'"
            :summary="`${groupCount(item)} 个条件`"
            class="nested-disclosure"
            :default-open="true"
          >
            <ConditionGroup
              :group="item"
              :depth="depth + 1"
              :providers="providers"
              :channel-options="channelOptions"
              :channel-label="channelLabel"
              @remove="removeAt(i)"
            />
          </Disclosure>
        </div>
        <ConditionRow
          v-else
          :cond="item"
          :providers="providers"
          :channel-options="channelOptions"
          :channel-label="channelLabel"
          :removable="depth > 0 || group.items.length > 1"
          @remove="removeAt(i)"
        />
      </template>
    </div>
    <div class="g-foot">
      <button type="button" class="add" aria-label="添加条件" @click="addCond"><Plus aria-hidden="true" /> 添加条件</button>
      <button v-if="depth < MAX_DEPTH - 1" type="button" class="add" :aria-label="`添加${group.mode === 'all' ? '或' : '且'}条件组`" @click="addGroup">
        <Brackets aria-hidden="true" /> 添加{{ group.mode === 'all' ? '「或」' : '「且」' }}条件组
      </button>
    </div>
  </div>
</template>

<style scoped>
.grp {
  display: flex;
  flex-direction: column;
  gap: 8px;
  min-width: 0;
}
.grp.d1,
.grp.d2 {
  padding: 10px 12px 10px 14px;
  border-radius: 11px;
  border: 0.5px dashed var(--border-strong, var(--border));
  background: color-mix(in srgb, var(--accent) 4%, transparent);
}
.grp.d2 {
  background: color-mix(in srgb, var(--accent-soft) 28%, transparent);
}
.g-head {
  display: flex;
  align-items: center;
  gap: 6px;
  font-size: 12.5px;
  color: var(--text-2);
}
.g-lead {
  white-space: nowrap;
}
.g-del {
  margin-left: auto;
  display: grid;
  place-items: center;
  width: 26px;
  height: 26px;
  border-radius: 7px;
  color: var(--text-3);
  cursor: pointer;
}
.g-del:hover {
  background: var(--fill-2);
  color: var(--red);
}
.g-del svg {
  width: 13px;
  height: 13px;
}
.items {
  display: flex;
  flex-direction: column;
  gap: 4px;
}
.joiner {
  display: flex;
  align-items: center;
  gap: 8px;
  padding-left: 10px;
  height: 14px;
}
.joiner span {
  font-size: 11px;
  font-weight: 650;
  color: var(--text-3);
  letter-spacing: 0.04em;
}
.grp.any > .items > .joiner span {
  color: var(--accent);
}
.g-foot {
  display: flex;
  gap: 12px;
}
.add {
  display: inline-flex;
  align-items: center;
  gap: 4px;
  font-size: 12px;
  color: var(--accent);
  cursor: pointer;
}
.add svg {
  width: 13px;
  height: 13px;
}
.items { position: relative; padding-left: 12px; }
.items::before { content: ''; position: absolute; left: 3px; top: 12px; bottom: 12px; width: 1px; border-radius: 999px; background: linear-gradient(180deg, color-mix(in srgb, var(--accent) 72%, transparent), var(--accent-line), color-mix(in srgb, var(--teal) 62%, transparent)); opacity: .7; }
.items > .cond, .items > .grp, .items > .nested-wrap { position: relative; }
.items > .cond::before, .items > .grp::before, .items > .nested-wrap::before { content: ''; position: absolute; left: -9px; top: 16px; width: 9px; height: 1px; background: var(--accent-line); }
.joiner { position: relative; z-index: 1; height: 20px; padding-left: 0; }
.joiner::before { content: ''; position: absolute; left: -9px; right: 0; top: 50%; height: 1px; background: var(--accent-line); }
.joiner span { position: relative; z-index: 1; min-width: 25px; padding: 2px 7px; border: 0.5px solid var(--accent-line); border-radius: 999px; background: var(--glass-bg, var(--surface-raised)); color: var(--accent); text-align: center; box-shadow: 0 2px 8px var(--accent-glow, color-mix(in srgb, var(--accent) 12%, transparent)); }
.grp.any > .items > .joiner span { color: var(--accent); border-color: var(--accent-line); }
:root[data-theme='dark'] .grp.d1,
:root[data-theme='dark'] .grp.d2 {
  border-color: color-mix(in srgb, var(--accent) 42%, var(--hairline));
  background: color-mix(in srgb, var(--accent) 10%, var(--surface-raised));
}
:root[data-theme='dark'] .grp.d2 {
  border-color: color-mix(in srgb, var(--accent-line) 80%, var(--hairline));
  background: color-mix(in srgb, var(--accent-soft) 38%, var(--surface-raised));
}
:root[data-theme='dark'] .joiner::before {
  background: color-mix(in srgb, var(--accent-line) 88%, var(--hairline));
}
:root[data-theme='dark'] .joiner span {
  background: color-mix(in srgb, var(--surface-raised) 86%, var(--accent-soft) 14%);
  border-color: color-mix(in srgb, var(--accent-line) 92%, var(--hairline));
  box-shadow: 0 3px 10px rgb(0 0 0 / 22%);
}
@media (max-width: 560px) {
  .g-head { flex-wrap: wrap; }
  .g-head :deep(.segmented) { max-width: 100%; }
  .g-foot { flex-wrap: wrap; gap: 8px 12px; }
}
</style>
