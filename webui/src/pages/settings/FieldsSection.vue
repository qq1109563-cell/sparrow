<script setup lang="ts">
import { computed, nextTick, ref } from 'vue'
import { useResource } from '@/composables/useResource'
import { errorTitle } from '@/utils/errors'
import { humanSeconds } from '@/utils/format'
import SettingsSection from '@/components/ui/SettingsSection.vue'
import Disclosure from '@/components/ui/Disclosure.vue'
import Field from '@/components/ui/Field.vue'
import NumberInput from '@/components/ui/NumberInput.vue'
import Switch from '@/components/ui/Switch.vue'
import Segmented from '@/components/ui/Segmented.vue'
import type { FieldDef } from './fields'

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
const autoOpenAdvanced = computed(() => advancedOpen.value || advancedBad.value || Boolean(query.value && visibleAdvancedFields.value.length))
const advancedSummary = computed(() => advancedBad.value ? '高级参数存在校验错误，请修正后保存' : '一般保持默认即可，按需微调')

function setAdvancedOpen(value: boolean): void {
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
  <div ref="target" @input="validate" @click="validate">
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
      <template v-if="showAllFields || !regularFields.length">
        <Field v-for="f in [...visibleRegularFields, ...visibleAdvancedFields]" :key="f.key" :label="f.label" :hint="f.hint" inline>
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
              :model-value="num(f.key)"
              :min="f.min"
              :max="f.max"
              :integer="f.type === 'int'"
              :unit="f.unit"
              @update:model-value="setVal(f.key, $event)"
            />
            <span v-if="f.defaultLabel" class="default-label">{{ f.defaultLabel }}</span>
          </div>
        </Field>
      </template>
      <template v-else>
        <Field v-for="f in visibleRegularFields" :key="f.key" :label="f.label" :hint="f.hint" inline>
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
              :model-value="num(f.key)"
              :min="f.min"
              :max="f.max"
              :integer="f.type === 'int'"
              :unit="f.unit"
              @update:model-value="setVal(f.key, $event)"
            />
            <span v-if="f.defaultLabel" class="default-label">{{ f.defaultLabel }}</span>
          </div>
        </Field>
        <div v-if="visibleAdvancedFields.length" ref="advancedWrap">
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
                  :model-value="num(f.key)"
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
      </template>
      <slot :draft="draft" />
    </template>
  </SettingsSection>
  </div>
</template>

<style scoped>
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
