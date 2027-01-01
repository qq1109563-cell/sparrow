<script setup lang="ts">
import { computed } from 'vue'
import { Check, ChevronDown, ChevronUp, KeyRound, UsersRound, Waypoints } from '@lucide/vue'
import Btn from '@/components/ui/Btn.vue'
import Card from '@/components/ui/Card.vue'
import { goPage } from '@/links'
import ConnectSnippetPanel from '@/pages/keys/ConnectSnippetPanel.vue'
import { hasApiKey, hasSuccessRequest, hasUpstream, ov } from './data'

defineProps<{ expanded: boolean }>()
defineEmits<{ dismiss: []; 'update:expanded': [value: boolean] }>()

const steps = computed(() => [
  { title: '登录订阅账号 / 添加 API 渠道', done: hasUpstream.value },
  { title: '1 秒新建 API Key', done: hasApiKey.value },
  { title: '复制客户端接入配置并跑通首次请求', done: hasSuccessRequest.value },
])
const completed = computed(() => steps.value.filter(step => step.done).length)
</script>

<template>
  <Card class="onboarding" aria-label="开箱指引">
    <template #header>
      <h3>三步接入 Sparrow</h3>
      <span class="progress num" role="status">已完成 {{ completed }} / 3</span>
    </template>
    <template #actions>
      <Btn size="sm" variant="ghost" aria-label="隐藏开箱指引" @click="$emit('dismiss')">隐藏</Btn>
    </template>
    <div class="track" aria-hidden="true">
      <span v-for="step in steps" :key="step.title" :class="{ done: step.done }" />
    </div>
    <ol>
      <li v-for="(step, index) in steps" :key="step.title" :class="{ done: step.done }">
        <span class="number" aria-hidden="true"><Check v-if="step.done" /><template v-else>{{ index + 1 }}</template></span>
        <span class="step-title">{{ step.title }}</span>
        <span v-if="step.done" class="status">{{ index === 2 ? '已跑通' : '已完成' }}</span>
        <div v-if="index === 0 && !step.done" class="actions">
          <Btn variant="primary" @click="goPage('/oauth')"><UsersRound />登录订阅账号</Btn>
          <Btn variant="secondary" @click="goPage('/channels')"><Waypoints />添加 API 渠道</Btn>
        </div>
        <div v-else-if="index === 1 && !step.done" class="actions">
          <span v-if="ov.apiKeyCount === null" class="unknown">数量未知</span>
          <Btn :variant="hasUpstream && ov.apiKeyCount === 0 ? 'primary' : 'secondary'" @click="goPage('/keys')">
            <KeyRound />{{ ov.apiKeyCount === null ? '查看 API Key' : '新建 API Key' }}
          </Btn>
        </div>
        <div v-else-if="index === 2" class="actions">
          <Btn :variant="step.done ? 'ghost' : 'secondary'" size="sm" :aria-expanded="expanded" @click="$emit('update:expanded', !expanded)">
            {{ expanded ? '收起配置' : '查看配置' }}<ChevronUp v-if="expanded" /><ChevronDown v-else />
          </Btn>
        </div>
      </li>
    </ol>
    <div v-if="expanded" class="config">
      <p>用新建的密钥替换 &lt;YOUR_API_KEY&gt;，然后在客户端发送一条消息。</p>
      <ConnectSnippetPanel :secret="null" :compact="true" />
    </div>
  </Card>
</template>

<style scoped>
.onboarding {
  border-radius: 20px;
}
.onboarding :deep(.card-head) { align-items: center; }
h3 { font-size: 16px; }
.progress, .unknown, .status { color: var(--text-2); font-size: 12px; }
.progress { margin-right: auto; }
.track { display: flex; gap: 5px; margin-bottom: 8px; }
.track span { flex: 1; height: 4px; border-radius: 4px; background: var(--fill-2); }
.track .done { background: var(--green); }
ol { margin: 0; padding: 0; list-style: none; }
li {
  display: flex;
  align-items: center;
  gap: 8px 12px;
  min-height: 48px;
  padding: 7px 0;
  font-weight: 600;
}
li + li { border-top: 1px solid var(--hairline); }
.number {
  display: grid;
  place-items: center;
  flex: 0 0 26px;
  height: 26px;
  border-radius: 50%;
  color: var(--accent);
  background: var(--accent-soft);
}
.done .number { background: color-mix(in srgb, var(--green) 14%, transparent); }
.done .number, .status { color: var(--text-green, var(--green)); }
.number svg { width: 16px; height: 16px; stroke-width: 3; }
.step-title { flex: 1 1 280px; min-width: 220px; overflow-wrap: anywhere; }
.actions { display: flex; align-items: center; justify-content: flex-end; flex: 0 0 292px; flex-wrap: wrap; gap: 8px; }
.actions .btn { min-height: 34px; }
.config p { margin: 6px 0 10px; color: var(--text-2); font-size: 13px; overflow-wrap: anywhere; }
@media (max-width: 720px) {
  .onboarding :deep(.card-head) { padding-block: 12px 0; }
  .onboarding :deep(.card-body) { padding-block: 8px 12px; }
  li { flex-wrap: wrap; column-gap: 8px; min-height: 42px; padding-block: 6px; }
  .step-title { flex: 1 1 calc(100% - 42px); min-width: 0; }
  .actions { flex: 1 0 100%; width: 100%; justify-content: flex-start; padding-left: 34px; }
  .actions .btn { min-height: 38px; }
  .config p { margin-block: 4px 8px; }
  .config :deep(.tabs button) { padding-inline: 3px; }
}
</style>
