<script setup lang="ts">
import { computed, nextTick, onMounted, ref, watch } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { ArrowUpRight, Bell, ChartNoAxesCombined, Globe2, KeyRound, Network, Settings2, ShieldAlert, ShieldCheck, Sparkles, Timer, ToggleRight, UsersRound, Webhook } from '@lucide/vue'
import { goPage } from '@/links'
import Page from '@/components/ui/Page.vue'
import SearchField from '@/components/ui/SearchField.vue'
import FieldsSection from './FieldsSection.vue'
import PresetsCard from './PresetsCard.vue'
import RetrySection from './RetrySection.vue'
import CooldownSection from './CooldownSection.vue'
import ApiKeyGuardSection from './ApiKeyGuardSection.vue'
import NotificationSection from './NotificationSection.vue'
import ChannelSwitchesSection from './ChannelSwitchesSection.vue'
import WebUiSection from './WebUiSection.vue'
import RuntimeCard from './RuntimeCard.vue'
import AppearanceSection from './AppearanceSection.vue'
import { AFFINITY_FIELDS, API_KEY_CONCURRENCY_FIELDS, CCH_FIELDS, CONCURRENCY_FIELDS, QUOTA_MONITOR_FIELDS, SCORING_FIELDS, TIMEOUT_FIELDS, WEBSOCKET_FIELDS, type FieldDef } from './fields'

type NavIcon = typeof Settings2
type SectionId = 'appearance' | 'retry-timeouts' | 'channel-switches' | 'quota' | 'notifications' | 'webui' | 'cooldown' | 'scoring' | 'affinity' | 'cch' | 'concurrency' | 'apikey' | 'keyguard' | 'websocket'
type NavItem = { id: SectionId; label: string; icon: NavIcon }
type NavGroup = { group: string; icon: NavIcon; items: NavItem[] }
type SectionMeta = { id: SectionId; label: string; description: string; keywords: string; advanced?: boolean }
type RouteTarget = { id: SectionId; anchorId: string }

const ADVANCED_IDS: SectionId[] = ['cooldown', 'scoring', 'affinity', 'cch', 'concurrency', 'apikey', 'keyguard', 'websocket']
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
} satisfies Partial<Record<SectionId, string>>
const SECTION_META: SectionMeta[] = [
  { id: 'appearance', label: '界面外观与预设', description: '明暗模式、主题配色与设置预设。', keywords: '外观 界面 配色 主题 颜色 明暗 深色 浅色 自动 预设 palette appearance' },
  { id: 'retry-timeouts', label: '重试与超时', description: '瞬时错误重试、授权修复、连接和响应等待上限。', keywords: `重试 加试 错误 过载 失败 授权 修复 等待 超时 timeout 连接 首字 空闲 总时长 上传速率 retry ${FIELD_SEARCH['retry-timeouts']}` },
  { id: 'channel-switches', label: '渠道开关', description: '控制渠道故障转移、健康检查和请求路由开关。', keywords: '渠道 开关 切换 故障转移 健康 route channel' },
  { id: 'quota', label: '额度监控', description: '监控 OAuth 账户额度并在接近阈值时自动暂停。', keywords: `额度 用量 OAuth 账户 监控 阈值 检查间隔 暂停 quota limit ${FIELD_SEARCH.quota}` },
  { id: 'notifications', label: '通知', description: '管理系统事件和运行异常的通知方式。', keywords: '通知 告警 消息 事件 notification alert' },
  { id: 'webui', label: '网页控制台与运行状态', description: '控制台偏好、运行状态和诊断信息。', keywords: '网页 控制台 运行状态 状态 诊断 WebUI web ui runtime' },
  { id: 'cooldown', label: '错误冷却', description: '错误渠道的冷却时间和恢复策略。', keywords: '错误 冷却 恢复 暂停 cooldown', advanced: true },
  { id: 'scoring', label: '渠道评分', description: 'Smart 负载均衡使用的成功率、速度和探索参数。', keywords: `渠道 评分 Smart 成功率 速度 平滑 统计窗口 惩罚 探索 scoring ${FIELD_SEARCH.scoring}`, advanced: true },
  { id: 'affinity', label: '会话亲和', description: '让同一会话尽量继续使用上次的渠道。', keywords: `会话 亲和 绑定 缓存 ttl affinity session ${FIELD_SEARCH.affinity}`, advanced: true },
  { id: 'cch', label: 'CCH 伪装', description: 'Claude Code 风格校验头的发送方式。', keywords: `CCH Claude Code 伪装 校验头 动态 cch ${FIELD_SEARCH.cch}`, advanced: true },
  { id: 'concurrency', label: '渠道并发', description: '限制每个上游渠道的并发请求与排队。', keywords: `渠道 并发 排队 等待 上限 concurrency queue ${FIELD_SEARCH.concurrency}`, advanced: true },
  { id: 'apikey', label: 'API Key 限流', description: '设置下游 API Key 的默认并发和排队限制。', keywords: `API Key key 限流 并发 排队 等待 apikey ${FIELD_SEARCH.apikey}`, advanced: true },
  { id: 'keyguard', label: 'API Key 异常保护', description: '识别异常 API Key 行为并保护网关。', keywords: 'API Key 异常 保护 风控 keyguard', advanced: true },
  { id: 'websocket', label: 'OpenAI WebSocket', description: '配置 OpenAI Responses 请求的上游 WebSocket 连接方式。', keywords: `OpenAI Responses WebSocket websocket 上游 连接 ${FIELD_SEARCH.websocket}`, advanced: true },
]
const NAV: NavGroup[] = [
  { group: '常用设置', icon: Settings2, items: [{ id: 'appearance', label: '界面外观', icon: Sparkles }, { id: 'retry-timeouts', label: '重试与超时', icon: Timer }, { id: 'channel-switches', label: '渠道开关', icon: ToggleRight }, { id: 'quota', label: '额度监控', icon: ShieldCheck }, { id: 'notifications', label: '通知', icon: Bell }, { id: 'webui', label: '网页控制台', icon: Globe2 }] },
  { group: '高级设置', icon: Settings2, items: [{ id: 'cooldown', label: '错误冷却', icon: Timer }, { id: 'scoring', label: '渠道评分', icon: ChartNoAxesCombined }, { id: 'affinity', label: '会话亲和', icon: UsersRound }, { id: 'cch', label: 'CCH 伪装', icon: Sparkles }, { id: 'concurrency', label: '渠道并发', icon: Network }, { id: 'apikey', label: 'API Key 限流', icon: KeyRound }, { id: 'keyguard', label: 'API Key 异常保护', icon: ShieldAlert }, { id: 'websocket', label: 'OpenAI WebSocket', icon: Webhook }] },
]

const route = useRoute()
const router = useRouter()
const searchQuery = ref('')
const active = ref<SectionId>('appearance')
const refreshKey = ref(0)
const showAdvanced = ref(false)
const navButtonRefs = new Map<SectionId, HTMLElement>()
const normalizedQuery = computed(() => searchQuery.value.trim().toLocaleLowerCase())
const availableSectionIds = computed<SectionId[]>(() => normalizedQuery.value ? SECTION_META.map(section => section.id) : SECTION_META.filter(section => showAdvanced.value || !section.advanced).map(section => section.id))
const renderedSectionIds = computed<SectionId[]>(() => {
  if (normalizedQuery.value) {
    const terms = normalizedQuery.value.split(/\s+/).filter(Boolean)
    return SECTION_META.filter(section => {
      const haystack = [section.label, section.description, section.keywords].join(' ').toLocaleLowerCase()
      return terms.every(term => haystack.includes(term))
    }).map(section => section.id)
  }
  return availableSectionIds.value.includes(active.value) ? [active.value] : [availableSectionIds.value[0] || 'appearance']
})
const sectionAliases: Record<string, SectionId> = { retry: 'retry-timeouts', timeouts: 'retry-timeouts', runtime: 'webui' }
const sectionAnchors: Record<string, string> = { retry: 'set-retry', timeouts: 'set-timeouts', runtime: 'set-runtime' }
const groupSearchText = (id: SectionId): string => SECTION_META.find(section => section.id === id)?.keywords || ''
function isAvailable(id: SectionId): boolean { return availableSectionIds.value.includes(id) }
function isRendered(id: SectionId): boolean { return renderedSectionIds.value.includes(id) }
function hasVisibleItems(items: NavItem[]): boolean { return items.some(item => isAvailable(item.id)) }
function queryString(value: unknown): string { return Array.isArray(value) ? String(value[0] || '') : String(value || '') }
function resolveRouteSection(value: unknown): RouteTarget | undefined {
  const raw = queryString(value)
  const mapped = sectionAliases[raw] || raw
  if (!SECTION_META.some(section => section.id === mapped)) return undefined
  return { id: mapped as SectionId, anchorId: sectionAnchors[raw] || 'set-' + mapped }
}
function setNavButtonRef(id: SectionId, element: unknown): void {
  if (element instanceof HTMLElement) navButtonRefs.set(id, element)
  else navButtonRefs.delete(id)
}
function scrollActiveNavButton(): void {
  void nextTick(() => navButtonRefs.get(active.value)?.scrollIntoView({ block: 'nearest', inline: 'center' }))
}
function scrollToSection(id: SectionId, smooth = true, anchorId = 'set-' + id): void { if (typeof document === 'undefined') return; window.setTimeout(() => document.getElementById(anchorId)?.scrollIntoView({ behavior: smooth ? 'smooth' : 'auto', block: 'start' }), 0) }
function selectSection(id: SectionId): void {
  searchQuery.value = ''
  if (ADVANCED_IDS.includes(id)) showAdvanced.value = true
  active.value = id
  if (queryString(route.query.section) !== id) void router.replace({ query: { ...route.query, section: id } })
  scrollActiveNavButton()
  scrollToSection(id)
}
function applyRouteSection(value: unknown): void {
  const target = resolveRouteSection(value)
  searchQuery.value = ''
  if (!target) {
    active.value = 'appearance'
    scrollActiveNavButton()
    return
  }
  if (ADVANCED_IDS.includes(target.id)) showAdvanced.value = true
  active.value = target.id
  scrollActiveNavButton()
  scrollToSection(target.id, false, target.anchorId)
}
function setAdvanced(value: boolean): void { showAdvanced.value = value; if (!value && ADVANCED_IDS.includes(active.value)) selectSection('appearance') }
function onPresetApplied(_paths: string[]): void { refreshKey.value += 1 }
watch(() => route.query.section, applyRouteSection, { immediate: true })
watch(showAdvanced, value => { try { window.localStorage.setItem('sparrow.settings.advanced', String(value)) } catch { /* localStorage unavailable */ } })
watch(normalizedQuery, value => {
  if (value) {
    if (renderedSectionIds.value.length && !isRendered(active.value)) {
      active.value = renderedSectionIds.value[0]
      scrollActiveNavButton()
    }
  } else if (!availableSectionIds.value.includes(active.value)) {
    active.value = availableSectionIds.value[0] || 'appearance'
    scrollActiveNavButton()
  }
})
onMounted(() => { try { showAdvanced.value = window.localStorage.getItem('sparrow.settings.advanced') === 'true' } catch { showAdvanced.value = false }; applyRouteSection(route.query.section) })
</script>

<template>
  <Page title="系统设置" subtitle="网关的运行参数。每组单独保存，修改后立即生效，无需重启。" width="normal">
    <template #toolbar><div class="settings-toolbar"><div class="search-wrap"><SearchField v-model="searchQuery" placeholder="搜索设置项（如：超时、重试、额度、配色、通知）…" width="100%" /></div><div class="mode-switch" role="group" aria-label="设置显示范围"><button type="button" :class="{ on: !showAdvanced }" :aria-pressed="!showAdvanced" @click="setAdvanced(false)">仅常用（6）</button><button type="button" :class="{ on: showAdvanced }" :aria-pressed="showAdvanced" @click="setAdvanced(true)">全部设置（14） · 高级（8）</button></div></div></template>
    <div class="layout">
      <nav class="nav" aria-label="设置分组"><div v-for="g in NAV" v-show="hasVisibleItems(g.items)" :key="g.group" class="ng"><div class="ngt"><component :is="g.icon" /><span>{{ g.group }}</span></div><button v-for="it in g.items" v-show="isAvailable(it.id)" :key="it.id" type="button" :ref="element => setNavButtonRef(it.id, element)" :class="{ on: active === it.id }" :aria-current="active === it.id ? 'true' : undefined" @click="selectSection(it.id)"><span class="nav-icon"><component :is="it.icon" /></span><span>{{ it.label }}</span></button></div></nav>
      <div v-show="renderedSectionIds.length" class="secs">
        <div v-show="isRendered('appearance')" id="set-appearance" data-sec="appearance" class="anchor bundle"><AppearanceSection /><PresetsCard @applied="onPresetApplied" /></div>
        <div v-if="isRendered('retry-timeouts')" id="set-retry-timeouts" data-sec="retry-timeouts" class="anchor bundle"><div id="set-retry" data-sec="retry" class="sub-anchor"><RetrySection :key="'retry-' + refreshKey" /></div><div id="set-timeouts" data-sec="timeouts" class="sub-anchor"><FieldsSection :key="'timeouts-' + refreshKey" path="/settings/timeouts" title="超时" description="向上游发请求时的各类等待上限，单位为秒，均需为正整数。" :fields="TIMEOUT_FIELDS" :group-search-text="groupSearchText('retry-timeouts')" :filter-query="searchQuery" /></div></div>
        <div v-if="isRendered('channel-switches')" id="set-channel-switches" data-sec="channel-switches" class="anchor"><ChannelSwitchesSection /></div>
        <div v-if="isRendered('quota')" id="set-quota" data-sec="quota" class="anchor"><FieldsSection :key="'quota-' + refreshKey" path="/settings/quota-monitor" title="OAuth 额度监控" description="自动在额度快用完时暂停账号，避免请求失败或产生额外费用。默认关闭。" :fields="QUOTA_MONITOR_FIELDS" :group-search-text="groupSearchText('quota')" :filter-query="searchQuery"><template #actions><button type="button" class="jump" @click="goPage('/oauth')">OAuth 账户 <ArrowUpRight /></button></template></FieldsSection></div>
        <div v-if="isRendered('notifications')" id="set-notifications" data-sec="notifications" class="anchor"><NotificationSection /></div>
        <div v-if="isRendered('webui')" id="set-webui" data-sec="webui" class="anchor bundle"><WebUiSection /><div id="set-runtime" data-sec="runtime" class="sub-anchor"><RuntimeCard /></div></div>
        <div v-if="isRendered('cooldown')" id="set-cooldown" data-sec="cooldown" class="anchor"><CooldownSection :key="'cooldown-' + refreshKey" /></div>
        <div v-if="isRendered('scoring')" id="set-scoring" data-sec="scoring" class="anchor"><FieldsSection :key="'scoring-' + refreshKey" path="/settings/scoring" title="渠道评分" description="负载均衡为「Smart」模式时，按各渠道最近的成功率和速度打分排序。一般保持默认即可。" :fields="SCORING_FIELDS" :group-search-text="groupSearchText('scoring')" :filter-query="searchQuery"><template #actions><button type="button" class="jump" @click="goPage('/routing')">负载均衡 <ArrowUpRight /></button></template></FieldsSection></div>
        <div v-if="isRendered('affinity')" id="set-affinity" data-sec="affinity" class="anchor"><FieldsSection :key="'affinity-' + refreshKey" path="/settings/affinity" title="会话亲和" description="让同一会话尽量落在同一渠道，提高缓存命中、减少费用。" :fields="AFFINITY_FIELDS" :group-search-text="groupSearchText('affinity')" :filter-query="searchQuery" /></div>
        <div v-if="isRendered('cch')" id="set-cch" data-sec="cch" class="anchor"><FieldsSection :key="'cch-' + refreshKey" path="/settings/cch" title="CCH 伪装" description="向 Claude 上游发送 Claude Code 风格的校验头。只在上游要求时开启。" :fields="CCH_FIELDS" :group-search-text="groupSearchText('cch')" :filter-query="searchQuery" /></div>
        <div v-if="isRendered('concurrency')" id="set-concurrency" data-sec="concurrency" class="anchor"><FieldsSection :key="'concurrency-' + refreshKey" path="/settings/concurrency" title="渠道并发" description="限制每个上游渠道同时处理的请求数，避免把单个账号或渠道打满。" :fields="CONCURRENCY_FIELDS" :group-search-text="groupSearchText('concurrency')" :filter-query="searchQuery"><template #actions><button type="button" class="jump" @click="goPage('/channels')">API 渠道 <ArrowUpRight /></button></template></FieldsSection></div>
        <div v-if="isRendered('apikey')" id="set-apikey" data-sec="apikey" class="anchor"><FieldsSection :key="'apikey-' + refreshKey" path="/settings/api-key-concurrency" title="API Key 限流" description="限制每个下游 API Key 的并发与排队。这里是默认值，单个 Key 可以在 Key 详情里单独设置。" :fields="API_KEY_CONCURRENCY_FIELDS" :group-search-text="groupSearchText('apikey')" :filter-query="searchQuery"><template #actions><button type="button" class="jump" @click="goPage('/keys')">下游 API Key <ArrowUpRight /></button></template></FieldsSection></div>
        <div v-if="isRendered('keyguard')" id="set-keyguard" data-sec="keyguard" class="anchor"><ApiKeyGuardSection /></div>
        <div v-if="isRendered('websocket')" id="set-websocket" data-sec="websocket" class="anchor"><FieldsSection :key="'websocket-' + refreshKey" path="/settings/openai-websocket" title="OpenAI WebSocket" description="OpenAI Responses 接口的上游连接方式。" :fields="WEBSOCKET_FIELDS" :group-search-text="groupSearchText('websocket')" :filter-query="searchQuery" /></div>
      </div>
      <div v-if="!renderedSectionIds.length" class="empty-state" role="status"><Settings2 /><h3>没有找到匹配的设置</h3><p>试试搜索“超时”“额度”或“通知”，也可以查看全部设置。</p><button type="button" class="clear-search" @click="searchQuery = ''">清空搜索</button></div>
    </div>
  </Page>
</template>

<style scoped>
.settings-toolbar { display:flex; align-items:center; justify-content:space-between; gap:14px 20px; width:100%; padding:11px 13px; border:.5px solid color-mix(in srgb,var(--border) 82%,transparent); border-radius:18px; background:linear-gradient(145deg,color-mix(in srgb,var(--rome-glass) 92%,transparent),color-mix(in srgb,var(--surface) 78%,transparent)); box-shadow:var(--card-highlight),0 12px 30px -28px var(--accent-glow,color-mix(in srgb,var(--accent) 35%,transparent)); backdrop-filter:blur(18px) saturate(1.08); -webkit-backdrop-filter:blur(18px) saturate(1.08); }
.search-wrap { flex:1 1 420px; min-width:220px; max-width:580px; }
.mode-switch { display:inline-flex; align-items:center; gap:3px; flex:0 0 auto; padding:3px; border-radius:999px; background:color-mix(in srgb,var(--fill-3) 78%,transparent); }
.mode-switch button { min-height:30px; padding:0 12px; border-radius:999px; color:var(--text-2); font-size:12px; white-space:nowrap; transition:background .15s,color .15s,box-shadow .15s; }
.mode-switch button:hover { color:var(--text); }
.mode-switch button.on { background:var(--accent-soft); color:var(--accent); box-shadow:inset 0 0 0 .5px color-mix(in srgb,var(--accent) 20%,transparent); font-weight:600; }
.layout { display:grid; grid-template-columns:206px minmax(0,1fr); gap:24px; align-items:start; scroll-padding-top:calc(22px + env(safe-area-inset-top)); }
.nav { position:sticky; top:max(12px,env(safe-area-inset-top)); display:flex; flex-direction:column; gap:8px; padding:12px 8px; border:.5px solid color-mix(in srgb,var(--border) 82%,transparent); border-radius:20px; background:linear-gradient(145deg,color-mix(in srgb,var(--rome-glass) 92%,transparent),color-mix(in srgb,var(--surface) 72%,transparent)); box-shadow:var(--card-highlight),0 14px 36px -28px var(--accent-glow,color-mix(in srgb,var(--accent) 35%,transparent)); backdrop-filter:blur(22px) saturate(1.1); -webkit-backdrop-filter:blur(22px) saturate(1.1); }
.ng { display:flex; flex-direction:column; gap:2px; padding:4px 0; }
.ng + .ng { border-top:.5px solid var(--hairline); padding-top:10px; }
.ngt { display:flex; align-items:center; gap:7px; padding:0 10px 5px; font-size:11px; font-weight:600; letter-spacing:.01em; color:var(--text-2); }
.ngt svg { width:13px; height:13px; color:var(--accent); }
.nav button { display:flex; align-items:center; gap:9px; min-height:36px; padding:0 10px; border-radius:var(--radius-sm); text-align:left; font-size:12.5px; color:var(--text-2); white-space:nowrap; transition:background .15s,color .15s; }
.nav button:hover { background:var(--fill-3); color:var(--text); }
.nav button.on { background:var(--rome-primary-solid); color:var(--rome-primary-contrast); font-weight:600; box-shadow:inset 0 0 0 .5px color-mix(in srgb,var(--rome-primary-contrast) 18%,transparent); }
.nav-icon { display:inline-flex; align-items:center; justify-content:center; width:22px; height:22px; flex:0 0 22px; border-radius:7px; color:var(--text-2); background:color-mix(in srgb,var(--fill-3) 78%,transparent); }
.nav-icon svg { width:13px; height:13px; }
.nav button.on .nav-icon { color:var(--accent); background:color-mix(in srgb,var(--accent-soft) 82%,var(--surface)); }
.secs { display:flex; flex-direction:column; gap:18px; min-width:0; }
.anchor,.sub-anchor { scroll-margin-top:calc(22px + env(safe-area-inset-top)); }
.bundle { display:flex; flex-direction:column; gap:14px; }
.jump { display:inline-flex; align-items:center; gap:2px; min-height:28px; font-size:12px; color:var(--accent); white-space:nowrap; }
.jump svg { width:13px; height:13px; }
.empty-state { display:flex; flex-direction:column; align-items:center; justify-content:center; min-height:280px; padding:36px 20px; border:.5px solid var(--border); border-radius:20px; background:color-mix(in srgb,var(--surface) 84%,transparent); text-align:center; }
.empty-state > svg { width:28px; height:28px; color:var(--accent); }
.empty-state h3 { margin:13px 0 4px; color:var(--text); font-size:16px; }
.empty-state p { margin:0; color:var(--text-3); font-size:12.5px; }
.clear-search { min-height:34px; margin-top:18px; padding:0 14px; border:.5px solid var(--accent-line); border-radius:999px; color:var(--accent); background:var(--accent-soft); font-size:12px; }
.clear-search:hover { background:color-mix(in srgb,var(--accent-soft) 78%,var(--accent)); }
.secs :deep(.sec) { border-radius:20px; background:linear-gradient(145deg,color-mix(in srgb,var(--rome-glass) 94%,transparent),color-mix(in srgb,var(--surface) 86%,transparent)); box-shadow:var(--card-highlight),inset 0 0 0 .5px color-mix(in srgb,var(--border) 90%,transparent),0 12px 32px -28px var(--accent-glow,color-mix(in srgb,var(--accent) 42%,transparent)); backdrop-filter:blur(18px) saturate(1.06); -webkit-backdrop-filter:blur(18px) saturate(1.06); }
.secs :deep(.head) { padding:19px 22px 7px; }
.secs :deep(.head h3) { font-size:15px; letter-spacing:-.015em; }
.secs :deep(.desc) { max-width:700px; line-height:1.55; }
.secs :deep(.body) { padding:7px 22px 15px; }
.secs :deep(.field.inline) { min-height:52px; padding:10px 0; }
.secs :deep(.inline .label) { font-size:13.5px; }
.secs :deep(.foot) { padding:11px 17px; border-radius:0 0 20px 20px; }
@media (max-width:960px) { .settings-toolbar { align-items:stretch; flex-direction:column; } .search-wrap { flex:0 0 auto; min-width:0; max-width:none; } .mode-switch { align-self:flex-start; } .layout { grid-template-columns:minmax(0,1fr); gap:14px; } .nav { position:sticky; top:env(safe-area-inset-top); z-index:4; flex-direction:row; flex-wrap:nowrap; align-items:center; gap:6px; padding:8px 10px; overflow-x:auto; scrollbar-width:none; background:color-mix(in srgb,var(--rome-glass) 94%,var(--bg)); backdrop-filter:blur(16px); -webkit-backdrop-filter:blur(16px); border:.5px solid color-mix(in srgb,var(--border) 82%,transparent); border-radius:16px; } .nav::-webkit-scrollbar { display:none; } .ng { display:contents; } .ng + .ng { border-top:0; padding-top:0; } .ngt { display:none; } .nav button { min-height:34px; flex:0 0 auto; background:var(--fill-3); border-radius:999px; padding:0 12px; } .nav-icon { display:none; } .anchor,.sub-anchor { scroll-margin-top:calc(72px + env(safe-area-inset-top)); } }
@media (max-width:520px) { .settings-toolbar { padding:10px; } .mode-switch { width:100%; } .mode-switch button { flex:1 1 0; } }
@media (prefers-reduced-transparency:reduce) { .settings-toolbar,.nav { background:var(--surface-solid); backdrop-filter:none; -webkit-backdrop-filter:none; } .secs :deep(.sec),.secs :deep(.body),.secs :deep(.foot),.empty-state { background:var(--surface-solid); backdrop-filter:none; -webkit-backdrop-filter:none; } }
</style>
