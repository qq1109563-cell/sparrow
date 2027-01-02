<script setup lang="ts">
import { computed, defineAsyncComponent, nextTick, ref, watch } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { ArrowUpRight, Bell, ChartNoAxesCombined, Globe2, KeyRound, Network, Settings2, ShieldAlert, ShieldCheck, Sparkles, Timer, ToggleRight, UsersRound, Webhook } from '@lucide/vue'
import { ui } from '@/stores/ui'
import { goPage } from '@/links'
import Page from '@/components/ui/Page.vue'
import SearchField from '@/components/ui/SearchField.vue'
import FieldsSection from './FieldsSection.vue'
const RetrySection = defineAsyncComponent(() => import('./RetrySection.vue'))
const CooldownSection = defineAsyncComponent(() => import('./CooldownSection.vue'))
const ApiKeyGuardSection = defineAsyncComponent(() => import('./ApiKeyGuardSection.vue'))
const NotificationSection = defineAsyncComponent(() => import('./NotificationSection.vue'))
const ChannelSwitchesSection = defineAsyncComponent(() => import('./ChannelSwitchesSection.vue'))
const WebUiSection = defineAsyncComponent(() => import('./WebUiSection.vue'))
const RuntimeCard = defineAsyncComponent(() => import('./RuntimeCard.vue'))
const AppearanceSection = defineAsyncComponent(() => import('./AppearanceSection.vue'))
const PresetsCard = defineAsyncComponent(() => import('./PresetsCard.vue'))
import { AFFINITY_FIELDS, API_KEY_CONCURRENCY_FIELDS, CCH_FIELDS, CONCURRENCY_FIELDS, QUOTA_MONITOR_FIELDS, SCORING_FIELDS, TIMEOUT_FIELDS, WEBSOCKET_FIELDS, type FieldDef } from './fields'

function fieldSearchText(fields: FieldDef[]): string {
  return fields.map(field => `${field.key} ${field.label} ${field.hint}`).join(' ')
}
const FIELD_SEARCH = {
  'retry-timeouts': fieldSearchText(TIMEOUT_FIELDS),
  quota: fieldSearchText(QUOTA_MONITOR_FIELDS),
  scoring: fieldSearchText(SCORING_FIELDS),
  affinity: fieldSearchText(AFFINITY_FIELDS),
  cch: fieldSearchText(CCH_FIELDS),
  concurrency: fieldSearchText(CONCURRENCY_FIELDS),
  apikey: fieldSearchText(API_KEY_CONCURRENCY_FIELDS),
  websocket: fieldSearchText(WEBSOCKET_FIELDS),
}
const BASIC = [
  { id: 'appearance', label: '外观与场景预设', icon: Sparkles, keywords: '隐私 个人日常 深度推理 多号池并发 外观 界面 配色 主题 颜色 明暗 深色 浅色 自动 预设 palette appearance' },
  { id: 'quota-monitor', label: '额度监控', icon: ShieldCheck, keywords: `额度 用量 OAuth 账户 监控 阈值 检查间隔 暂停 暂停阈值 quota limit ${FIELD_SEARCH.quota}` },
  { id: 'web-ui', label: '网页控制台', icon: Globe2, keywords: '访问地址 后台任务 网页 控制台 运行状态 状态 诊断 WebUI web ui runtime' },
] as const
const EXPERT = [
  { id: 'retry-timeouts', label: '重试与超时', icon: Timer, keywords: `请求失败自动处理 快速切渠道 最大重试次数 基础延迟 退避阶梯 maxExtraAttempts backoffSeconds 重试 加试 错误 过载 失败 授权 修复 等待 超时 timeout 连接 首字 空闲 总时长 上传速率 retry ${FIELD_SEARCH['retry-timeouts']}` },
  { id: 'channel-switches', label: '渠道开关', icon: ToggleRight, keywords: 'Antigravity OAuth 渠道 开关 切换 故障转移 健康 route channel' },
  { id: 'notifications', label: '通知', icon: Bell, keywords: '核心事件 提醒 授权续期 通知 告警 消息 事件 notification alert' },
  { id: 'cooldown', label: '错误冷却', icon: Timer, keywords: '异常渠道自动保护 OAuth 宽容次数 首次冷却 永久冷却 阶梯 errorWindows oauthGraceCount ladderMinIntervalSeconds permanentMinAgeSeconds 错误 冷却 恢复 暂停 cooldown' },
  { id: 'scoring', label: '渠道评分', icon: ChartNoAxesCombined, keywords: `渠道 评分 Smart 成功率 速度 平滑 统计窗口 失败惩罚倍数 探索率 scoring ${FIELD_SEARCH.scoring}` },
  { id: 'affinity', label: '会话亲和', icon: UsersRound, keywords: `会话固定渠道 会话 亲和 绑定 缓存 ttl affinity session ${FIELD_SEARCH.affinity}` },
  { id: 'cch', label: 'CCH 兼容', icon: Sparkles, keywords: `CCH Claude Code 伪装 校验头 动态 cch ${FIELD_SEARCH.cch}` },
  { id: 'concurrency', label: '渠道并发', icon: Network, keywords: `渠道 并发 排队 等待 上限 concurrency queue ${FIELD_SEARCH.concurrency}` },
  { id: 'api-key-limits', label: 'API Key 限流', icon: KeyRound, keywords: `API Key key 限流 并发 排队 等待 apikey ${FIELD_SEARCH.apikey}` },
  { id: 'api-key-guard', label: 'API Key 异常保护', icon: ShieldAlert, keywords: 'API Key 异常 保护 风控 keyguard 标准保护 宽松模式 连续错误 暂停 清零 warn stop stages' },
  { id: 'openai-ws', label: 'OpenAI WebSocket', icon: Webhook, keywords: `OpenAI Responses WebSocket websocket 上游 连接 ${FIELD_SEARCH.websocket}` },
] as const
const sections = [...BASIC, ...EXPERT]
type SectionId = typeof sections[number]['id']
const sectionAliases: Record<string, SectionId> = {
  retry: 'retry-timeouts', timeouts: 'retry-timeouts', runtime: 'web-ui', webui: 'web-ui', quota: 'quota-monitor',
  apikey: 'api-key-limits', 'api-key-concurrency': 'api-key-limits', keyguard: 'api-key-guard',
  websocket: 'openai-ws', 'openai-websocket': 'openai-ws', 'error-cooldown': 'cooldown',
}
const sectionAnchors: Record<string, string> = { retry: 'set-retry', timeouts: 'set-timeouts', runtime: 'set-runtime' }
const route = useRoute()
const router = useRouter()
const searchQuery = ref('')
const active = ref<SectionId>('appearance')
const versions = ref<Record<string, number>>({})
const isExpertSection = (id: SectionId) => EXPERT.some(section => section.id === id)
function groupSearchText(id: SectionId): string {
  const item = sections.find(section => section.id === id)
  return [id, item?.label, item?.keywords].join(' ')
}
const terms = computed(() => searchQuery.value.trim().toLowerCase().split(/\s+/).filter(Boolean))
const renderedSectionIds = computed<SectionId[]>(() => {
  if (!terms.value.length) return [active.value]
  return sections.filter(({ id }) => {
    const text = groupSearchText(id).toLowerCase()
    return terms.value.every(term => text.includes(term))
  }).map(section => section.id)
})
const isRendered = (id: SectionId) => renderedSectionIds.value.includes(id)
// 旧版常用 / 高级偏好 sparrow.settings.advanced 由 ui 统一迁移，临时查看不修改全局偏好。
const localExpert = ref<boolean>()
const showExpert = computed(() => (localExpert.value ?? ui.isExpert) || renderedSectionIds.value.some(isExpertSection))
const groups = computed(() => [
  { name: '基础设置', items: BASIC },
  ...(showExpert.value ? [{ name: '专家参数', items: EXPERT }] : []),
])
const selected = computed(() => isRendered(active.value) ? active.value : renderedSectionIds.value[0])

function applyRouteSection(value: unknown): void {
  const raw = String((Array.isArray(value) ? value[0] : value) || '').trim()
  const id = sectionAliases[raw] ?? raw
  searchQuery.value = ''
  active.value = sections.find(section => section.id === id)?.id ?? 'appearance'
  const anchor = sectionAnchors[raw]
  if (typeof window !== 'undefined' && anchor) void nextTick(() => {
    requestAnimationFrame(() => {
      if (route.query.section === raw) document.getElementById(anchor)?.scrollIntoView({ block: 'start' })
    })
  })
}
function selectSection(id: SectionId, skipDirtyCheck = false): void {
  if (id === active.value || (!skipDirtyCheck && !canLeaveDirtySection())) return
  searchQuery.value = ''
  active.value = id
  if (route.query.section !== id) void router.replace({ query: { ...route.query, section: id } })
}
function canLeaveDirtySection(): boolean {
  if (typeof window === 'undefined') return true
  const dirty = document.querySelector('.settings-page .sec.dirty')
  return !dirty || window.confirm('当前设置有未保存的修改，确定切换分组吗？')
}
function setAdvanced(expert: boolean): void {
  const currentMode = localExpert.value ?? ui.isExpert
  if (expert === currentMode) return
  if (!canLeaveDirtySection()) return
  localExpert.value = expert
  if (expert) selectSection(isExpertSection(active.value) ? active.value : 'retry-timeouts', true)
  else if (isExpertSection(active.value)) selectSection('appearance', true)
  else searchQuery.value = ''
}
function onPresetApplied(paths: string[]): void {
  for (const path of paths) versions.value[path] = (versions.value[path] ?? 0) + 1
}
watch(() => route.query.section, applyRouteSection, { immediate: true })
watch(() => ui.isExpert, expert => {
  localExpert.value = undefined
  if (!expert && isExpertSection(active.value)) selectSection('appearance')
})
</script>

<template>
  <Page class="settings-page" title="系统设置" subtitle="外观仅在本浏览器生效。其他设置分组保存，保存后立即生效。" width="normal">
    <template #toolbar>
      <div class="settings-toolbar">
        <div class="search-wrap"><SearchField v-model="searchQuery" placeholder="搜索设置，如超时、额度、通知" width="100%" /></div>
        <div class="mode-switch" role="group" aria-label="设置显示范围">
          <button type="button" :class="{ on: !showExpert }" :aria-pressed="!showExpert" @click="setAdvanced(false)">基础设置（3）</button>
          <button type="button" :class="{ on: showExpert }" :aria-pressed="showExpert" @click="setAdvanced(true)">专家参数（11）</button>
        </div>
      </div>
    </template>
    <div class="layout">
      <nav class="nav" aria-label="设置分组">
        <div v-for="group in groups" :key="group.name" class="ng">
          <div class="ngt"><Settings2 />{{ group.name }}</div>
          <button v-for="it in group.items" :key="it.id" type="button" :class="{ on: selected === it.id }"
            :aria-current="selected === it.id ? 'true' : undefined" @click="selectSection(it.id)">
            <span class="nav-icon"><component :is="it.icon" /></span>{{ it.label }}
          </button>
        </div>
        <div class="mobile-nav" role="tablist" aria-label="选择设置分组">
          <div v-for="group in groups" :key="group.name" class="mobile-group">
            <span class="mobile-group-label">{{ group.name }}</span>
            <button v-for="it in group.items" :key="it.id" type="button" class="mobile-pill"
              :class="{ on: selected === it.id }" role="tab" :aria-selected="selected === it.id"
              @click="selectSection(it.id)">{{ it.label }}</button>
          </div>
        </div>
      </nav>
      <div v-show="renderedSectionIds.length" class="secs">
        <div v-show="isRendered('appearance')" id="set-appearance" data-sec="appearance" class="anchor bundle">
          <AppearanceSection />
          <PresetsCard v-if="isRendered('appearance')" @applied="onPresetApplied" />
        </div>
        <div v-if="isRendered('retry-timeouts')" id="set-retry-timeouts" data-sec="retry-timeouts" class="anchor bundle">
          <div id="set-retry" data-sec="retry" class="sub-anchor">
            <RetrySection />
          </div>
          <div id="set-timeouts" data-sec="timeouts" class="sub-anchor">
            <FieldsSection :key="versions['/settings/timeouts']"
              path="/settings/timeouts" title="请求等待时间"
              :fields="TIMEOUT_FIELDS"
              :group-search-text="groupSearchText('retry-timeouts')" :filter-query="searchQuery" />
          </div>
        </div>
        <div v-if="isRendered('channel-switches')" id="set-channel-switches" data-sec="channel-switches" class="anchor">
          <ChannelSwitchesSection />
        </div>
        <div v-if="isRendered('quota-monitor')" id="set-quota-monitor" data-sec="quota-monitor" class="anchor">
          <FieldsSection :key="versions['/settings/quota-monitor']"
            path="/settings/quota-monitor" title="额度监控" description="自动在额度快用完时暂停账号，避免请求失败或产生额外费用。默认关闭。"
            :fields="QUOTA_MONITOR_FIELDS"
            :group-search-text="groupSearchText('quota-monitor')" :filter-query="searchQuery">
            <template #actions>
              <button type="button" class="jump" @click="goPage('/oauth')">OAuth 账户 <ArrowUpRight /></button>
            </template>
          </FieldsSection>
        </div>
        <div v-if="isRendered('notifications')" id="set-notifications" data-sec="notifications" class="anchor">
          <NotificationSection />
        </div>
        <div v-if="isRendered('web-ui')" id="set-web-ui" data-sec="web-ui" class="anchor bundle">
          <WebUiSection />
          <div id="set-runtime" data-sec="runtime" class="sub-anchor">
            <RuntimeCard />
          </div>
        </div>
        <div v-if="isRendered('cooldown')" id="set-cooldown" data-sec="cooldown" class="anchor">
          <CooldownSection />
        </div>
        <div v-if="isRendered('scoring')" id="set-scoring" data-sec="scoring" class="anchor">
          <FieldsSection
            path="/settings/scoring" title="渠道评分" description="智能分配请求时，优先选择近期更快、更稳定的渠道。"
            :fields="SCORING_FIELDS"
            :group-search-text="groupSearchText('scoring')" :filter-query="searchQuery">
            <template #actions>
              <button type="button" class="jump" @click="goPage('/routing')">负载均衡 <ArrowUpRight /></button>
            </template>
          </FieldsSection>
        </div>
        <div v-if="isRendered('affinity')" id="set-affinity" data-sec="affinity" class="anchor">
          <FieldsSection :key="versions['/settings/affinity']"
            path="/settings/affinity" title="会话固定渠道" description="同一段对话尽量沿用上次的渠道，减少重复处理。"
            :fields="AFFINITY_FIELDS"
            :group-search-text="groupSearchText('affinity')" :filter-query="searchQuery" />
        </div>
        <div v-if="isRendered('cch')" id="set-cch" data-sec="cch" class="anchor">
          <FieldsSection
            path="/settings/cch" title="CCH 兼容" description="向 Claude 上游发送 Claude Code 风格的校验头。只在上游要求时开启。"
            :fields="CCH_FIELDS"
            :group-search-text="groupSearchText('cch')" :filter-query="searchQuery" />
        </div>
        <div v-if="isRendered('concurrency')" id="set-concurrency" data-sec="concurrency" class="anchor">
          <FieldsSection :key="versions['/settings/concurrency']"
            path="/settings/concurrency" title="渠道并发" description="限制每个上游渠道同时处理的请求数，避免单个账号过忙。"
            :fields="CONCURRENCY_FIELDS"
            :group-search-text="groupSearchText('concurrency')" :filter-query="searchQuery">
            <template #actions>
              <button type="button" class="jump" @click="goPage('/channels')">API 渠道 <ArrowUpRight /></button>
            </template>
          </FieldsSection>
        </div>
        <div v-if="isRendered('api-key-limits')" id="set-api-key-limits" data-sec="api-key-limits" class="anchor">
          <FieldsSection
            path="/settings/api-key-concurrency" title="API Key 限流" description="限制每个下游 API Key 的并发与排队。这里是默认值，单个 Key 可以在 Key 详情里单独设置。"
            :fields="API_KEY_CONCURRENCY_FIELDS"
            :group-search-text="groupSearchText('api-key-limits')" :filter-query="searchQuery">
            <template #actions>
              <button type="button" class="jump" @click="goPage('/keys')">下游 API Key <ArrowUpRight /></button>
            </template>
          </FieldsSection>
        </div>
        <div v-if="isRendered('api-key-guard')" id="set-api-key-guard" data-sec="api-key-guard" class="anchor">
          <ApiKeyGuardSection />
        </div>
        <div v-if="isRendered('openai-ws')" id="set-openai-ws" data-sec="openai-ws" class="anchor">
          <FieldsSection
            path="/settings/openai-websocket" title="OpenAI WebSocket" description="OpenAI Responses 接口的上游连接方式。"
            :fields="WEBSOCKET_FIELDS"
            :group-search-text="groupSearchText('openai-ws')" :filter-query="searchQuery" />
        </div>
      </div>
      <div v-if="!renderedSectionIds.length" class="empty-state" role="status">
        <Settings2 /><h3>没有找到匹配的设置</h3>
        <p v-if="!showExpert">基础设置中没有匹配项，可搜索或打开专家参数</p>
        <button v-if="!showExpert" type="button" class="clear-search" @click="setAdvanced(true)">打开专家参数</button>
        <button type="button" class="clear-search" @click="searchQuery = ''">清空搜索</button>
      </div>
    </div>
  </Page>
</template>

<style scoped>
.settings-page { --rome-title:color-mix(in srgb,var(--accent) 78%,var(--text)); }
.settings-page :deep(input::placeholder) { color:var(--text-2); opacity:1; }
.settings-page :deep(.foot .note) { color:var(--text); }
.settings-page :deep(.field.inline) { margin-inline:0; }
.settings-page :deep(.field.inline .control:has(> .switch)) { padding-inline-end:9px; }
.settings-page :deep(.seg) { padding-inline:4px; }
.settings-page :deep(.seg .thumb) { left:4px; width:calc((100% - 8px) / var(--n)); }
.settings-toolbar { display:grid; grid-template-columns:minmax(0,1fr) auto; align-items:center; gap:12px 14px; width:100%; padding:10px 12px; border:1px solid var(--border); border-radius:14px; background:linear-gradient(145deg,color-mix(in srgb,var(--rome-glass) 92%,transparent),color-mix(in srgb,var(--surface) 78%,transparent)); box-shadow:var(--card-highlight),0 12px 30px -28px var(--accent-glow,color-mix(in srgb,var(--accent) 35%,transparent)); backdrop-filter:blur(18px) saturate(1.08); -webkit-backdrop-filter:blur(18px) saturate(1.08); }
.search-wrap { width:100%; min-width:0; max-width:none; }
.search-wrap :deep(.sf) { height:34px; border-radius:10px; padding:0 7px 0 11px; }
.mode-switch { display:inline-grid; grid-template-columns:repeat(2,minmax(0,1fr)); align-items:center; gap:2px; height:34px; min-width:244px; padding:3px; border-radius:10px; background:var(--surface-sunken); box-shadow:inset 0 0 0 .5px var(--border); }
.mode-switch button { min-height:28px; height:28px; padding:0 12px; border-radius:7px; color:var(--text-2); font-size:12px; font-weight:500; white-space:nowrap; transition:background .15s,color .15s,box-shadow .15s; }
.mode-switch button:hover { color:var(--text); }
.mode-switch button.on { background:var(--surface-solid); color:var(--text); box-shadow:0 1px 3px rgb(15 23 42 / 10%),0 0 0 0.5px var(--border); font-weight:600; }
.layout { display:grid; grid-template-columns:228px minmax(0,1fr); gap:24px; align-items:start; scroll-padding-top:calc(22px + env(safe-area-inset-top)); }
.nav { position:sticky; top:max(12px,env(safe-area-inset-top)); display:flex; flex-direction:column; gap:8px; padding:12px 8px; border:1px solid var(--border); border-radius:16px; background:linear-gradient(145deg,color-mix(in srgb,var(--rome-glass) 92%,transparent),color-mix(in srgb,var(--surface) 72%,transparent)); box-shadow:var(--card-highlight),0 14px 36px -28px var(--accent-glow,color-mix(in srgb,var(--accent) 35%,transparent)); backdrop-filter:blur(22px) saturate(1.1); -webkit-backdrop-filter:blur(22px) saturate(1.1); }
.ng { display:flex; flex-direction:column; gap:2px; padding:4px 0; }
.ng + .ng { border-top:.5px solid var(--hairline); padding-top:10px; }
.ngt { display:flex; align-items:center; gap:7px; padding:0 10px 5px; font-size:11px; font-weight:600; letter-spacing:.01em; color:var(--text-2); }
.ngt svg { width:13px; height:13px; color:var(--accent); }
.nav button { position:relative; display:flex; align-items:center; gap:9px; min-height:36px; padding:0 10px 0 12px; border-radius:10px; text-align:left; font-size:12.5px; color:var(--text-2); white-space:nowrap; transition:background .15s,color .15s; }
.nav button:hover { background:var(--fill-3); color:var(--text); }
.nav button.on { background:var(--accent-soft); color:var(--accent); font-weight:600; }
.nav button.on::before { content:''; position:absolute; left:0; top:7px; bottom:7px; width:2.5px; border-radius:0 999px 999px 0; background:var(--accent); }
.nav-icon { display:inline-flex; align-items:center; justify-content:center; width:20px; height:20px; flex:0 0 20px; border-radius:6px; color:currentColor; background:transparent; opacity:.8; transition:opacity .15s,color .15s; }
.nav-icon svg { width:14px; height:14px; }
.nav button:hover .nav-icon,
.nav button.on .nav-icon { color:currentColor; background:transparent; opacity:1; }
.secs { display:flex; flex-direction:column; gap:18px; min-width:0; }
.anchor,.sub-anchor { scroll-margin-top:calc(22px + env(safe-area-inset-top)); }
.bundle { display:flex; flex-direction:column; gap:14px; }
.jump { display:inline-flex; align-items:center; gap:2px; min-height:28px; font-size:12px; color:var(--text); white-space:nowrap; }
.jump svg { width:13px; height:13px; }
.empty-state { display:flex; flex-direction:column; align-items:center; justify-content:center; min-height:280px; padding:36px 20px; border:1px solid var(--border); border-radius:16px; background:color-mix(in srgb,var(--surface) 84%,transparent); text-align:center; }
.empty-state > svg { width:28px; height:28px; color:var(--accent); }
.empty-state h3 { margin:13px 0 4px; color:var(--text); font-size:16px; }
.empty-state p { margin:0; color:var(--text-3); font-size:12.5px; }
.clear-search { min-height:34px; margin-top:18px; padding:0 14px; border:.5px solid var(--accent-line); border-radius:999px; color:var(--text); background:var(--accent-soft); font-size:12px; }
.clear-search:hover { background:color-mix(in srgb,var(--accent-soft) 78%,var(--accent)); }
.secs :deep(.sec) { border-radius:16px; background:linear-gradient(145deg,color-mix(in srgb,var(--rome-glass) 94%,transparent),color-mix(in srgb,var(--surface) 86%,transparent)); box-shadow:var(--card-highlight),inset 0 0 0 .5px color-mix(in srgb,var(--border) 90%,transparent),0 12px 32px -28px var(--accent-glow,color-mix(in srgb,var(--accent) 42%,transparent)); backdrop-filter:blur(18px) saturate(1.06); -webkit-backdrop-filter:blur(18px) saturate(1.06); }
.secs :deep(.head) { padding:19px 22px 7px; }
.secs :deep(.head h3) { font-size:15px; letter-spacing:-.015em; }
.secs :deep(.desc) { max-width:700px; line-height:1.55; }
.secs :deep(.body) { padding:7px 22px 15px; }
.secs :deep(.field.inline) { min-height:52px; padding:10px 0; }
.secs :deep(.inline .label) { font-size:13.5px; }
.secs :deep(.foot) { padding:11px 17px; border-radius:0 0 16px 16px; }
.mobile-nav { display:none; }
.mobile-group { display:flex; align-items:center; gap:8px; min-width:max-content; }
.mobile-group-label { position:sticky; left:0; z-index:1; padding:0 4px; color:var(--text-3); font-size:11px; font-weight:650; white-space:nowrap; }
.mobile-pill { min-height:38px; padding:0 13px; border:1px solid var(--border); border-radius:999px; color:var(--text-2); background:color-mix(in srgb,var(--surface-solid) 86%,transparent); font-size:12px; font-weight:500; white-space:nowrap; transition:background .15s,color .15s,border-color .15s,box-shadow .15s; }
.mobile-pill:hover { color:var(--text); border-color:var(--accent-line); }
.mobile-pill.on { border:1px solid var(--accent-line); color:var(--accent); background:var(--accent-soft); font-weight:600; box-shadow:none; }
.layout,.settings-toolbar { --text-3:var(--text-2); overflow-wrap:anywhere; }
.secs :deep(.disclosure .summary) { white-space:normal; }
.secs :deep(.choices) { display:grid; gap:8px; margin-block:8px 12px; }
.secs :deep(.retry-choices) { grid-template-columns:repeat(3,minmax(0,1fr)); }
.secs :deep(.guard-choices) { grid-template-columns:repeat(4,minmax(0,1fr)); }
.secs :deep(.choices button) { min-width:0; min-height:38px; padding:8px 14px; border-radius:12px; border:1px solid var(--border); color:var(--text); background:var(--fill-3); font-size:13px; }
.secs :deep(.choices button[aria-pressed="true"]) { color:var(--rome-primary-contrast); background:var(--rome-primary-solid); font-weight:600; }
.secs :deep(.choices button:hover) { border-color:var(--accent); }
.secs :deep(.strategy-note) { margin:8px 0 12px; padding:9px 12px; border:1px solid var(--accent-line); border-radius:14px; background:color-mix(in srgb,var(--accent-soft) 72%,transparent); color:var(--text-2); font-size:13px; line-height:1.5; }
@media (prefers-reduced-transparency:reduce) { .settings-toolbar,.nav { background:var(--surface-solid); backdrop-filter:none; -webkit-backdrop-filter:none; } .secs :deep(.sec),.secs :deep(.body),.secs :deep(.foot),.empty-state { background:var(--surface-solid); backdrop-filter:none; -webkit-backdrop-filter:none; } }
@container (max-width:850px) {
  .settings-toolbar { grid-template-columns:minmax(0,1fr); align-items:stretch; }
  .search-wrap { width:100%; min-width:0; max-width:none; }
  .mode-switch { align-self:flex-start; }
  .layout { grid-template-columns:minmax(0,1fr); gap:14px; }
  .nav { position:static; padding:0; border:0; border-radius:0; background:transparent; box-shadow:none; backdrop-filter:none; -webkit-backdrop-filter:none; }
  .ng { display:none; }
  .mobile-nav { display:flex; gap:10px; width:100%; min-width:0; max-width:100%; padding:2px 0 4px; overflow-x:auto; overscroll-behavior-x:contain; scrollbar-width:none; -webkit-overflow-scrolling:touch; touch-action:pan-x; }
  .mobile-nav::-webkit-scrollbar { display:none; }
  .mobile-group { flex:0 0 auto; }
  .mobile-group + .mobile-group { padding-left:10px; border-left:1px solid var(--hairline); }
  .mobile-group-label { display:none; }
}
@media (max-width:520px) {
  .settings-toolbar { padding:10px; }
  .mode-switch { width:100%; min-width:0; }
  .mode-switch button { flex:1 1 0; padding-inline:4px; min-height:28px; height:28px; }
  .secs :deep(.retry-choices) { grid-template-columns:repeat(2,minmax(0,1fr)); }
  .secs :deep(.guard-choices) { grid-template-columns:repeat(2,minmax(0,1fr)); }
  .secs :deep(.head),.secs :deep(.body) { padding-inline:16px; }
}
@media (max-width: 480px) {
  .secs :deep(.retry-choices),.secs :deep(.guard-choices) { grid-template-columns:1fr; }
}
</style>
