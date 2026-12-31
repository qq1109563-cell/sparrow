<script setup lang="ts">
import { nextTick, ref } from 'vue'
import type { Schemas } from '@/api/client'
import { useResource } from '@/composables/useResource'
import { errorTitle } from '@/utils/errors'
import { humanSeconds } from '@/utils/format'
import SettingsSection from '@/components/ui/SettingsSection.vue'
import Field from '@/components/ui/Field.vue'
import NumberInput from '@/components/ui/NumberInput.vue'
import NumberList from '@/components/ui/NumberList.vue'
import Disclosure from '@/components/ui/Disclosure.vue'
import Btn from '@/components/ui/Btn.vue'

type Cooldown = Schemas['ErrorCooldownSettingsData']
const res = useResource<Cooldown>('/settings/error-cooldown')
const { draft, dirty, saving, loading, error } = res
const target = ref<HTMLElement | null>(null)
const advancedWrap = ref<HTMLElement | null>(null)
const advancedOpen = ref(false)
const bad = ref(false)
const advancedBad = ref(false)
const inputVersion = ref(0)

function caption(v: number, i: number): string {
  if (v === 0) return i === (draft.value?.errorWindows.length ?? 0) - 1 ? '永久冷却，需手动解除' : '永久冷却'
  return `冷却 ${humanSeconds(v * 60)}`
}
function setNum<K extends 'oauthGraceCount' | 'ladderMinIntervalSeconds' | 'permanentMinAgeSeconds'>(key: K, v: number | null): void {
  if (draft.value && v !== null) draft.value[key] = v
}
function restoreRecommended(): void {
  if (!draft.value || saving.value) return
  draft.value.errorWindows = [1, 3, 5, 10, 15, 0]
  draft.value.oauthGraceCount = 3
  draft.value.ladderMinIntervalSeconds = 30
  draft.value.permanentMinAgeSeconds = 300
  inputVersion.value += 1
}
async function validate(): Promise<void> {
  await nextTick()
  bad.value = Boolean(target.value?.querySelector('.ctl.invalid'))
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
</script>

<template>
  <div ref="target" :inert="saving" @input="validate" @click="validate">
    <SettingsSection
      title="异常渠道自动保护"
      description="连续失败时自动暂停，恢复正常后重新使用。可在网页控制台查看暂停中的渠道。"
      :dirty="dirty || bad"
      :saving="saving"
      :loading="loading && !draft"
      :error="error ? errorTitle(error) : ''"
      @save="save"
      @reset="reset"
    >
      <template v-if="draft">
        <div class="recommendation">
          <span>大多数用户无需调整，建议保持推荐默认</span>
          <Btn size="sm" variant="ghost" :disabled="saving" @click="restoreRecommended">恢复推荐默认</Btn>
        </div>
        <p v-if="draft.errorWindows.includes(0)" class="strategy-note">永久冷却需手动解除。其他渠道仍可正常使用。</p>
        <div ref="advancedWrap">
          <Disclosure v-model:open="advancedOpen" title="高级保护规则" :summary="advancedBad ? '保护规则有误，请修正后保存' : '设置暂停时长和允许连续失败的次数'" :default-open="false">
            <Field label="冷却阶梯（分钟）" hint="第 N 次连续失败后暂停的分钟数，至少一项；填 0 表示永久冷却，需手动解除（通常放在最后一项）。默认 1, 3, 5, 10, 15, 0。">
              <NumberList
                :key="`ladder-${inputVersion}`"
                v-model="draft.errorWindows"
                :min="0"
                integer
                unit="分钟"
                :min-items="1"
                :max-items="12"
                :default-value="5"
                :item-label="(i) => i === 0 ? '首次冷却' : `第 ${i + 1} 次`"
                :caption="caption"
              />
            </Field>
            <Field label="OAuth 宽容次数" hint="OAuth 账号前几次失败只计数、不冷却，避免偶发故障让整个账号的模型都不可用；0 表示第一次失败就冷却（0–100）。默认 3。" inline>
              <NumberInput :key="`grace-${inputVersion}`" :model-value="draft.oauthGraceCount" :min="0" :max="100" integer unit="次" @update:model-value="setNum('oauthGraceCount', $event)" />
            </Field>
            <Field label="升级最小间隔" hint="两次升级冷却档位之间至少间隔多久，期间的失败只计数，防止客户端快速重试把渠道打进永久冷却；0 关闭（0–3600 秒）。默认 30 秒。" inline>
              <NumberInput :key="`interval-${inputVersion}`" :model-value="draft.ladderMinIntervalSeconds" :min="0" :max="3600" integer unit="秒" @update:model-value="setNum('ladderMinIntervalSeconds', $event)" />
            </Field>
            <Field label="永久冷却门槛" hint="从第一次失败起持续不足这么久时，即使到了最后一档也不进入永久冷却，而是停在倒数第二档；0 关闭（0–86400 秒）。默认 300 秒。" inline>
              <NumberInput :key="`perm-${inputVersion}`" :model-value="draft.permanentMinAgeSeconds" :min="0" :max="86400" integer unit="秒" @update:model-value="setNum('permanentMinAgeSeconds', $event)" />
            </Field>
          </Disclosure>
        </div>
      </template>
    </SettingsSection>
  </div>
</template>

<style scoped>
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
:deep(.field.inline) {
  min-height: 52px;
  padding-block: 11px;
}
@media (max-width: 560px) {
  :deep(.field.inline .control) {
    flex: 0 1 140px;
    max-width: 140px;
  }
}
</style>
