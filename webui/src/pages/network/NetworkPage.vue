<script setup lang="ts">
import { onMounted, ref } from 'vue'
import { ArrowUpRight, History, RefreshCw, TriangleAlert } from '@lucide/vue'
import { api, type Schemas } from '@/api/client'
import { goPage } from '@/links'
import { errorTitle } from '@/utils/errors'
import Page from '@/components/ui/Page.vue'
import Card from '@/components/ui/Card.vue'
import Btn from '@/components/ui/Btn.vue'
import Empty from '@/components/ui/Empty.vue'
import Skeleton from '@/components/ui/Skeleton.vue'
import Pager from '@/components/ui/Pager.vue'
import Disclosure from '@/components/ui/Disclosure.vue'
import DnsCard from './DnsCard.vue'
import DnsCacheCard from './DnsCacheCard.vue'
import MonitorSection from './MonitorSection.vue'
import Socks5Card from './Socks5Card.vue'
import ChecksList from './ChecksList.vue'
import type { NetworkSettings } from './types'

type Check = Schemas['NetworkCheckData']

const net = ref<NetworkSettings | null>(null)
const netError = ref('')
async function loadNet(): Promise<void> {
  try {
    net.value = (await api.get<NetworkSettings>('/network')).data
    netError.value = ''
  } catch (err) {
    netError.value = errorTitle(err)
  }
}

const checks = ref<Check[]>([])
const checksTotal = ref(0)
const checksPage = ref(1)
const checksLoading = ref(true)
const checksError = ref('')
const pageSize = 20
async function loadChecks(p = checksPage.value): Promise<void> {
  checksLoading.value = true
  try {
    const res = await api.get<{ items: Check[] }>('/network/monitor/checks', { page: p, pageSize })
    checks.value = res.data.items
    checksTotal.value = res.meta.total ?? res.data.items.length
    checksPage.value = p
    checksError.value = ''
  } catch (err) {
    checksError.value = errorTitle(err)
  } finally {
    checksLoading.value = false
  }
}

const cache = ref<InstanceType<typeof DnsCacheCard> | null>(null)
function onDnsUpdated(v: NetworkSettings): void {
  net.value = v
  cache.value?.reload()
}

onMounted(() => {
  loadNet()
  loadChecks(1)
})
</script>

<template>
  <Page title="网络" subtitle="出站 DNS 与网络连通性监控。修改 DNS 前会先测试；代理在「代理」页面管理。" width="normal">
    <template #actions>
      <Btn variant="ghost" @click="goPage('/proxies')">代理与分流规则 <ArrowUpRight /></Btn>
    </template>

    <div class="network-content">
      <p v-if="netError" class="err" role="alert"><TriangleAlert /> <span>{{ netError }}</span> <Btn size="sm" @click="loadNet">重试</Btn></p>
      <div v-else-if="!net" class="sk"><Skeleton h="96px" r="22px" /><Skeleton h="240px" r="22px" /></div>
      <template v-else>
        <div class="summary">
          <div class="kv kv-primary">
            <span class="kv-label">DNS <i class="status-dot" /></span>
          <b class="mono truncate">{{ net.dns.servers.join(', ') }}</b>
          </div>
          <div class="kv">
            <span class="kv-label">SOCKS5 <i class="status-dot" :class="net.socks5.configured ? (net.socks5.enabled ? '' : 'status-dot-warning') : 'status-dot-muted'" /></span>
            <b>{{ net.socks5.configured ? (net.socks5.enabled ? '已启用' : '已关闭') : '未配置' }}</b>
          </div>
          <button type="button" class="kv link" @click="goPage('/proxies')">
            <span class="kv-label">代理 <i class="status-dot status-dot-accent" /></span>
            <b>{{ net.proxySummary.proxyCount }} 个代理 · {{ net.proxySummary.groupCount }} 个代理组 · {{ net.proxySummary.ruleCount }} 条规则</b>
          </button>
          <div class="kv">
            <span class="kv-label">默认出口 <i class="status-dot status-dot-muted" /></span>
            <b>{{ net.proxySummary.defaultRoute === 'direct' ? '直连' : net.proxySummary.defaultRoute }}{{ net.proxySummary.directFallback ? '（失败时直连兜底）' : '' }}</b>
          </div>
        </div>

        <Disclosure title="DNS、SOCKS5 与缓存" summary="需要修改网络出口时再展开" :default-open="false">
          <DnsCard :net="net" @updated="onDnsUpdated" />
          <Socks5Card :net="net" @updated="onDnsUpdated" />
          <DnsCacheCard ref="cache" />
        </Disclosure>
      </template>
      <MonitorSection @ran="loadChecks(1)" />

      <Disclosure title="详细诊断记录" summary="最近检测结果与历史记录" :default-open="false">
      <Card title="检测记录" subtitle="网络监控每个检测项最近一次的结果。">
        <template #icon><History /></template>
        <template #actions>
          <Btn size="sm" variant="ghost" :loading="checksLoading" @click="loadChecks()"><RefreshCw /> 刷新</Btn>
        </template>
        <p v-if="checksError" class="err" role="alert"><TriangleAlert /> <span>{{ checksError }}</span></p>
        <div v-else-if="checksLoading && !checks.length" class="sk"><Skeleton v-for="i in 3" :key="i" h="30px" /></div>
        <Empty v-else-if="!checks.length" title="还没有检测记录" detail="自动监控开启后，定时检测和「立即运行」的结果都会记录在这里；总开关关闭时的手动检测只在上方显示。" />
        <template v-else>
          <ChecksList :items="checks" />
          <Pager :page="checksPage" :page-size="pageSize" :total="checksTotal" :disabled="checksLoading" @update:page="loadChecks" />
        </template>
      </Card>
      </Disclosure>
    </div>
  </Page>
</template>

<style scoped>
.summary {
  display: grid;
  grid-template-columns: repeat(auto-fit, minmax(200px, 1fr));
  gap: 10px;
  border-radius: 24px;
  overflow: hidden;
  background: transparent;
}
.kv {
  display: flex;
  flex-direction: column;
  gap: 3px;
  min-width: 0;
  min-height: 88px;
  justify-content: center;
  padding: 16px 18px;
  border: 0.5px solid color-mix(in srgb, var(--border) 84%, transparent);
  border-radius: 20px;
  background: color-mix(in srgb, var(--surface-raised) 74%, transparent);
  box-shadow: inset 0 1px 0 color-mix(in srgb, var(--surface-solid) 28%, transparent), 0 12px 30px color-mix(in srgb, var(--text) 5%, transparent);
  backdrop-filter: blur(18px);
  -webkit-backdrop-filter: blur(18px);
  text-align: left;
  transition: transform 0.2s ease, border-color 0.2s ease, background 0.2s ease;
}
.kv:hover {
  transform: translateY(-1px);
  border-color: color-mix(in srgb, var(--accent) 30%, var(--border));
}
:global(:root[data-theme='light'][data-palette='snow']) .kv { border: 1px solid var(--border); }
.kv-primary {
  grid-column: span 1;
}
.kv-label {
  display: inline-flex;
  align-items: center;
  gap: 7px;
}
.status-dot {
  width: 7px;
  height: 7px;
  border-radius: 99px;
  background: var(--green);
  box-shadow: 0 0 0 4px color-mix(in srgb, var(--green) 13%, transparent);
}
.status-dot-accent {
  background: var(--accent);
  box-shadow: 0 0 0 4px var(--accent-soft);
}
.status-dot-warning {
  background: var(--orange);
  box-shadow: 0 0 0 4px color-mix(in srgb, var(--orange) 14%, transparent);
}
.status-dot-muted {
  background: var(--text-3);
  box-shadow: 0 0 0 4px var(--fill-2);
}
.kv span {
  font-size: 11.5px;
  color: var(--text-3);
}
.kv b {
  font-size: 13px;
  font-weight: 550;
  min-width: 0;
  overflow-wrap: anywhere;
}
.kv.link:hover {
  background: color-mix(in srgb, var(--accent) 7%, var(--surface-raised));
}
.kv.link b {
  color: var(--accent);
}
.err {
  display: flex;
  align-items: center;
  gap: 8px;
  font-size: 12.5px;
  color: var(--text-2);
  flex-wrap: wrap;
  line-height: 1.45;
}
.err svg {
  width: 15px;
  height: 15px;
  color: var(--orange);
}
.sk {
  display: flex;
  flex-direction: column;
  gap: 10px;
}
.network-content {
  display: flex;
  flex-direction: column;
  gap: 20px;
}
.network-content :deep(.card-head) {
  padding-top: 20px;
}
.network-content :deep(.card-title) {
  font-size: 15px;
}
.network-content :deep(.card-title svg) {
  color: var(--accent);
}
.network-content :deep(.card-sub) {
  max-width: 680px;
  line-height: 1.55;
}
.network-content :deep(.card),
.network-content :deep(.settings-section) {
  border-color: color-mix(in srgb, var(--border) 80%, transparent);
  background: color-mix(in srgb, var(--surface-raised) 80%, transparent);
  box-shadow: inset 0 1px 0 color-mix(in srgb, var(--surface-solid) 24%, transparent), 0 16px 36px color-mix(in srgb, var(--text) 5%, transparent);
  backdrop-filter: blur(18px);
  -webkit-backdrop-filter: blur(18px);
}
.network-content :deep(.settings-section .body) {
  background: color-mix(in srgb, var(--rome-glass) 86%, transparent);
}
@media (max-width: 640px) {
  .summary {
    grid-template-columns: 1fr;
  }
  .kv {
    min-height: 76px;
    padding: 14px 15px;
  }
  .network-content {
    gap: 14px;
  }
}
@media (prefers-reduced-transparency: reduce) {
  .kv,
  .network-content :deep(.card),
  .network-content :deep(.settings-section) {
    background: var(--surface-solid);
    -webkit-backdrop-filter: none;
    backdrop-filter: none;
  }
}
.network-content :deep(.card), .network-content :deep(.settings-section) { border-radius: 20px; }
.network-content :deep(.settings-section .body), .kv, .summary { border-radius: 14px; }
</style>
