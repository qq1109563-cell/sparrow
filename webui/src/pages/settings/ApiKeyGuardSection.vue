<script setup lang="ts">
import { computed, nextTick, onBeforeUnmount, ref } from 'vue'
import { ArrowUpRight } from '@lucide/vue'
import type { Schemas } from '@/api/client'
import { useResource } from '@/composables/useResource'
import { errorTitle } from '@/utils/errors'
import { humanSeconds } from '@/utils/format'
import { goPage } from '@/links'
import { dismissToast, toasts } from '@/stores/ui'
import SettingsSection from '@/components/ui/SettingsSection.vue'
import Field from '@/components/ui/Field.vue'
import NumberInput from '@/components/ui/NumberInput.vue'
import NumberList from '@/components/ui/NumberList.vue'
import Disclosure from '@/components/ui/Disclosure.vue'
import Btn from '@/components/ui/Btn.vue'

type Guard = Schemas['ApiKeyGuardSettingsData']
type NumberKey = Exclude<keyof Guard, 'enabled' | 'stages' | 'revision'>
type Row = { key: NumberKey; label: string; unit: string; min?: number; max: number; hint?: string; error?: string }

const defaults: Omit<Guard, 'revision'> = {
  enabled: true, span: 1, warn: 5, stop: 10, window: 5, hits: 20, percent: 50, stages: [5, 30, 120], reset: 24,
}
const relaxed: typeof defaults = {
  ...defaults, warn: 10, stop: 20, hits: 40, percent: 75, stages: [2, 10, 30],
}
const choices = ['关闭', '标准保护（推荐）', '宽松模式', '自定义'] as const
const keys = Object.keys(defaults) as (keyof typeof defaults)[]
const savedTitle = '异常保护设置已保存'
const res = useResource<Guard>('/settings/api-key-guard', { successText: savedTitle })
const { draft, dirty, saving, loading, error } = res
const target = ref<HTMLElement | null>(null)
const advancedOpen = ref(false)
const bad = ref(false)
const inputVersion = ref(0)
function matches(values: typeof defaults): boolean {
  return keys.every(k => JSON.stringify(draft.value?.[k]) === JSON.stringify(values[k]))
}
const choice = computed(() => {
  if (advancedOpen.value) return '自定义'
  if (!draft.value?.enabled) return '关闭'
  if (matches(defaults)) return '标准保护（推荐）'
  if (matches(relaxed)) return '宽松模式'
  return '自定义'
})
function choose(value: typeof choices[number]): void {
  if (!draft.value || saving.value) return
  advancedOpen.value = value === '自定义'
  if (advancedOpen.value) {
    draft.value.enabled = true
    return
  }
  if (value === '关闭') {
    // Keep the saved rules when turning protection off, including custom limits.
    res.reset()
    draft.value.enabled = false
  } else {
    const values = value === '宽松模式' ? relaxed : defaults
    Object.assign(draft.value, values, { stages: [...values.stages] })
  }
  bad.value = false
  inputVersion.value++
}
function restoreRecommended(): void {
  choose('标准保护（推荐）')
}
const warning = computed(() => draft.value && draft.value.warn >= draft.value.stop ? '提醒次数要少于暂停次数。' : '')
const invalidStage = computed(() => draft.value?.stages.findIndex((v, i, a) => i > 0 && v < a[i - 1]) ?? -1)
const stagesError = computed(() => invalidStage.value >= 0 ? '后一次暂停时间不能比前一次短。' : '')
const resetError = computed(() => draft.value && draft.value.reset * 60 <= Math.max(...draft.value.stages) ? '清零间隔要长于最长的一次临时暂停。' : '')
const groups = computed<{ name: string; rows: Row[] }[]>(() => {
  const d = draft.value
  if (!d) return []
  return [
    { name: '连续发错请求', rows: [
      { key: 'span', label: '统计最近多久的请求', unit: '分钟', max: 60, hint: '成功一次，连续错误次数清零。' },
      { key: 'warn', label: '连续错几次提醒管理员', unit: '次', max: 9999, error: warning.value },
      { key: 'stop', label: '连续错几次暂停', unit: '次', min: 2, max: 10000 },
    ] },
    { name: '同一模型反复报同一种错', rows: [
      { key: 'window', label: '统计最近多久的请求', unit: '分钟', max: 1440, hint: '中间有成功请求也继续累计。' },
      { key: 'hits', label: '同一种错出现几次提醒管理员', unit: '次', min: 2, max: 10000 },
      { key: 'percent', label: '错误占比达到多少才暂停', unit: '%', max: 100, hint: `这类错误至少出现 ${d.hits} 次，且占比不低于 ${d.percent}% 才暂停。总数只算这把 Key 在所有模型上成功和发错的请求。` },
    ] },
  ]
})
function duration(minutes: number): string {
  return minutes % 60 === 0 ? humanSeconds(minutes * 60) : `${minutes} 分钟`
}
function setNumber(key: NumberKey, value: number | null): void {
  if (draft.value && value !== null) draft.value[key] = value
}

function dismissSaved(): void {
  const notice = toasts.find(t => t.tone === 'success' && t.title === savedTitle)
  if (notice) dismissToast(notice.id)
}
onBeforeUnmount(dismissSaved)

// NumberInput keeps invalid text locally and emits only valid values. Include that
// text in the unsaved state and never submit the previous value in its place.
async function validate(): Promise<void> {
  dismissSaved()
  await nextTick()
  const invalid = target.value?.querySelector('.ctl.invalid')
  bad.value = !!invalid
  if (!invalid) return
  await nextTick()
  const bar = target.value?.querySelector('.foot')
  const hint = invalid.nextElementSibling
  if (bar && hint && hint.getBoundingClientRect().bottom > bar.getBoundingClientRect().top) {
    invalid.scrollIntoView({ block: 'center' })
  }
}
function restore(): void {
  res.reset()
  advancedOpen.value = false
  bad.value = false
  inputVersion.value++
}
async function save(): Promise<void> {
  await validate()
  if (bad.value || warning.value || stagesError.value || resetError.value) {
    advancedOpen.value = true
    await nextTick()
    const problem = target.value?.querySelector<HTMLInputElement>('.ctl.invalid input')
      ?? (warning.value ? target.value?.querySelector<HTMLInputElement>('[data-rule=warn] input')
        : stagesError.value ? target.value?.querySelectorAll<HTMLInputElement>('.periods input')[invalidStage.value]
          : target.value?.querySelector<HTMLInputElement>('[data-rule=reset] input'))
    problem?.scrollIntoView({ block: 'center' })
    problem?.focus({ preventScroll: true })
    return
  }
  if (await res.save()) {
    inputVersion.value++
    advancedOpen.value = false
  }
}
</script>

<template>
  <div ref="target" :inert="saving" @input="validate" @click="validate">
    <SettingsSection
      title="API Key 异常保护"
      description="只统计调用方的参数、格式、模型和权限错误。上游故障、限流和取消的请求不计入。"
      :dirty="dirty || bad"
      :saving="saving"
      :loading="loading && !draft"
      :error="error ? errorTitle(error) : ''"
      @reset="restore()"
      @save="save"
    >
      <template #actions>
        <button type="button" class="jump" @click="goPage('/keys')">下游 API Key <ArrowUpRight /></button>
      </template>
      <template v-if="draft">
        <div class="recommendation">
          <span>大多数用户无需调整，建议保持推荐默认</span>
          <Btn size="sm" variant="ghost" :disabled="saving" @click="restoreRecommended">恢复推荐默认</Btn>
        </div>
        <div class="choices guard-choices" role="group" aria-label="异常保护方式">
          <button v-for="item in choices" :key="item" type="button" :aria-pressed="choice === item"
            :aria-expanded="item === '自定义' ? advancedOpen : undefined" @click="choose(item)">{{ item }}</button>
        </div>
        <p v-if="!draft.enabled" class="strategy-note">不再新增限制。已暂停的 Key 按原时间恢复，永久禁用仍需管理员解除。</p>
        <p v-else class="strategy-note">
          {{ choice === '宽松模式' ? '允许更多错误，临时暂停时间更短。' : '反复出错时先提醒，再暂停这把 Key 的所有调用。' }}
          多次触发后会永久禁用，需管理员解除。
        </p>
        <p v-if="choice === '自定义' && !advancedOpen" class="strategy-note">当前使用自定义规则，点击「自定义」查看或修改。</p>
        <Disclosure v-model:open="advancedOpen" title="高级保护规则" :summary="bad ? '保护规则有误，请修正后保存' : '设置提醒、暂停和恢复规则'" :default-open="false">
          <template v-for="group in groups" :key="group.name">
            <p class="group">{{ group.name }}</p>
            <Field v-for="f in group.rows" :key="f.key" inline :label="f.label" :hint="f.hint" :error="f.error" :data-rule="f.key">
              <NumberInput :key="inputVersion" :aria-label="f.label" :model-value="draft[f.key]" integer :min="f.min ?? 1" :max="f.max" :unit="f.unit" @update:model-value="setNumber(f.key, $event)" />
            </Field>
          </template>
          <p class="group">暂停与恢复</p>
          <Field class="periods" label="每次暂停多久" :hint="`解禁后再触发就用下一档。第 ${draft.stages.length + 1} 次永久禁用，需管理员解除。暂停期间重试不会延长时间或升级。`" :error="stagesError">
            <NumberList
              :key="`${inputVersion}-${draft.stages.length}`"
              v-model="draft.stages"
              :min="1"
              :max="43200"
              :min-items="1"
              :max-items="8"
              integer
              unit="分钟"
              :item-label="i => `第 ${i + 1} 次`"
              :caption="v => v >= 60 && v % 60 === 0 ? duration(v) : ''"
            />
          </Field>
          <Field inline data-rule="reset" label="暂停次数清零间隔" :hint="`从上一次暂停开始，满 ${draft.reset} 小时没再触发，下次只停 ${duration(draft.stages[0])}。永久禁用除外。`" :error="resetError">
            <NumberInput :key="inputVersion" :model-value="draft.reset" integer :min="1" :max="8760" unit="小时" @update:model-value="setNumber('reset', $event)" />
          </Field>
        </Disclosure>
      </template>
    </SettingsSection>
  </div>
</template>

<style scoped>
.group {
  margin: 16px 0 0;
  padding: 7px 10px;
  border-radius: 10px;
  font-size: 11.5px;
  font-weight: 600;
  color: var(--text-3);
  border-bottom: 0.5px solid var(--hairline);
  background: color-mix(in srgb, var(--fill-3) 68%, transparent);
  box-shadow: inset 0 1px 0 color-mix(in srgb, white 22%, transparent);
}
.strategy-note {
  margin: 8px 0 12px;
  padding: 9px 12px;
  border: 1px solid var(--accent-line);
  border-radius: 14px;
  background: color-mix(in srgb, var(--accent-soft) 72%, transparent);
  color: var(--text-2);
  font-size: 13px;
  line-height: 1.5;
}
.recommendation {
  display:flex;
  flex-wrap:wrap;
  align-items:center;
  justify-content:space-between;
  gap:6px 12px;
  margin-block:6px 10px;
  padding:9px 12px;
  border:1px solid var(--accent-line);
  border-radius:14px;
  background:color-mix(in srgb,var(--accent-soft) 72%,transparent);
  color:var(--text-2);
  font-size:13px;
  line-height:1.5;
}
.jump {
  display: inline-flex;
  align-items: center;
  gap: 3px;
  min-height: 28px;
  font-size: 12px;
  color: var(--text);
  white-space: nowrap;
}
.jump svg {
  width: 13px;
  height: 13px;
}
.periods {
  min-height: 52px;
  padding: 12px 0;
  border-bottom: 0.5px solid var(--hairline);
}
.periods :deep(.nl) { max-width: 380px; }
@media (max-width: 560px) {
  [data-rule].inline { gap: 8px; }
  [data-rule].inline :deep(.meta) { flex: 1 1 150px; }
  [data-rule].inline :deep(.ctl) { width: min(120px, 100%) !important; max-width: 120px; }
  [data-rule].inline :deep(.control) { flex: 0 1 130px; max-width: 130px; }
}
@media (prefers-reduced-transparency: reduce) {
  .group { background: var(--surface-solid); box-shadow: none; }
}
</style>
