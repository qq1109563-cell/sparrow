<script setup lang="ts">
import { computed, nextTick, ref, watch } from 'vue'
import { useResource } from '@/composables/useResource'
import { errorTitle } from '@/utils/errors'
import { humanSeconds } from '@/utils/format'
import SettingsSection from '@/components/ui/SettingsSection.vue'
import Disclosure from '@/components/ui/Disclosure.vue'
import Field from '@/components/ui/Field.vue'
import NumberInput from '@/components/ui/NumberInput.vue'
import Switch from '@/components/ui/Switch.vue'
import Segmented from '@/components/ui/Segmented.vue'
import Btn from '@/components/ui/Btn.vue'
import { confirmAction } from '@/stores/dialogs'
import { RECOMMENDED, type FieldDef } from './fields'

// A flat settings resource rendered from field descriptors (GET + sparse PATCH with If-Match).
const props = withDefaults(defineProps<{
  path: string
  title: string
  description?: string
  groupSearchText?: string
  fields: FieldDef[]
  filterQuery?: string
  showAllFields?: boolean
}>(), {
  showAllFields: false,
})

type Flat = Record<string, unknown> & { revision?: string }
const res = useResource<Flat>(props.path)
const { draft, dirty, saving, loading, error } = res
const advancedOpen = ref(false)
const target = ref<HTMLElement | null>(null)
const advancedWrap = ref<HTMLElement | null>(null)
const bad = ref(false)
const advancedBad = ref(false)
const inputVersion = ref(0)
const query = computed(() => props.filterQuery?.trim().toLocaleLowerCase() || '')
const terms = computed(() => query.value.split(/\s+/).filter(Boolean))
const regularFields = computed(() => props.fields.filter(f => !f.advanced))
const advancedFields = computed(() => props.fields.filter(f => f.advanced))
const groupHaystack = computed(() => [props.title, props.description, props.groupSearchText].filter(Boolean).join(' ').toLocaleLowerCase())
const groupMatchesQuery = computed(() => !terms.value.length || terms.value.every(term => groupHaystack.value.includes(term)))
const matchesQuery = (f: FieldDef): boolean => {
  if (!terms.value.length || groupMatchesQuery.value) return true
  const haystack = `${f.label} ${f.hint} ${f.key}`.toLocaleLowerCase()
  return terms.value.every(term => haystack.includes(term))
}
const visibleRegularFields = computed(() => regularFields.value.filter(matchesQuery))
const visibleAdvancedFields = computed(() => advancedFields.value.filter(matchesQuery))
// Search reveals advanced matches once, then the user can freely collapse them again.
const searchOpen = ref(false)
watch(query, value => { searchOpen.value = Boolean(value && visibleAdvancedFields.value.length) }, { immediate: true })
const autoOpenAdvanced = computed(() => advancedOpen.value || advancedBad.value || searchOpen.value)
const advancedSummary = computed(() => {
  if (advancedBad.value) return '高级参数存在校验错误，请修正后保存'
  return props.path === '/settings/timeouts' ? '已设置合理等待时间，通常无需调整' : '通常无需调整'
})
const recommended = computed(() => RECOMMENDED[props.path])
async function restoreRecommended(): Promise<void> {
  const values = recommended.value
  if (!values || saving.value || !res.data.value?.revision) return
  const ok = await confirmAction({
    title: '恢复「' + props.title + '」的推荐默认值？',
    detail: '将替换本组所有设置，包括未保存的修改，并立即生效。其他设置保持不变。',
    confirmText: '恢复并保存',
  })
  if (!ok || !draft.value || saving.value) return
  Object.assign(draft.value, values)
  inputVersion.value++
  await save()
}

function setAdvancedOpen(value: boolean): void {
  searchOpen.value = false
  advancedOpen.value = value
}

async function validate(): Promise<void> {
  await nextTick()
  const invalid = target.value?.querySelector('.ctl.invalid')
  bad.value = Boolean(invalid)
  advancedBad.value = Boolean(advancedWrap.value?.querySelector('.ctl.invalid'))
}

function reset(): void {
  res.reset()
  bad.value = false
  advancedBad.value = false
  inputVersion.value += 1
}

async function save(): Promise<void> {
  await validate()
  if (bad.value) {
    if (advancedBad.value) advancedOpen.value = true
    await nextTick()
    const input = target.value?.querySelector<HTMLInputElement>('.ctl.invalid input')
    input?.scrollIntoView({ block: 'center' })
    input?.focus({ preventScroll: true })
    return
  }
  if (await res.save()) {
    bad.value = false
    advancedBad.value = false
    inputVersion.value += 1
  }
}

function num(key: string): number | null {
  const v = draft.value?.[key]
  return typeof v === 'number' ? v : null
}
function setVal(key: string, v: unknown): void {
  if (draft.value && v !== null && v !== undefined) draft.value[key] = v
}
function human(f: FieldDef): string {
  const v = num(f.key)
  if (v === null) return ''
  if (f.zeroText && v === 0) return f.zeroText
  if (f.humanize === 'seconds' && v >= 60) return `约 ${humanSeconds(v)}`
  if (f.humanize === 'minutes' && v >= 60) return `约 ${humanSeconds(v * 60)}`
  return ''
}

defineExpose({ reload: res.load })
</script>

<template>
  <div ref="target" :inert="saving" @input="validate" @click="validate">
    <SettingsSection
      :title="title"
      :description="description"
      :dirty="dirty || bad"
      :saving="saving"
      :loading="loading && !draft"
      :error="error ? errorTitle(error) : ''"
      @save="save"
      @reset="reset"
    >
      <template v-if="$slots.actions" #actions><slot name="actions" /></template>
      <template v-if="draft">
        <div v-if="recommended" class="recommendation">
          <span>大多数用户无需调整，建议保持推荐默认</span>
          <Btn size="sm" variant="ghost" :disabled="saving || !res.data.value?.revision" @click="restoreRecommended">恢复推荐默认</Btn>
        </div>
        <Field v-for="f in showAllFields ? [...visibleRegularFields, ...visibleAdvancedFields] : visibleRegularFields" :key="f.key" :label="f.label" :hint="f.hint" inline>
          <div v-if="f.type === 'bool'" class="control-note">
            <Switch :model-value="Boolean(draft[f.key])" :label="f.label" @update:model-value="setVal(f.key, $event)" />
            <span v-if="f.defaultLabel" class="default-label">{{ f.defaultLabel }}</span>
          </div>
          <div v-else-if="f.type === 'select'" class="control-note">
            <Segmented
              :model-value="String(draft[f.key])"
              :options="f.options || []"
              size="sm"
              @update:model-value="setVal(f.key, $event)"
            />
            <span v-if="f.defaultLabel" class="default-label">{{ f.defaultLabel }}</span>
          </div>
          <div v-else class="numwrap">
            <span v-if="human(f)" class="human">{{ human(f) }}</span>
            <NumberInput
              :key="`${f.key}-${inputVersion}`"
              :aria-label="f.label" :model-value="num(f.key)"
              :min="f.min"
              :max="f.max"
              :integer="f.type === 'int'"
              :unit="f.unit"
              @update:model-value="setVal(f.key, $event)"
            />
            <span v-if="f.defaultLabel" class="default-label">{{ f.defaultLabel }}</span>
          </div>
        </Field>
        <div v-if="!showAllFields && visibleAdvancedFields.length" ref="advancedWrap">
          <Disclosure
            title="高级参数"
            :count="advancedFields.length"
            :summary="advancedSummary"
            :open="autoOpenAdvanced"
            @update:open="setAdvancedOpen"
          >
            <Field v-for="f in visibleAdvancedFields" :key="f.key" :label="f.label" :hint="f.hint" inline>
              <div v-if="f.type === 'bool'" class="control-note">
                <Switch :model-value="Boolean(draft[f.key])" :label="f.label" @update:model-value="setVal(f.key, $event)" />
                <span v-if="f.defaultLabel" class="default-label">{{ f.defaultLabel }}</span>
              </div>
              <div v-else-if="f.type === 'select'" class="control-note">
                <Segmented
                  :model-value="String(draft[f.key])"
                  :options="f.options || []"
                  size="sm"
                  @update:model-value="setVal(f.key, $event)"
                />
                <span v-if="f.defaultLabel" class="default-label">{{ f.defaultLabel }}</span>
              </div>
              <div v-else class="numwrap">
                <span v-if="human(f)" class="human">{{ human(f) }}</span>
                <NumberInput
                  :key="`${f.key}-${inputVersion}`"
                  :aria-label="f.label" :model-value="num(f.key)"
                  :min="f.min"
                  :max="f.max"
                  :integer="f.type === 'int'"
                  :unit="f.unit"
                  @update:model-value="setVal(f.key, $event)"
                />
                <span v-if="f.defaultLabel" class="default-label">{{ f.defaultLabel }}</span>
              </div>
            </Field>
          </Disclosure>
        </div>
        <slot :draft="draft" />
      </template>
    </SettingsSection>
  </div>
</template>

<style scoped>
.recommendation { display:flex; flex-wrap:wrap; align-items:center; justify-content:space-between; gap:6px 12px; margin-block:6px 10px; padding:9px 12px; border:1px solid var(--accent-line); border-radius:14px; background:color-mix(in srgb,var(--accent-soft) 72%,transparent); color:var(--text-2); font-size:13px; line-height:1.5; }
.numwrap {
  display: flex;
  align-items: center;
  flex-wrap: wrap;
  justify-content: flex-end;
  gap: 4px 10px;
  min-width: 0;
}
.control-note {
  display: flex;
  align-items: center;
  justify-content: flex-end;
  flex-wrap: wrap;
  gap: 4px 10px;
  min-width: 0;
}
.human {
  font-size: 11.5px;
  color: var(--text-3);
  white-space: nowrap;
}
.default-label {
  color: var(--text-3);
  font-size: 11px;
  line-height: 1.35;
  white-space: nowrap;
}
@media (max-width: 560px) {
  :deep(.field.inline) { gap: 8px 12px; }
  :deep(.field.inline .control) { flex: 0 1 150px; max-width: 150px; }
  .numwrap { width: 100%; gap: 3px 8px; }
  .control-note { width: 100%; gap: 3px 8px; }
  .human { overflow: hidden; text-overflow: ellipsis; }
  .numwrap :deep(.ctl) { width: min(140px, 100%) !important; max-width: 140px; }
}
</style>
