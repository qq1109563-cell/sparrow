<script setup lang="ts">
import { onMounted, ref, watch } from 'vue'
import { DatabaseZap, RefreshCw } from '@lucide/vue'
import { api, type Schemas } from '@/api/client'
import { channelName } from '@/stores/catalog'
import { inspector } from '@/stores/ui'
import { compact, dateTime } from '@/utils/format'
import { errorTitle } from '@/utils/errors'
import { openRequest } from '@/links'
import Btn from '@/components/ui/Btn.vue'
import Badge from '@/components/ui/Badge.vue'
import Card from '@/components/ui/Card.vue'
import Skeleton from '@/components/ui/Skeleton.vue'
import ProviderIcon from '@/components/ProviderIcon.vue'
import { channelProvider } from '@/utils/providers'
import { PERIOD_LONG, type Period } from './metrics'

// 最近未命中样本：listCacheMissSamples 返回最近最多 3 条有输入用量且未读缓存的成功请求。
type Sample = Schemas['CacheMissSampleData']

const props = defineProps<{ period: Period }>()
const items = ref<Sample[] | null>(null)
const loading = ref(false)
const error = ref('')

let seq = 0
async function load(): Promise<void> {
  const my = ++seq
  loading.value = true
  try {
    const res = await api.get<Sample[]>('/stats/cache-misses', { period: props.period })
    if (my !== seq) return
    items.value = res.data
    error.value = ''
  } catch (err) {
    if (my === seq) error.value = errorTitle(err)
  } finally {
    if (my === seq) loading.value = false
  }
}
onMounted(load)
watch(() => props.period, load)
defineExpose({ reload: load })

function missLabel(sample: Sample): string {
  return sample.cacheCreationTokens > 0 ? '未读缓存 · 已写入' : '未读缓存 · 未写入'
}
</script>

<template>
  <Card title="最近未命中样本" :subtitle="`${PERIOD_LONG[period]} · 仅统计有输入用量的成功请求，点击查看详情`" flush>
    <template #icon><DatabaseZap /></template>
    <template #actions>
      <Btn icon size="sm" variant="ghost" title="刷新" :loading="loading" @click="load"><RefreshCw /></Btn>
    </template>
    <p v-if="error" class="state">{{ error }}</p>
    <div v-else-if="!items" class="skl"><Skeleton v-for="i in 3" :key="i" h="38px" r="8px" /></div>
    <p v-else-if="!items.length" class="state">这段时间没有未命中缓存的成功请求</p>
    <ul v-else class="list" :class="{ dim: loading }">
      <li
        v-for="s in items"
        :key="s.id"
        :class="{ sel: inspector.open && inspector.key === `req:${s.id}` }"
        role="button"
        tabindex="0"
        @click="openRequest(s.id)"
        @keydown.enter="openRequest(s.id)"
        @keydown.space.prevent="openRequest(s.id)"
      >
        <p class="l1">
          <ProviderIcon v-if="s.channelId" :provider="channelProvider(s.channelId)" :size="22" :title="channelName(s.channelId)" />
          <span class="identity">
            <span v-if="s.model" class="mono truncate model" :title="s.model">{{ s.model }}</span>
            <span v-else class="faint">—</span>
            <Badge tone="orange" dot>{{ missLabel(s) }}</Badge>
          </span>
          <span class="time mono">{{ dateTime(s.createdAt) }}</span>
        </p>
        <p class="l2">
          <span class="tok mono" title="输入 Token · 缓存写入 Token · 输出 Token">↑{{ compact(s.inputTokens) }} · 写 {{ compact(s.cacheCreationTokens) }} · ↓{{ compact(s.outputTokens) }}</span>
          <span class="faint">{{ s.messageCount }} 条消息<template v-if="s.toolCount"> · {{ s.toolCount }} 个工具</template></span>
          <span v-if="s.channelId" class="meta-chip truncate" :title="s.channelId">{{ channelName(s.channelId) }}</span>
          <span v-if="s.apiKeyName" class="meta-chip key truncate" :title="s.apiKeyName">{{ s.apiKeyName }}</span>
        </p>
      </li>
    </ul>
  </Card>
</template>

<style scoped>
.state {
  padding: 24px 16px;
  text-align: center;
  font-size: 12.5px;
  color: var(--text-3);
  border-top: 0.5px solid var(--hairline);
}
.skl {
  display: flex;
  flex-direction: column;
  gap: 8px;
  padding: 12px 14px;
}
.list {
  list-style: none;
  margin: 0;
  padding: 0;
  border-top: 1px solid var(--hairline);
  border-radius: 14px;
  overflow: hidden;
  background: color-mix(in srgb, var(--surface-sunken) 60%, transparent);
  transition: opacity 0.2s;
}
.list.dim {
  opacity: 0.55;
}
li {
  display: flex;
  flex-direction: column;
  gap: 2px;
  padding: 11px 14px;
  border-bottom: 0.5px solid var(--hairline);
  cursor: pointer;
}
li:last-child {
  border-bottom: 0;
}
li:hover {
  background: color-mix(in srgb, var(--accent-soft) 55%, var(--fill-3));
}
li:focus-visible {
  position: relative;
  z-index: 1;
  outline: 2px solid var(--accent);
  outline-offset: -2px;
}
li.sel {
  background: var(--accent-soft);
}
.l1,
.l2 {
  display: flex;
  align-items: center;
  gap: 10px;
  min-width: 0;
  font-size: 12.5px;
}
.identity {
  display: flex;
  align-items: center;
  gap: 8px;
  min-width: 0;
  flex: 1 1 auto;
}
.l1 > :deep(.pi) {
  margin-right: 1px;
}
.model {
  min-width: 0;
  max-width: min(100%, 440px);
}
.l1 .lk {
  font-weight: 550;
}
.time {
  margin-left: auto;
  flex-shrink: 0;
  font-size: 11px;
  color: var(--text-3);
}
.l2 {
  font-size: 11.5px;
  flex-wrap: wrap;
  gap: 6px 10px;
}
.tok {
  color: var(--text-2);
}
.meta-chip {
  min-width: 0;
  max-width: 50%;
  padding: 3px 7px;
  border: 1px solid color-mix(in srgb, var(--accent-line) 54%, var(--border));
  border-radius: 7px;
  background: color-mix(in srgb, var(--fill-2) 72%, transparent);
}
.key {
  color: var(--text-3);
}

.list {
  border: 1px solid color-mix(in srgb, var(--accent-line) 46%, var(--glass-border));
  background: color-mix(in srgb, var(--glass-bg) 54%, var(--surface-sunken));
  box-shadow: var(--glass-specular), var(--shadow-sm);
}
li { padding: 13px 16px; transition: background 0.16s, transform 0.16s; }
li:hover { background: color-mix(in srgb, var(--accent-soft) 55%, var(--fill-3)); }
li.sel { background: color-mix(in srgb, var(--accent-soft) 76%, var(--fill-3)); }
@media (max-width: 560px) {
  li { padding: 12px; gap: 5px; }
  .l1 { align-items: flex-start; gap: 6px; }
  .identity { align-items: flex-start; flex-wrap: wrap; gap: 5px; }
  .model { flex-basis: 100%; max-width: 100%; }
  .time { padding-top: 2px; }
  .l2 { align-items: flex-start; gap: 4px 8px; }
  .meta-chip { max-width: 100%; }
}
</style>
