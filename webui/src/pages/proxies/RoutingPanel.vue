<script setup lang="ts">
import { computed, onMounted, ref, watch } from 'vue'
import { Plus, Trash2, TriangleAlert } from '@lucide/vue'
import { api } from '@/api/client'
import { openAccount, openChannel, openModel, openProxy } from '@/links'
import { catalog, channelName, refreshCatalog } from '@/stores/catalog'
import { toast } from '@/stores/ui'
import { errorDetail, errorTitle } from '@/utils/errors'
import Btn from '@/components/ui/Btn.vue'
import Card from '@/components/ui/Card.vue'
import Callout from '@/components/ui/Callout.vue'
import Disclosure from '@/components/ui/Disclosure.vue'
import Select from '@/components/ui/Select.vue'
import Skeleton from '@/components/ui/Skeleton.vue'
import Switch from '@/components/ui/Switch.vue'
import ProviderIcon from '@/components/ProviderIcon.vue'
import { channelProvider } from '@/utils/providers'
import { loadModelOptions } from '@/pages/keys/meta'
import { LEGACY_FUNCTIONS, PROVIDER_ROUTES, notifyProxiesChanged, proxyBus, targetLabel, type Proxy, type ProxyGroup, type Routing } from './meta'

type Section = 'accounts' | 'channels' | 'models'

const props = defineProps<{ proxies: Proxy[]; groups: ProxyGroup[] }>()

const routing = ref<Routing | null>(null)
const error = ref('')
const saving = ref('')
const models = ref<string[]>([])
const channelsLoaded = ref(false)
const accountsLoaded = ref(false)
const adding = ref<Record<Section, { key: string; target: string }>>({
  accounts: { key: '', target: 'direct' },
  channels: { key: '', target: 'direct' },
  models: { key: '', target: 'direct' },
})

async function load(): Promise<void> {
  try {
    routing.value = (await api.get<Routing>('/proxy-routing')).data
    error.value = ''
  } catch (err) {
    error.value = errorTitle(err)
  }
}
onMounted(() => {
  load()
  refreshCatalog()
    .then(() => {
      channelsLoaded.value = true
      accountsLoaded.value = true
    })
    .catch(() => {
      channelsLoaded.value = false
      accountsLoaded.value = false
    })
  loadModelOptions()
    .then((list) => (models.value = list.map((m) => m.value)))
    .catch(() => undefined)
})
watch(() => proxyBus.version, load)

const targets = computed(() => [
  { value: 'direct', label: '直连' },
  ...props.groups.map((g) => ({ value: g.name, label: `${g.name}（代理组）` })),
  ...props.proxies.map((p) => ({ value: p.name, label: p.name })),
])
const inheritTargets = computed(() => [{ value: '', label: '继承（不单独设置）' }, ...targets.value])
const exceptionCount = computed(() => {
  const r = routing.value
  return r ? Object.keys(r.channels || {}).length + Object.keys(r.accounts || {}).length + Object.keys(r.models || {}).length + Object.keys(r.providers || {}).length + Object.keys(r.functions || {}).length : 0
})
function targetOptions(current: string, withInherit = false) {
  const base = withInherit ? inheritTargets.value : targets.value
  return current && !base.some((t) => t.value === current) ? [{ value: current, label: `${current}（已不存在）` }, ...base] : base
}

async function patch(body: Record<string, unknown>, key: string, text = '分流规则已更新'): Promise<boolean> {
  if (!routing.value) return false
  saving.value = key
  try {
    routing.value = (await api.patch<Routing>('/proxy-routing', body, { ifMatch: routing.value.revision })).data
    toast(text, 'success')
    notifyProxiesChanged()
    return true
  } catch (err) {
    toast(errorTitle(err), 'error', errorDetail(err), 7000)
    load()
    return false
  } finally {
    saving.value = ''
  }
}

const functionRows = computed(() => {
  const r = routing.value
  if (!r) return []
  return [
    ...PROVIDER_ROUTES.map((p) => ({ key: p.key, label: p.label, section: 'providers', value: r.providers[p.key] || '' })),
    ...LEGACY_FUNCTIONS.filter((l) => r.functions[l.key]).map((l) => ({ key: l.key, label: l.label, section: 'functions', value: r.functions[l.key] || '' })),
  ]
})
function setFunction(section: string, key: string, value: string): void {
  patch({ [section]: { [key]: value || null } }, `${section}:${key}`)
}

const SECTIONS: { key: Section; title: string; sub: string; empty: string; pick: string }[] = [
  { key: 'channels', title: '渠道规则', sub: '按 API 渠道选择出口', empty: '还没有渠道规则', pick: '选择渠道' },
  { key: 'accounts', title: '账号规则', sub: '按 OAuth 账号选择出口', empty: '还没有账号规则', pick: '选择账号' },
  { key: 'models', title: '模型规则', sub: '按请求的模型选择出口', empty: '还没有模型规则', pick: '选择模型' },
]
/** Rules whose account / channel / model is gone sort last. */
function entries(sec: Section): [string, string][] {
  return Object.entries((routing.value?.[sec] || {}) as Record<string, string>).sort(
    ([a], [b]) => Number(!exists(sec, a)) - Number(!exists(sec, b)),
  )
}
function goneKeys(sec: Section): string[] {
  return entries(sec).filter(([k]) => !exists(sec, k)).map(([k]) => k)
}
function cleanGone(sec: Section): void {
  const keys = goneKeys(sec)
  patch({ [sec]: Object.fromEntries(keys.map((k) => [k, null])) }, `clean:${sec}`, `已清理 ${keys.length} 条规则`)
}
function label(sec: Section, key: string): string {
  if (sec === 'accounts') return channelName(`oauth:${key}`)
  if (sec === 'channels') return channelName(key)
  return key
}
function open(sec: Section, key: string): void {
  if (sec === 'accounts') openAccount(key, channelName(`oauth:${key}`))
  else if (sec === 'channels') openChannel(key)
  else openModel(key)
}
function exists(sec: Section, key: string): boolean {
  if (sec === 'accounts') return !accountsLoaded.value || catalog.failed || Boolean(catalog.channels[`oauth:${key}`])
  if (sec === 'channels') return !channelsLoaded.value || catalog.failed || Boolean(catalog.channels[key])
  return !models.value.length || models.value.includes(key)
}
function candidates(sec: Section): { value: string; label: string }[] {
  const used = new Set(entries(sec).map(([k]) => k))
  if (sec === 'models') return models.value.filter((m) => !used.has(m)).map((m) => ({ value: m, label: m }))
  if (sec === 'accounts' && (!accountsLoaded.value || catalog.failed)) return []
  if (sec === 'channels' && (!channelsLoaded.value || catalog.failed)) return []
  const type = sec === 'accounts' ? 'oauth' : 'api'
  return Object.entries(catalog.channels)
    .filter(([id, c]) => c.type === type && !used.has(sec === 'accounts' ? id.slice(6) : id))
    .map(([id, c]) => ({ value: sec === 'accounts' ? id.slice(6) : id, label: c.name }))
}
async function addRule(sec: Section): Promise<void> {
  const a = adding.value[sec]
  if (!a.key) return
  const ok = await patch({ [sec]: { [a.key]: a.target } }, `add:${sec}`, '已添加规则')
  if (ok) adding.value[sec] = { key: '', target: a.target }
}
</script>

<template>
  <Callout v-if="error" tone="danger" role="alert">
    <TriangleAlert class="callout-icon" /> {{ error }}
    <template #actions><Btn size="sm" @click="load">重试</Btn></template>
  </Callout>
  <div v-else-if="!routing" class="cols"><Skeleton h="220px" r="14px" /><Skeleton h="220px" r="14px" /></div>
  <template v-else>
    <p class="prio"><span class="prio-dot" />当前默认出口：<b>{{ targetLabel(routing.default) }}</b> · 例外 {{ exceptionCount }} 条</p>
    <Card title="当前出口" subtitle="首屏只显示默认出口与例外数量"><div class="summary-line"><span>默认出口</span><strong>{{ targetLabel(routing.default) }}</strong></div></Card>
    <Disclosure title="高级分流规则" summary="按账号、渠道、模型和功能匹配" :count="exceptionCount" :default-open="false">
    <div class="stack">
      <Card title="默认路线" subtitle="没有命中规则时使用">
        <div class="rows grid2">
          <div class="row">
            <span class="r-label">默认路线</span>
            <Select
              :model-value="routing.default"
              :options="targetOptions(routing.default)"
              :disabled="saving === 'default'"
              width="200px"
              @update:model-value="patch({ default: $event }, 'default')"
            />
          </div>
          <div class="row">
            <span class="r-label">
              直连兜底
              <span class="r-sub">
                {{
                  routing.directFallback
                    ? '代理失败时尝试直连'
                    : '代理失败时保持失败'
                }}
              </span>
            </span>
            <Switch
              :model-value="routing.directFallback"
              :loading="saving === 'directFallback'"
              label="直连兜底"
              @update:model-value="patch({ directFallback: $event }, 'directFallback', $event ? '直连兜底已开启' : '直连兜底已关闭')"
            />
          </div>
        </div>
      </Card>
      <Card title="按功能与上游类型分流" subtitle="登录、额度和请求共用">
        <div class="rows grid2">
          <div v-for="f in functionRows" :key="f.section + f.key" class="row">
            <span class="r-label">{{ f.label }}</span>
            <Select
              :model-value="f.value"
              :options="targetOptions(f.value, true)"
              :disabled="saving === `${f.section}:${f.key}`"
              width="200px"
              @update:model-value="setFunction(f.section, f.key, $event)"
            />
          </div>
        </div>
      </Card>
    </div>
    <div class="cols three">
      <Card v-for="s in SECTIONS" :key="s.key" :title="s.title" :subtitle="s.sub">
        <template #actions>
          <Btn v-if="goneKeys(s.key).length" size="sm" variant="ghost" :loading="saving === `clean:${s.key}`" title="删除目标已不存在的规则" @click="cleanGone(s.key)">
            <Trash2 /> 清理 {{ goneKeys(s.key).length }} 条已不存在
          </Btn>
          <span class="count">{{ entries(s.key).length }} 条</span>
        </template>
        <div class="rules">
          <p v-if="!entries(s.key).length" class="empty">{{ s.empty }}</p>
          <div v-for="[k, t] in entries(s.key)" :key="k" class="rule" :class="{ gone: !exists(s.key, k) }">
            <ProviderIcon v-if="s.key !== 'models'" :provider="s.key === 'accounts' ? channelProvider(`oauth:${k}`) : channelProvider(k)" :size="18" />
            <span v-if="!exists(s.key, k)" class="gone-tag">已不存在</span>
            <button type="button" class="r-key truncate" :class="{ mono: s.key === 'models' }" :title="k" @click="open(s.key, k)">{{ label(s.key, k) }}</button>
            <button v-if="t !== 'direct'" type="button" class="to mono" :title="`查看 ${t}`" @click="openProxy(groups.some((g) => g.name === t) ? 'group' : 'proxy', t)">→</button>
            <span v-else class="to">→</span>
            <Select
              :model-value="t"
              :options="targetOptions(t)"
              :disabled="saving === `${s.key}:${k}`"
              width="140px"
              @update:model-value="patch({ [s.key]: { [k]: $event } }, `${s.key}:${k}`)"
            />
            <Btn icon size="sm" variant="ghost" title="删除规则" :loading="saving === `del:${s.key}:${k}`" @click="patch({ [s.key]: { [k]: null } }, `del:${s.key}:${k}`, '已删除规则')"><Trash2 /></Btn>
          </div>
        </div>
        <div class="add">
          <Select v-model="adding[s.key].key" :options="candidates(s.key)" :placeholder="s.pick" width="100%" />
          <div class="add-row">
            <Select v-model="adding[s.key].target" :options="targets" width="100%" />
            <Btn :disabled="!adding[s.key].key" :loading="saving === `add:${s.key}`" @click="addRule(s.key)"><Plus /> 添加</Btn>
          </div>
        </div>
      </Card>
    </div>
    <p class="faint foot">目标为 {{ targetLabel('direct') }} 表示直连。</p>
    </Disclosure>
  </template>
</template>

<style scoped>
.prio {
  margin: 2px 2px 0;
  padding: 0 2px;
  font-size: 11.5px;
  display: flex;
  align-items: center;
  gap: 7px;
  width: fit-content;
  padding: 7px 10px;
  border: 1px solid var(--accent-line);
  border-radius: 999px;
  color: var(--text-2);
  background: color-mix(in srgb, var(--accent-soft) 72%, var(--glass-bg));
}
.prio-dot {
  width: 6px;
  height: 6px;
  border-radius: 50%;
  background: var(--accent);
  box-shadow: 0 0 0 3px var(--accent-line);
}
.cols {
  display: grid;
  grid-template-columns: repeat(2, minmax(0, 1fr));
  gap: 12px;
  align-items: stretch;
}
.cols.three {
  grid-template-columns: repeat(3, minmax(0, 1fr));
}
.stack {
  display: flex;
  flex-direction: column;
  gap: 12px;
}
.stack > :deep(.card),
.cols.three > :deep(.card) {
  overflow: hidden;
  border-radius: 20px;
  border-color: color-mix(in srgb, var(--glass-border) 74%, var(--border));
  background: linear-gradient(145deg, color-mix(in srgb, var(--surface-raised) 91%, transparent), var(--glass-bg));
  box-shadow: var(--glass-specular), var(--shadow-md);
  -webkit-backdrop-filter: var(--glass-blur);
  backdrop-filter: var(--glass-blur);
}
.stack > :deep(.card-head),
.cols.three > :deep(.card-head) {
  padding: 17px 18px 0;
}
.stack > :deep(.card-body),
.cols.three > :deep(.card-body) {
  padding: 14px 18px 18px;
}
.rows.grid2 {
  display: grid;
  grid-template-columns: repeat(2, minmax(0, 1fr));
  column-gap: 32px;
}
.rows.grid2 .row:nth-last-child(2):nth-child(odd) {
  border-bottom: 0;
}
.cols > :deep(.card) {
  height: 100%;
}
.rows {
  display: flex;
  flex-direction: column;
}
.row {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 12px;
  min-height: 48px;
  padding: 7px 0;
  border-bottom: 0.5px solid var(--hairline);
}
.row :deep(.ctl) {
  min-height: 34px;
  border-radius: 10px;
  background: color-mix(in srgb, var(--surface-sunken) 78%, transparent);
  box-shadow: inset 0 0 0 0.5px var(--hairline);
}
.row :deep(.switch) {
  margin-right: 2px;
  width: 40px;
  height: 24px;
}
.row :deep(.switch .knob) {
  width: 20px;
  height: 20px;
}
.row :deep(.switch.on .knob) {
  transform: translateX(16px);
}
.row:last-child {
  border-bottom: 0;
}
.r-label {
  display: flex;
  flex-direction: column;
  min-width: 0;
  font-size: 12.5px;
  overflow-wrap: anywhere;
}
.r-sub {
  margin-top: 2px;
  font-size: 11.5px;
  line-height: 1.5;
  color: var(--text-3);
}
.count {
  font-size: 11.5px;
  color: var(--text-3);
}
.rules {
  display: flex;
  flex-direction: column;
  gap: 2px;
  min-height: 40px;
  padding: 4px;
  border-radius: 16px;
  background: color-mix(in srgb, var(--surface-sunken) 88%, transparent);
  box-shadow: inset 0 1px 0 color-mix(in srgb, var(--glass-border) 50%, transparent), inset 0 0 0 0.5px var(--hairline);
}
.rule {
  display: flex;
  align-items: center;
  gap: 8px;
  min-height: 42px;
  padding: 0 8px;
  border-radius: 11px;
  transition: background 0.16s ease;
}
.rule:hover {
  background: color-mix(in srgb, var(--accent-soft) 46%, transparent);
}
.r-key {
  flex: 1;
  min-width: 0;
  text-align: left;
  font-size: 12.5px;
}
.r-key:hover {
  color: var(--accent);
}
.rule.gone > :not(.gone-tag):not(:last-child) {
  opacity: 0.45;
}
.gone-tag {
  flex-shrink: 0;
  padding: 1px 6px;
  border-radius: 999px;
  font-size: 10.5px;
  color: var(--text-orange);
  background: color-mix(in srgb, var(--orange) 12%, transparent);
}
.to {
  display: grid;
  place-items: center;
  width: 22px;
  height: 22px;
  border-radius: 999px;
  color: var(--text-3);
  background: color-mix(in srgb, var(--fill-2) 70%, transparent);
  font-size: 12px;
  flex-shrink: 0;
}
button.to:hover {
  color: var(--accent);
  background: var(--accent-soft);
}
.empty {
  font-size: 12px;
  color: var(--text-3);
  padding: 8px 0;
}
.add {
  display: flex;
  flex-direction: column;
  gap: 6px;
  margin-top: 12px;
  padding: 12px 4px 0;
  border-top: 0.5px solid var(--hairline);
}
.add-row {
  display: flex;
  gap: 6px;
}
.add :deep(.ctl) {
  border-radius: 10px;
  background: color-mix(in srgb, var(--surface-sunken) 72%, transparent);
}
.add-row > :first-child {
  flex: 1;
}
.foot {
  font-size: 11.5px;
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
@container (max-width: 1100px) {
  .cols.three {
    grid-template-columns: repeat(2, minmax(0, 1fr));
  }
}
@container (max-width: 760px) {
  .rows.grid2 {
    grid-template-columns: minmax(0, 1fr);
  }
  .rows.grid2 .row:nth-last-child(2):nth-child(odd) {
    border-bottom: 0.5px solid var(--hairline);
  }
  .cols,
  .cols.three {
    grid-template-columns: minmax(0, 1fr);
  }
}
@media (max-width: 560px) {
  .row {
    flex-wrap: wrap;
  }
  .row :deep(.ctl) {
    width: 100% !important;
  }
}
.stack > :deep(.card), .cols.three > :deep(.card), .cols > :deep(.card) { border-radius: 20px; }
.stack > :deep(.card-body), .cols.three > :deep(.card-body), .rows, .row, .add { border-radius: 14px; }
</style>
