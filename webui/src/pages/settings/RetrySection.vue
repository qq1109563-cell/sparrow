<script setup lang="ts">
import { computed, nextTick, ref } from 'vue'
import type { Schemas } from '@/api/client'
import { useResource } from '@/composables/useResource'
import { errorTitle } from '@/utils/errors'
import SettingsSection from '@/components/ui/SettingsSection.vue'
import Field from '@/components/ui/Field.vue'
import NumberInput from '@/components/ui/NumberInput.vue'
import Switch from '@/components/ui/Switch.vue'
import NumberList from '@/components/ui/NumberList.vue'
import Disclosure from '@/components/ui/Disclosure.vue'

type Retry = Schemas['RetrySettingsData']
type ErrKey = keyof Retry['transient']['errors']
type RecKey = keyof Retry['recovery']

const res = useResource<Retry>('/settings/retry')
const { draft, dirty, saving, loading, error } = res
const target = ref<HTMLElement | null>(null)
const advancedWrap = ref<HTMLElement | null>(null)
const advancedOpen = ref(false)
const bad = ref(false)
const advancedBad = ref(false)
const inputVersion = ref(0)

const ERRORS: { key: ErrKey; label: string; hint: string }[] = [
  { key: 'openaiServerOverloaded', label: 'OpenAI 服务过载', hint: 'OpenAI 返回“服务器繁忙/过载”时加试。' },
  { key: 'openaiServerError', label: 'OpenAI 服务端错误', hint: 'OpenAI 返回内部服务错误时加试。' },
  { key: 'claudeOverloaded', label: 'Claude 过载', hint: 'Claude 返回过载（HTTP 529）时加试。' },
  { key: 'xaiUnavailable', label: 'xAI 暂不可用', hint: 'xAI 返回服务暂不可用（HTTP 503）时加试。' },
]
const RECOVERY: { key: RecKey; label: string; hint: string }[] = [
  { key: 'oauthRefresh', label: 'OAuth 授权失效自动刷新', hint: '账号返回 401/403 时，刷新授权后在原账号再试 1 次；仍失败则换下一个渠道。' },
  { key: 'invalidEncryptedContent', label: '修复失效的加密上下文', hint: '请求中的加密推理内容已失效时，移除后整体再试 1 次。' },
  { key: 'claudeContext1mFallback', label: 'Claude 1M 上下文回退', hint: '账号没有 1M 上下文权限时，当前渠道改用普通上下文再试 1 次。' },
]

const advancedSummary = computed(() => {
  const value = draft.value
  if (!value) return ''
  const enabledErrors = ERRORS.filter((item) => value.transient.errors[item.key]).length
  const enabledRecovery = RECOVERY.filter((item) => value.recovery[item.key]).length
  return `${enabledErrors}/${ERRORS.length} 类错误 · ${enabledRecovery}/${RECOVERY.length} 项修复 · ${value.transient.backoffSeconds.length} 段退避`
})

function setBaseBackoff(value: number | null): void {
  if (draft.value && value !== null) {
    draft.value.transient.backoffSeconds = [value, ...draft.value.transient.backoffSeconds.slice(1)]
  }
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
  <div ref="target" @input="validate" @click="validate">
  <SettingsSection
    title="重试"
    description="只在客户端收到第一段内容之前生效：当前渠道失败后会按调度顺序尝试其他渠道，所有候选都失败才返回错误。下面的设置决定遇到临时错误时是否先在原渠道再试几次。"
    :dirty="dirty || bad"
    :saving="saving"
    :loading="loading && !draft"
    :error="error ? errorTitle(error) : ''"
    @save="save"
    @reset="reset"
  >
    <template v-if="draft">
      <Field label="总重试开关" hint="遇到上游临时错误时，先在同一渠道再试几次，再换下一个渠道。关闭后直接换渠道。" inline>
        <Switch v-model="draft.transient.enabled" label="总重试开关" />
      </Field>
      <Field label="最大重试次数" hint="整个请求共享的加试机会（1–5 次），不会按渠道数量倍增；排队等待不计入。" inline>
        <NumberInput
          :key="`attempts-${inputVersion}`"
          :model-value="draft.transient.maxExtraAttempts"
          :min="1"
          :max="5"
          integer
          unit="次"
          @update:model-value="$event !== null && (draft!.transient.maxExtraAttempts = $event)"
        />
      </Field>
      <Field label="基础延迟" hint="第一次加试前等待的秒数。完整退避阶梯可在高级重试细则中编辑。" inline>
        <NumberInput
          :key="`backoff0-${inputVersion}`"
          :model-value="draft.transient.backoffSeconds[0] ?? 0"
          :min="0"
          :max="60"
          unit="秒"
          @update:model-value="setBaseBackoff"
        />
      </Field>

      <div ref="advancedWrap">
      <Disclosure v-model:open="advancedOpen" title="高级重试细则" :summary="advancedBad ? '高级重试参数存在校验错误，请修正后保存' : advancedSummary" :count="ERRORS.length + RECOVERY.length + 1" :default-open="false">
        <Field label="退避延迟阶梯（秒）" hint="第 N 次加试前等待的秒数（1–5 项，每项 0–60 秒），实际另加 0–0.25 秒随机抖动；项数不足时沿用最后一项。">
        <NumberList
          :key="`backoff-${inputVersion}`"
          v-model="draft.transient.backoffSeconds"
          :min="0"
          :max="60"
          unit="秒"
          :min-items="1"
          :max-items="5"
          :default-value="1"
          :item-label="(i) => `第 ${i + 1} 次`"
        />
      </Field>

      <p class="group">哪些错误会触发加试</p>
      <Field v-for="e in ERRORS" :key="e.key" :label="e.label" :hint="e.hint" inline>
        <Switch v-model="draft.transient.errors[e.key]" :label="e.label" />
      </Field>

      <p class="group">授权与请求修复（每类最多 1 次，独立计数）</p>
      <Field v-for="r in RECOVERY" :key="r.key" :label="r.label" :hint="r.hint" inline>
        <Switch v-model="draft.recovery[r.key]" :label="r.label" />
      </Field>
      </Disclosure>
      </div>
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
@media (prefers-reduced-transparency: reduce) {
  .group { background: var(--surface-solid); box-shadow: none; }
}
</style>
