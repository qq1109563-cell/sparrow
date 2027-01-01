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
import Btn from '@/components/ui/Btn.vue'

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

const strategies = [
  { label: '稳妥默认', enabled: true, maxExtraAttempts: 2, backoffSeconds: [0.75, 1.75], hint: '先给当前渠道一点恢复时间，仍然失败再切换。' },
  { label: '快速切渠道', enabled: true, maxExtraAttempts: 1, backoffSeconds: [0], hint: '短暂重试后尽快换到下一条可用渠道。' },
  { label: '关闭原渠道重试', enabled: false, hint: '遇到临时错误直接换渠道。授权和请求修复仍按下方规则执行。' },
]
const strategy = computed(() => {
  const value = draft.value?.transient
  if (!value || bad.value) return undefined
  return strategies.find(item => item.enabled === value.enabled && (!item.enabled || (
    value.maxExtraAttempts === item.maxExtraAttempts &&
    JSON.stringify(value.backoffSeconds) === JSON.stringify(item.backoffSeconds) &&
    ERRORS.every(({ key }) => value.errors[key])
  )))
})
function chooseStrategy(item: typeof strategies[number]): void {
  const value = draft.value?.transient
  if (!value || saving.value) return
  value.enabled = item.enabled
  if (item.enabled && item.backoffSeconds && item.maxExtraAttempts) {
    value.maxExtraAttempts = item.maxExtraAttempts
    value.backoffSeconds = [...item.backoffSeconds]
    for (const { key } of ERRORS) value.errors[key] = true
    inputVersion.value++
  }
}
function restoreRecommended(): void {
  chooseStrategy(strategies[0])
  const value = draft.value
  if (!value || saving.value) return
  for (const { key } of RECOVERY) value.recovery[key] = true
  inputVersion.value++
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
      title="请求失败自动处理"
      description="系统已按默认策略自动处理偶发失败，通常无需调整"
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
        <div class="choices retry-choices" role="group" aria-label="原渠道重试策略">
          <button v-for="item in strategies" :key="item.label" type="button" :aria-pressed="strategy === item" @click="chooseStrategy(item)">
            {{ item.label }}
          </button>
        </div>
        <p class="strategy-note">{{ strategy?.hint ?? '正在使用自定义规则。' }} 仅在收到首段内容前切换渠道。</p>
        <div ref="advancedWrap">
          <Disclosure v-model:open="advancedOpen" title="高级重试细则" :summary="advancedBad ? '重试参数有误，请修正后保存' : '调整重试次数、等待时间和自动修复方式'" :default-open="false">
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
            <Field label="重试等待阶梯（秒）" hint="第一项是基础延迟，其余为后续重试前等待的秒数（1–5 项，每项 0–60 秒），实际另加 0–0.25 秒随机抖动；项数不足时沿用最后一项。">
              <NumberList
                :key="`backoff-${inputVersion}`"
                v-model="draft.transient.backoffSeconds"
                :min="0"
                :max="60"
                unit="秒"
                :min-items="1"
                :max-items="5"
                :default-value="1"
                :item-label="(i) => i === 0 ? '基础延迟' : `第 ${i + 1} 次`"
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
@media (prefers-reduced-transparency: reduce) {
  .group { background: var(--surface-solid); box-shadow: none; }
}
</style>
