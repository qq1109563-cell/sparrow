<script setup lang="ts">
import { computed, onMounted, ref } from 'vue'
import { api, enc, type Schemas } from '@/api/client'
import { channelName } from '@/stores/catalog'
import { integer, percent } from '@/utils/format'
import { errorTitle } from '@/utils/errors'
import { goLogs, openChannel } from '@/links'
import Badge from '@/components/ui/Badge.vue'
import Skeleton from '@/components/ui/Skeleton.vue'
import ProviderIcon from '@/components/ProviderIcon.vue'
import { channelProvider } from '@/utils/providers'
import { periodStart, type Period } from './metrics'

// 显示这个模型的请求实际落到哪些渠道。

const props = defineProps<{ model: string; period: Period }>()
const data = ref<Schemas['ModelStatsData'] | null>(null)
const error = ref('')

onMounted(async () => {
  try {
    data.value = (await api.get<Schemas['ModelStatsData']>(`/stats/models/${enc(props.model)}`, { period: props.period })).data
  } catch (err) {
    error.value = errorTitle(err)
  }
})

const total = computed(() => (data.value?.channels || []).reduce((s, c) => s + c.count, 0))

const PROTO: Record<string, string> = {
  anthropic: 'Anthropic',
  'openai-chat': 'Chat',
  'openai-responses': 'Responses',
  gemini: 'Gemini',
  chat: 'Chat',
  responses: 'Responses',
}
</script>

<template>
  <div class="mc">
    <p class="t">渠道分布</p>
    <p v-if="error" class="faint">{{ error }}</p>
    <div v-else-if="!data" class="skl"><Skeleton h="12px" w="60%" /><Skeleton h="12px" w="40%" /></div>
    <p v-else-if="!data.channels.length" class="faint">没有渠道记录</p>
    <ul v-else aria-label="渠道列表">
      <li v-for="c in data.channels" :key="c.key">
        <span class="provider"><ProviderIcon :provider="channelProvider(c.key)" :size="20" /></span>
        <button type="button" class="ch truncate" :title="c.key" @click="openChannel(c.key)">{{ channelName(c.key) }}</button>
        <span class="badges">
          <Badge v-if="c.type" :tone="c.type === 'oauth' ? 'orange' : 'green'">{{ c.type === 'oauth' ? 'OAuth' : 'API' }}</Badge>
          <Badge v-if="c.upstreamProtocol">{{ PROTO[c.upstreamProtocol] || c.upstreamProtocol }}</Badge>
        </span>
        <span class="spacer" />
        <span class="mono n">{{ integer(c.count) }} 次</span>
        <span class="mono p">{{ percent(c.count, total) }}</span>
        <button type="button" class="lk" @click="goLogs({ model, channel: c.key, from: periodStart(period) })">查看请求</button>
      </li>
    </ul>
  </div>
</template>

<style scoped>
.mc {
  margin: 0 14px 10px 40px;
  padding: 10px 14px 12px;
  border: 1px solid var(--hairline);
  border-radius: 14px;
  background: color-mix(in srgb, var(--fill-3) 78%, transparent);
}
.t {
  font-size: 11px;
  font-weight: 600;
  color: var(--text-3);
  margin-bottom: 4px;
}
ul {
  list-style: none;
  margin: 0;
  padding: 0;
  display: flex;
  flex-direction: column;
  gap: 2px;
}
li {
  display: flex;
  align-items: center;
  gap: 8px;
  min-height: 28px;
  font-size: 12px;
}
.ch {
  text-align: left;
  max-width: 50%;
}
.ch:hover,
.lk:hover {
  color: var(--accent);
}
.spacer {
  flex: 1;
}
.n {
  color: var(--text-2);
}
.p {
  width: 36px;
  text-align: right;
  color: var(--text-3);
}
.lk {
  font-size: 11.5px;
  color: var(--accent);
  white-space: nowrap;
}
.skl {
  display: flex;
  flex-direction: column;
  gap: 6px;
}
@media (max-width: 767px) {
  .mc {
    padding-left: 14px;
  }
  li {
    flex-wrap: wrap;
  }
  .ch {
    max-width: 100%;
  }
}

.mc {
  margin: 0 16px 12px 42px;
  padding: 12px 16px 14px;
  border-color: color-mix(in srgb, var(--rome-primary-solid) 14%, var(--glass-border));
  background: color-mix(in srgb, var(--rome-glass) 58%, var(--fill-3));
  box-shadow: inset 0 1px 0 var(--rome-glass-highlight), 0 10px 22px -24px rgb(74 60 110 / 48%);
}
.provider {
  display: grid;
  place-items: center;
  width: 24px;
  flex: 0 0 24px;
}
.badges {
  display: inline-flex;
  align-items: center;
  gap: 4px;
  flex-shrink: 0;
}
li { min-height: 34px; }
.ch {
  min-width: 0;
  flex: 0 1 auto;
  padding: 4px 0;
  border-radius: 6px;
}
.ch:focus-visible,
.lk:focus-visible {
  outline: 2px solid var(--accent);
  outline-offset: 2px;
}
@media (max-width: 520px) {
  li { align-items: flex-start; gap: 7px; padding: 5px 0; }
  .ch { order: 1; flex: 1 1 calc(100% - 34px); }
  .provider { order: 0; margin-top: 2px; }
  .badges { order: 2; width: 100%; padding-left: 31px; }
  .spacer { display: none; }
  .n, .p, .lk { order: 3; }
  .n { margin-left: 31px; }
  .lk { margin-left: auto; }
}
</style>
