<script setup lang="ts">
import { computed, onMounted, ref, watch } from 'vue'
import { useRoute } from 'vue-router'
import { Globe, Layers, Plus, RefreshCw, TriangleAlert } from '@lucide/vue'
import { api } from '@/api/client'
import { inspector } from '@/stores/ui'
import { compact, integer, ms, percent } from '@/utils/format'
import { errorTitle } from '@/utils/errors'
import Badge from '@/components/ui/Badge.vue'
import Btn from '@/components/ui/Btn.vue'
import Card from '@/components/ui/Card.vue'
import Callout from '@/components/ui/Callout.vue'
import Empty from '@/components/ui/Empty.vue'
import Page from '@/components/ui/Page.vue'
import SearchField from '@/components/ui/SearchField.vue'
import Segmented from '@/components/ui/Segmented.vue'
import Skeleton from '@/components/ui/Skeleton.vue'
import GroupModal from './GroupModal.vue'
import ProxyAddModal from './ProxyAddModal.vue'
import RoutingPanel from './RoutingPanel.vue'
import { bytes, proxyBus, targetLabel, typeLabel, type Proxy, type ProxyGroup } from './meta'
import { openProxy } from '@/links'

type Tab = 'list' | 'routing'

const route = useRoute()
const tab = ref<Tab>('list')
const proxies = ref<Proxy[]>([])
const groups = ref<ProxyGroup[]>([])
const loading = ref(true)
const error = ref('')
const q = ref('')
const addOpen = ref(false)
const groupOpen = ref(false)

async function load(silent = false): Promise<void> {
  if (!silent) loading.value = true
  try {
    const [p, g] = await Promise.all([api.get<Proxy[]>('/proxies', { pageSize: 200 }), api.get<ProxyGroup[]>('/proxy-groups', { pageSize: 200 })])
    proxies.value = p.data
    groups.value = g.data
    error.value = ''
  } catch (err) {
    error.value = errorTitle(err)
  } finally {
    loading.value = false
  }
}

const taken = computed(() => [...proxies.value.map((p) => p.name), ...groups.value.map((g) => g.name)])
const s = computed(() => q.value.trim().toLowerCase())
const visibleProxies = computed(() =>
  proxies.value.filter(
    (p) =>
      !s.value ||
      p.name.toLowerCase().includes(s.value) ||
      (p.server || '').toLowerCase().includes(s.value) ||
      (p.maskedUrl || '').toLowerCase().includes(s.value),
  ),
)
const visibleGroups = computed(() =>
  groups.value.filter(
    (g) => !s.value || g.name.toLowerCase().includes(s.value) || g.members.some((m) => m.toLowerCase().includes(s.value)),
  ),
)
const selected = computed(() => (inspector.open ? inspector.key : ''))

function applyDeepLink(): void {
  const qy = route.query
  if (qy.tab === 'routing') tab.value = 'routing'
  else if (qy.tab === 'groups' || qy.tab === 'proxies' || qy.tab === 'list') tab.value = 'list'
  if (typeof qy.proxy === 'string' && qy.proxy) openProxy('proxy', qy.proxy)
  if (typeof qy.group === 'string' && qy.group) {
    tab.value = 'list'
    openProxy('group', qy.group)
  }
}

watch(() => proxyBus.version, () => load(true))
watch(() => route.query, applyDeepLink)
onMounted(() => {
  load()
  applyDeepLink()
})
</script>

<template>
  <Page title="代理" subtitle="管理出口、代理组和分流规则。" width="wide">
    <template #toolbar>
      <Segmented
        v-model="tab"
        :options="[
          { value: 'list', label: `代理与代理组 · ${proxies.length + groups.length}` },
          { value: 'routing', label: '分流规则' },
        ]"
      />
      <SearchField v-if="tab === 'list'" v-model="q" placeholder="搜索名称或服务器" width="220px" />
      <span class="grow" />
      <Btn icon title="刷新" :loading="loading && !!proxies.length" @click="load()"><RefreshCw /></Btn>
    </template>

    <Callout v-if="error" tone="danger" role="alert">
      <TriangleAlert class="callout-icon" /> <span>{{ error }}</span>
      <template #actions><Btn size="sm" @click="load()">重试</Btn></template>
    </Callout>
    <div v-else-if="loading && !proxies.length && !groups.length" class="split"><Skeleton h="320px" r="14px" /><Skeleton h="320px" r="14px" /></div>

    <div v-else-if="tab === 'list'" class="split">
      <Card title="代理" :subtitle="`${proxies.length} 个 · Shadowsocks / SOCKS5 出口`">
        <template #icon><Globe /></template>
        <template #actions><Btn size="sm" variant="primary" @click="addOpen = true"><Plus /> 添加代理</Btn></template>
        <Empty v-if="!proxies.length" title="还没有代理" detail="添加后可以在分流规则里让指定的渠道、账号或模型走代理。" />
        <Empty v-else-if="!visibleProxies.length" title="没有符合条件的代理" />
        <div v-else class="list">
          <button v-for="p in visibleProxies" :key="p.proxyId" type="button" class="item" :class="{ selected: selected === `proxy:${p.proxyId}` }" @click="openProxy('proxy', p.proxyId)">
            <div class="i-top">
              <span class="name mono truncate">{{ p.name }}</span>
              <Badge tone="teal">{{ typeLabel(p.type) }}</Badge>
              <span class="health" :class="p.runtimeStats.requests && p.runtimeStats.failures / p.runtimeStats.requests > 0.05 ? 'warn' : 'good'"><span class="health-dot" />{{ p.runtimeStats.requests ? '运行中' : '待使用' }}</span>
              <span class="grow" />
              <span v-if="p.runtimeStats.requests" class="rate num" :class="p.runtimeStats.failures / p.runtimeStats.requests > 0.05 ? 'c-orange' : 'c-green'">
                {{ percent(p.runtimeStats.successes, p.runtimeStats.requests) }}
              </span>
            </div>
            <p class="url mono" :title="p.maskedUrl">{{ p.maskedUrl }}</p>
            <div v-if="p.runtimeStats.requests" class="stats num">
              <span class="stat-summary">{{ integer(p.runtimeStats.requests) }} 次 · 失败 {{ integer(p.runtimeStats.failures) }} · {{ compact(p.runtimeStats.totalTokens) }} tok · {{ bytes(p.runtimeStats.totalBytes) }}</span>
              <span class="latency-pills">
                <span class="latency-pill"><span>连接</span><b>{{ ms(p.runtimeStats.avgConnectMilliseconds) }}</b></span>
                <span class="latency-pill"><span>首字</span><b>{{ ms(p.runtimeStats.avgFirstByteMilliseconds) }}</b></span>
                <span class="latency-pill"><span>总耗时</span><b>{{ ms(p.runtimeStats.avgTotalMilliseconds) }}</b></span>
              </span>
            </div>
            <p v-else class="stats faint">暂无代理请求统计</p>
          </button>
        </div>
      </Card>

      <Card title="代理组" :subtitle="`${groups.length} 个 · 按成员顺序故障转移`">
        <template #icon><Layers /></template>
        <template #actions><Btn size="sm" @click="groupOpen = true"><Plus /> 新建代理组</Btn></template>
        <Empty v-if="!groups.length" title="还没有代理组" detail="把多个代理（以及直连）按顺序组成一组，用作分流规则的目标。" />
        <Empty v-else-if="!visibleGroups.length" title="没有符合条件的代理组" />
        <div v-else class="list">
          <button v-for="g in visibleGroups" :key="g.groupId" type="button" class="item" :class="{ selected: selected === `pgroup:${g.groupId}` }" @click="openProxy('group', g.groupId)">
            <div class="i-top">
              <span class="name mono truncate">{{ g.name }}</span>
              <Badge class="group-badge" tone="neutral">{{ g.members.length }} 个成员</Badge>
              <span class="health" :class="g.runtimeStats.requests && g.runtimeStats.failures / g.runtimeStats.requests > 0.05 ? 'warn' : 'good'"><span class="health-dot" />{{ g.runtimeStats.requests ? '运行中' : '待使用' }}</span>
              <span class="grow" />
              <span v-if="g.runtimeStats.requests" class="rate num" :class="g.runtimeStats.failures / g.runtimeStats.requests > 0.05 ? 'c-orange' : 'c-green'">
                {{ percent(g.runtimeStats.successes, g.runtimeStats.requests) }}
              </span>
            </div>
            <p class="chain mono">{{ g.members.map(targetLabel).join(' → ') || '（没有成员）' }}</p>
            <div v-if="g.runtimeStats.requests" class="stats num">
              <span class="stat-summary">组内 {{ integer(g.runtimeStats.requests) }} 次 · {{ compact(g.runtimeStats.totalTokens) }} tok · {{ bytes(g.runtimeStats.totalBytes) }}</span>
              <span class="latency-pills">
                <span class="latency-pill"><span>连接</span><b>{{ ms(g.runtimeStats.avgConnectMilliseconds) }}</b></span>
                <span class="latency-pill"><span>首字</span><b>{{ ms(g.runtimeStats.avgFirstByteMilliseconds) }}</b></span>
                <span class="latency-pill"><span>总耗时</span><b>{{ ms(g.runtimeStats.avgTotalMilliseconds) }}</b></span>
              </span>
            </div>
            <p v-else class="stats faint">暂无组内代理请求统计</p>
          </button>
        </div>
      </Card>
    </div>

    <RoutingPanel v-else :proxies="proxies" :groups="groups" />

    <ProxyAddModal :open="addOpen" :taken="taken" @close="addOpen = false" />
    <GroupModal :open="groupOpen" :group="null" :proxies="proxies" :taken="taken" @close="groupOpen = false" @saved="(g) => openProxy('group', g.groupId)" />
  </Page>
</template>

<style scoped>
.split {
  display: grid;
  grid-template-columns: minmax(0, 3fr) minmax(0, 2fr);
  gap: 14px;
  align-items: start;
}
.split :deep(.card) {
  overflow: hidden;
  border-radius: 20px;
  border-color: color-mix(in srgb, var(--glass-border) 76%, var(--border));
  background: linear-gradient(145deg, color-mix(in srgb, var(--surface-raised) 92%, transparent), var(--glass-bg));
  box-shadow: var(--glass-specular), var(--shadow-md);
  -webkit-backdrop-filter: var(--glass-blur);
  backdrop-filter: var(--glass-blur);
}
.split :deep(.card-head) {
  padding: 18px 18px 0;
}
.split :deep(.card-body) {
  padding: 16px 18px 20px;
}
.list {
  display: flex;
  flex-direction: column;
  gap: 8px;
}
.item {
  display: flex;
  flex-direction: column;
  gap: 7px;
  width: 100%;
  min-width: 0;
  padding: 13px 14px;
  border-radius: 16px;
  text-align: left;
  background: color-mix(in srgb, var(--surface-sunken) 82%, transparent);
  box-shadow: inset 0 1px 0 color-mix(in srgb, var(--glass-border) 52%, transparent), inset 0 0 0 0.5px var(--hairline);
  transition: background 0.18s ease, box-shadow 0.18s ease, transform 0.18s ease;
  border: 1px solid transparent;
}
.item:hover {
  background: color-mix(in srgb, var(--accent-soft) 42%, var(--surface-sunken));
  box-shadow: inset 0 1px 0 color-mix(in srgb, var(--glass-border) 78%, transparent), 0 8px 18px -16px var(--accent);
  transform: translateY(-1px);
}
.item.selected {
  background: color-mix(in srgb, var(--accent-soft) 58%, var(--surface-sunken));
  box-shadow: inset 0 0 0 1px var(--accent-line), inset 0 1px 0 color-mix(in srgb, var(--glass-border) 82%, transparent), 0 8px 22px -18px var(--accent);
}
.item:focus-visible {
  outline: 2px solid var(--accent);
  outline-offset: 2px;
}
.i-top {
  display: flex;
  align-items: baseline;
  gap: 8px;
  min-width: 0;
}
.name {
  font-size: 14px;
  font-weight: 650;
  min-width: 0;
}
.rate {
  display: inline-flex;
  align-items: center;
  min-height: 24px;
  padding: 0 9px;
  border-radius: 999px;
  background: color-mix(in srgb, currentColor 12%, transparent);
  font-size: 12px;
  font-weight: 600;
  font-variant-numeric: tabular-nums;
}
.health {
  display: inline-flex;
  align-items: center;
  gap: 5px;
  min-height: 22px;
  padding: 0 8px;
  border-radius: 999px;
  color: var(--text-green);
  border: 0.5px solid color-mix(in srgb, var(--green) 30%, var(--hairline));
  background: color-mix(in srgb, var(--green) 14%, var(--surface-sunken));
  font-size: 10.5px;
  font-weight: 600;
  white-space: nowrap;
}
.health.warn {
  color: var(--text-orange);
  border-color: color-mix(in srgb, var(--orange) 34%, var(--hairline));
  background: color-mix(in srgb, var(--orange) 12%, transparent);
}
.health-dot {
  width: 6px;
  height: 6px;
  border-radius: 50%;
  background: var(--green);
  box-shadow: 0 0 0 3px color-mix(in srgb, var(--green) 13%, transparent);
}
.health.warn .health-dot {
  background: var(--orange);
  box-shadow: 0 0 0 3px color-mix(in srgb, var(--orange) 13%, transparent);
}
.url,
.chain {
  font-size: 11.5px;
  color: var(--text-2);
}
.url {
  margin: 0;
  overflow-wrap: anywhere;
  line-height: 1.5;
}
.chain {
  word-break: break-all;
}
.stats {
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  gap: 7px 10px;
  font-size: 11.5px;
  color: var(--text-2);
  font-variant-numeric: tabular-nums;
  overflow-wrap: anywhere;
}
.stat-summary {
  min-width: 0;
}
.latency-pills {
  display: inline-flex;
  flex-wrap: wrap;
  gap: 5px;
}
.latency-pill {
  display: inline-flex;
  align-items: center;
  gap: 5px;
  min-height: 22px;
  padding: 0 8px;
  border: 0.5px solid color-mix(in srgb, var(--blue) 20%, var(--hairline));
  border-radius: 999px;
  color: var(--text-2);
  background: color-mix(in srgb, var(--blue) 7%, var(--surface-sunken));
  white-space: nowrap;
}
.latency-pill b {
  color: var(--text);
  font-family: var(--font-mono);
  font-size: 10.5px;
  font-weight: 600;
  font-variant-numeric: tabular-nums;
}
.grow {
  flex: 1;
}
.err {
  display: flex;
  align-items: center;
  gap: 8px;
  color: var(--text-2);
}
.err svg {
  width: 16px;
  height: 16px;
  color: var(--orange);
}
.group-badge {
  color: var(--accent);
  background: var(--accent-soft);
  border-color: var(--accent-line);
  box-shadow: inset 0 1px 0 var(--accent-line);
}
@container (max-width: 980px) {
  .split {
    grid-template-columns: minmax(0, 1fr);
  }
}
.split :deep(.card), .split :deep(.settings-section) { border-radius: 20px; }
.split :deep(.card-body), .split :deep(.settings-section .body), .proxy-row, .proxy-detail { border-radius: 14px; }
</style>
