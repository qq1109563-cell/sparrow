<script setup lang="ts">
import { computed } from 'vue'
import Badge from '@/components/ui/Badge.vue'
import Btn from '@/components/ui/Btn.vue'
import { displayStatus, groupSources, sourceReady, type ModelData, type ModelSource } from './shared'

const props = defineProps<{
  model: ModelData
  source?: ModelSource
  searchQuery?: string
  compression?: boolean
  checked: boolean
  selectable: boolean
  selected: boolean
}>()
const emit = defineEmits<{ toggle: []; open: [] }>()

const groups = computed(() => groupSources(props.model))
const live = computed(() => groups.value.filter((g) => g.items.some(sourceReady)).length)
const total = computed(() => groups.value.length)
const status = computed(() => displayStatus(props.model, props.source))
const aliasHit = computed(() => {
  const query = props.searchQuery?.trim().toLowerCase()
  if (!query || props.model.modelId.toLowerCase().includes(query)) return ''
  return (props.model.aliases || []).find((alias) => alias.toLowerCase().includes(query)) || ''
})
</script>

<template>
  <div
    class="row"
    :class="{ selected, checked, off: status.tone === 'neutral' }"
    @click="emit('open')"
  >
    <span class="c-check" @click.stop>
      <input type="checkbox" :checked="checked" :disabled="!selectable" :aria-label="`选择 ${model.modelId}`" @change="emit('toggle')" />
    </span>
    <span class="c-model">
      <span class="id mono" :title="model.modelId">{{ model.modelId }}</span>
      <span v-if="compression || model.visible === false" class="tags">
        <Badge v-if="compression" tone="teal">压缩模型</Badge>
        <Badge v-if="model.visible === false" tone="orange">已隐藏</Badge>
      </span>
      <span v-if="aliasHit" class="tags alias-hit">
        <Badge tone="purple" :title="`搜索命中别名：${aliasHit}`">别名 · {{ aliasHit }}</Badge>
      </span>
    </span>
    <span class="c-state"><Badge :tone="status.tone" :title="status.title" dot>{{ status.label }}</Badge></span>
    <span class="c-src" :title="live + ' 个可用，共 ' + total + ' 个账号或渠道'">
      <span class="src-label">可用来源 </span>{{ live }}/{{ total }}
    </span>
    <Btn class="c-detail" size="sm" :aria-label="'查看 ' + model.modelId + ' 详情'" @click.stop="emit('open')">详情</Btn>
  </div>
</template>

<style scoped>
.row {
  display: grid;
  grid-template-columns: var(--cols);
  grid-template-areas: var(--areas);
  align-items: center;
  column-gap: 12px;
  min-height: 52px;
  margin: 0;
  padding: 6px 12px;
  font-size: 12.5px;
  border: 0;
  border-bottom: 1px solid var(--hairline);
  border-radius: 0;
  background: color-mix(in srgb, var(--surface) 88%, transparent);
  box-shadow: none;
  cursor: pointer;
  transition: background 0.18s var(--ease-out), border-color 0.18s var(--ease-out), box-shadow 0.18s var(--ease-out), transform 0.18s var(--ease-out);
  outline: 0;
}
.row:hover,
.row:focus-within {
  background: color-mix(in srgb, var(--accent) 11%, var(--surface-hover));
  border-color: var(--accent-line);
  box-shadow: inset 0 0 0 1px color-mix(in srgb, var(--accent) 24%, transparent);
}
.row.checked {
  background: color-mix(in srgb, var(--accent) 8%, var(--surface));
  border-bottom-color: color-mix(in srgb, var(--accent) 26%, var(--hairline));
}
.row.selected {
  background: var(--accent-soft);
  border-bottom-color: color-mix(in srgb, var(--accent) 42%, var(--hairline));
  box-shadow: inset 0 0 0 1px color-mix(in srgb, var(--accent) 34%, transparent);
}
.c-check {
  grid-area: check;
  display: flex;
  align-items: center;
  align-self: stretch;
}
.c-check input {
  width: 15px;
  height: 15px;
  accent-color: var(--accent);
  cursor: pointer;
}
.c-check input:disabled {
  cursor: not-allowed;
  opacity: 0.35;
}
.c-model {
  grid-area: model;
  display: flex;
  flex-direction: column;
  gap: 2px;
  min-width: 0;
}
.id {
  font-size: 13px;
  font-weight: 600;
  overflow-wrap: anywhere;
}
.off .id,
.c-src {
  color: var(--text-2);
}
.tags {
  display: flex;
  flex-wrap: wrap;
  gap: 4px;
}
.alias-hit {
  opacity: 0.88;
}
.row :deep(.badge) {
  color: color-mix(in srgb, var(--tone) 32%, var(--text));
}
.c-src {
  grid-area: src;
  font-variant-numeric: tabular-nums;
  overflow-wrap: anywhere;
}
.src-label {
  display: none;
}
.c-state {
  grid-area: state;
}
.c-detail {
  grid-area: detail;
  justify-self: end;
}
@container (max-width: 600px) {
  .row {
    gap: 5px 8px;
    padding: 10px;
  }
  .src-label {
    display: inline;
  }
  .c-src {
    font-size: 12px;
  }
  .c-detail {
    min-height: 32px;
    min-width: 46px;
  }
}
</style>
