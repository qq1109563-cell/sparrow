<script setup lang="ts">
import { nextTick, onBeforeUnmount, onMounted, ref } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import {
  Activity, ArrowUpRight, Bell, ChartNoAxesCombined, Clock3, Gauge, Globe2, KeyRound, Layers3,
  Network, RotateCcw, Settings2, ShieldAlert, ShieldCheck, SlidersHorizontal, Sparkles,
  Timer, ToggleRight, UsersRound, Webhook,
} from '@lucide/vue'
import { goPage } from '@/links'
import Page from '@/components/ui/Page.vue'
import FieldsSection from './FieldsSection.vue'
import RetrySection from './RetrySection.vue'
import CooldownSection from './CooldownSection.vue'
import ApiKeyGuardSection from './ApiKeyGuardSection.vue'
import NotificationSection from './NotificationSection.vue'
import ChannelSwitchesSection from './ChannelSwitchesSection.vue'
import WebUiSection from './WebUiSection.vue'
import RuntimeCard from './RuntimeCard.vue'
import AppearanceSection from './AppearanceSection.vue'
import {
  AFFINITY_FIELDS,
  API_KEY_CONCURRENCY_FIELDS,
  CCH_FIELDS,
  CONCURRENCY_FIELDS,
  QUOTA_MONITOR_FIELDS,
  SCORING_FIELDS,
  TIMEOUT_FIELDS,
  WEBSOCKET_FIELDS,
} from './fields'

type NavIcon = typeof Settings2
type NavItem = { id: string; label: string; icon: NavIcon }
type NavGroup = { group: string; icon: NavIcon; items: NavItem[] }

const NAV: NavGroup[] = [
  {
    group: '界面',
    icon: Settings2,
    items: [
      { id: 'appearance', label: '界面外观', icon: Sparkles },
    ],
  },
  {
    group: '请求处理',
    icon: SlidersHorizontal,
    items: [
      { id: 'retry', label: '重试', icon: RotateCcw },
      { id: 'timeouts', label: '超时', icon: Clock3 },
      { id: 'cooldown', label: '错误冷却', icon: Timer },
    ],
  },
  {
    group: '调度',
    icon: Gauge,
    items: [
      { id: 'scoring', label: '渠道评分', icon: ChartNoAxesCombined },
      { id: 'affinity', label: '会话亲和', icon: UsersRound },
      { id: 'cch', label: 'CCH 伪装', icon: Sparkles },
      { id: 'channel-switches', label: '渠道开关', icon: ToggleRight },
    ],
  },
  {
    group: '并发与额度',
    icon: Layers3,
    items: [
      { id: 'concurrency', label: '渠道并发', icon: Network },
      { id: 'apikey', label: 'API Key 限流', icon: KeyRound },
      { id: 'keyguard', label: 'API Key 异常保护', icon: ShieldAlert },
      { id: 'quota', label: '额度监控', icon: ShieldCheck },
    ],
  },
  {
    group: '其他',
    icon: Settings2,
    items: [
      { id: 'notifications', label: '通知', icon: Bell },
      { id: 'websocket', label: 'OpenAI WebSocket', icon: Webhook },
      { id: 'webui', label: '网页控制台', icon: Globe2 },
      { id: 'runtime', label: '运行状态', icon: Activity },
    ],
  },
]

const route = useRoute()
const router = useRouter()
const active = ref('appearance')
const root = ref<HTMLElement | null>(null)

function scrollTo(id: string, smooth = true): void {
  const el = document.getElementById(`set-${id}`)
  if (!el) return
  active.value = id
  el.scrollIntoView({ behavior: smooth ? 'smooth' : 'auto', block: 'start' })
  // Keep the active pill visible when a deep link or a click targets a later section.
  nextTick(() => {
    const nav = root.value?.querySelector<HTMLElement>('.nav')
    const tab = nav?.querySelector<HTMLElement>('button.on')
    if (nav && tab && nav.scrollWidth > nav.clientWidth) {
      nav.scrollTo({ left: Math.max(0, tab.offsetLeft - (nav.clientWidth - tab.offsetWidth) / 2), behavior: smooth ? 'smooth' : 'auto' })
    }
  })
  if (route.query.section !== id) router.replace({ query: { ...route.query, section: id } })
}

let io: IntersectionObserver | null = null
onMounted(async () => {
  await nextTick()
  const sections = root.value?.querySelectorAll<HTMLElement>('[data-sec]') || []
  io = new IntersectionObserver(
    (entries) => {
      const visible = entries
        .filter(e => e.isIntersecting)
        .sort((a, b) => b.intersectionRatio - a.intersectionRatio)[0]
      if (visible) active.value = (visible.target as HTMLElement).dataset.sec || active.value
    },
    { rootMargin: '-12% 0px -62% 0px', threshold: [0, 0.2, 0.55, 0.9] },
  )
  sections.forEach((s) => io?.observe(s))
  const q = String(route.query.section || '')
  // Sections load independently; give them a moment to reach full height before jumping.
  if (q) window.setTimeout(() => scrollTo(q, false), 400)
})
onBeforeUnmount(() => io?.disconnect())
</script>

<template>
  <Page title="系统设置" subtitle="网关的运行参数。每组单独保存，修改后立即生效，无需重启。" width="normal">
    <div ref="root" class="layout">
      <nav class="nav" aria-label="设置分组">
        <div v-for="g in NAV" :key="g.group" class="ng">
          <div class="ngt"><component :is="g.icon" /><span>{{ g.group }}</span></div>
          <button v-for="it in g.items" :key="it.id" type="button" :class="{ on: active === it.id }" :aria-current="active === it.id ? 'true' : undefined" @click="scrollTo(it.id)">
            <span class="nav-icon"><component :is="it.icon" /></span>
            <span>{{ it.label }}</span>
          </button>
        </div>
      </nav>

      <div class="secs">
        <div id="set-appearance" data-sec="appearance" class="anchor"><AppearanceSection /></div>
        <div id="set-retry" data-sec="retry" class="anchor"><RetrySection /></div>
        <div id="set-timeouts" data-sec="timeouts" class="anchor">
          <FieldsSection path="/settings/timeouts" title="超时" description="向上游发请求时的各类等待上限，单位为秒，均需为正整数。" :fields="TIMEOUT_FIELDS" />
        </div>
        <div id="set-cooldown" data-sec="cooldown" class="anchor"><CooldownSection /></div>
        <div id="set-scoring" data-sec="scoring" class="anchor">
          <FieldsSection
            path="/settings/scoring"
            title="渠道评分"
            description="负载均衡为「Smart」模式时，按各渠道最近的成功率和速度打分排序。一般保持默认即可。"
            :fields="SCORING_FIELDS"
          >
            <template #actions>
              <button type="button" class="jump" @click="goPage('/routing')">负载均衡 <ArrowUpRight /></button>
            </template>
          </FieldsSection>
        </div>
        <div id="set-affinity" data-sec="affinity" class="anchor">
          <FieldsSection path="/settings/affinity" title="会话亲和" description="让同一会话尽量落在同一渠道，提高缓存命中、减少费用。" :fields="AFFINITY_FIELDS" />
        </div>
        <div id="set-cch" data-sec="cch" class="anchor">
          <FieldsSection path="/settings/cch" title="CCH 伪装" description="向 Claude 上游发送 Claude Code 风格的校验头。只在上游要求时开启。" :fields="CCH_FIELDS" />
        </div>
        <div id="set-channel-switches" data-sec="channel-switches" class="anchor"><ChannelSwitchesSection /></div>
        <div id="set-concurrency" data-sec="concurrency" class="anchor">
          <FieldsSection path="/settings/concurrency" title="渠道并发" description="限制每个上游渠道同时处理的请求数，避免把单个账号或渠道打满。" :fields="CONCURRENCY_FIELDS">
            <template #actions>
              <button type="button" class="jump" @click="goPage('/channels')">API 渠道 <ArrowUpRight /></button>
            </template>
          </FieldsSection>
        </div>
        <div id="set-apikey" data-sec="apikey" class="anchor">
          <FieldsSection
            path="/settings/api-key-concurrency"
            title="API Key 限流"
            description="限制每个下游 API Key 的并发与排队。这里是默认值，单个 Key 可以在 Key 详情里单独设置。"
            :fields="API_KEY_CONCURRENCY_FIELDS"
          >
            <template #actions>
              <button type="button" class="jump" @click="goPage('/keys')">下游 API Key <ArrowUpRight /></button>
            </template>
          </FieldsSection>
        </div>
        <div id="set-keyguard" data-sec="keyguard" class="anchor"><ApiKeyGuardSection /></div>
        <div id="set-quota" data-sec="quota" class="anchor">
          <FieldsSection
            path="/settings/quota-monitor"
            title="OAuth 额度监控"
            description="自动在额度快用完时暂停账号，避免请求失败或产生额外费用。默认关闭。"
            :fields="QUOTA_MONITOR_FIELDS"
          >
            <template #actions>
              <button type="button" class="jump" @click="goPage('/oauth')">OAuth 账户 <ArrowUpRight /></button>
            </template>
          </FieldsSection>
        </div>
        <div id="set-notifications" data-sec="notifications" class="anchor"><NotificationSection /></div>
        <div id="set-websocket" data-sec="websocket" class="anchor">
          <FieldsSection path="/settings/openai-websocket" title="OpenAI WebSocket" description="OpenAI Responses 接口的上游连接方式。" :fields="WEBSOCKET_FIELDS" />
        </div>
        <div id="set-webui" data-sec="webui" class="anchor"><WebUiSection /></div>
        <div id="set-runtime" data-sec="runtime" class="anchor"><RuntimeCard /></div>
      </div>
    </div>
  </Page>
</template>

<style scoped>
.layout {
  display: grid;
  grid-template-columns: 206px minmax(0, 1fr);
  gap: 24px;
  align-items: start;
  scroll-padding-top: calc(22px + env(safe-area-inset-top));
}
.nav {
  position: sticky;
  top: max(12px, env(safe-area-inset-top));
  display: flex;
  flex-direction: column;
  gap: 8px;
  padding: 12px 8px;
  border: 0.5px solid color-mix(in srgb, var(--border) 82%, transparent);
  border-radius: 20px;
  background: linear-gradient(145deg, color-mix(in srgb, var(--rome-glass) 92%, transparent), color-mix(in srgb, var(--surface) 72%, transparent));
  box-shadow: var(--card-highlight), 0 14px 36px -28px var(--accent-glow, color-mix(in srgb, var(--accent) 35%, transparent));
  backdrop-filter: blur(22px) saturate(1.1);
  -webkit-backdrop-filter: blur(22px) saturate(1.1);
}
.ng {
  display: flex;
  flex-direction: column;
  gap: 2px;
  padding: 4px 0;
}
.ng + .ng {
  border-top: 0.5px solid var(--hairline);
  padding-top: 10px;
}
.ngt {
  display: flex;
  align-items: center;
  gap: 7px;
  padding: 0 10px 5px;
  font-size: 11px;
  font-weight: 600;
  letter-spacing: 0.01em;
  color: var(--text-2);
}
.ngt svg {
  width: 13px;
  height: 13px;
  color: var(--accent);
}
.nav button {
  display: flex;
  align-items: center;
  gap: 9px;
  min-height: 36px;
  padding: 0 10px;
  border-radius: var(--radius-sm);
  text-align: left;
  font-size: 12.5px;
  color: var(--text-2);
  white-space: nowrap;
  transition: background 0.15s, color 0.15s;
}
.nav button:hover {
  background: var(--fill-3);
  color: var(--text);
}
.nav button.on {
  background: color-mix(in srgb, var(--rome-primary-solid) 24%, var(--accent-soft));
  color: var(--rome-primary-contrast);
  font-weight: 500;
  box-shadow: inset 0 0 0 0.5px color-mix(in srgb, var(--accent) 18%, transparent);
}
.nav-icon {
  display: inline-flex;
  align-items: center;
  justify-content: center;
  width: 22px;
  height: 22px;
  flex: 0 0 22px;
  border-radius: 7px;
  color: var(--text-2);
  background: color-mix(in srgb, var(--fill-3) 78%, transparent);
}
.nav-icon svg {
  width: 13px;
  height: 13px;
}
.nav button.on .nav-icon {
  color: var(--rome-primary-contrast);
  background: color-mix(in srgb, var(--rome-primary-solid) 62%, var(--surface));
}
.secs {
  display: flex;
  flex-direction: column;
  gap: 18px;
  min-width: 0;
}
.anchor {
  scroll-margin-top: calc(22px + env(safe-area-inset-top));
}
.jump {
  display: inline-flex;
  align-items: center;
  gap: 2px;
  min-height: 28px;
  font-size: 12px;
  color: var(--accent);
  white-space: nowrap;
}
.jump svg {
  width: 13px;
  height: 13px;
}

/* Keep each settings group close to the native iOS Settings rhythm while
   retaining the shared components and their existing save interactions. */
.secs :deep(.sec) {
  border-radius: 20px;
  background: linear-gradient(145deg, color-mix(in srgb, var(--rome-glass) 94%, transparent), color-mix(in srgb, var(--surface) 86%, transparent));
  box-shadow: var(--card-highlight), inset 0 0 0 0.5px color-mix(in srgb, var(--border) 90%, transparent), 0 12px 32px -28px var(--accent-glow, color-mix(in srgb, var(--accent) 42%, transparent));
  backdrop-filter: blur(18px) saturate(1.06);
  -webkit-backdrop-filter: blur(18px) saturate(1.06);
}
.secs :deep(.sec:hover) {
  border-color: color-mix(in srgb, var(--rome-primary-solid) 26%, var(--border));
}
.secs :deep(.head) {
  padding: 19px 22px 7px;
}
.secs :deep(.head h3) {
  font-size: 15px;
  letter-spacing: -0.015em;
}
.secs :deep(.desc) {
  max-width: 700px;
  line-height: 1.55;
}
.secs :deep(.body) {
  padding: 7px 22px 15px;
}
.secs :deep(.field.inline) {
  min-height: 52px;
  padding: 10px 0;
}
.secs :deep(.inline .label) {
  font-size: 13.5px;
}
.secs :deep(.foot) {
  padding: 11px 17px;
  border-radius: 0 0 20px 20px;
}
@container (max-width: 860px) {
  .layout {
    grid-template-columns: minmax(0, 1fr);
    gap: 14px;
  }
  .nav {
    position: sticky;
    top: env(safe-area-inset-top);
    z-index: 4;
    flex-direction: row;
    gap: 6px;
    margin: 0 -12px;
    padding: 8px 12px 9px;
    overflow-x: auto;
    scrollbar-width: none;
    background: color-mix(in srgb, var(--rome-glass) 92%, var(--bg));
    backdrop-filter: blur(16px);
    -webkit-backdrop-filter: blur(16px);
    border: 0;
    border-bottom: 0.5px solid var(--hairline);
    border-radius: 0 0 16px 16px;
    box-shadow: 0 10px 24px -22px var(--accent-glow, color-mix(in srgb, var(--accent) 50%, transparent));
  }
  .nav::-webkit-scrollbar {
    display: none;
  }
  .ng {
    flex-direction: row;
    gap: 4px;
    padding: 0;
  }
  .ng + .ng {
    border-top: 0;
    padding-top: 0;
  }
  .ngt {
    display: none;
  }
  .nav button {
    min-height: 36px;
    flex-shrink: 0;
    background: var(--fill-3);
    border-radius: 999px;
    padding: 0 12px;
  }
  .nav-icon {
    display: none;
  }
  .anchor {
    scroll-margin-top: calc(72px + env(safe-area-inset-top));
  }
}
@media (prefers-reduced-transparency: reduce) {
  .nav {
    background: var(--surface-solid);
    backdrop-filter: none;
    -webkit-backdrop-filter: none;
  }
  .secs :deep(.sec),
  .secs :deep(.body),
  .secs :deep(.foot) {
    background: var(--surface-solid);
    backdrop-filter: none;
    -webkit-backdrop-filter: none;
  }
}
</style>
