<script setup lang="ts">
import { computed, onBeforeUnmount, onMounted, ref } from 'vue'
import { RefreshCw, Snowflake, TriangleAlert } from '@lucide/vue'
import { api, type Schemas } from '@/api/client'
import { refreshCatalog } from '@/stores/catalog'
import { errorTitle } from '@/utils/errors'
import { dateTime, humanSeconds, relative } from '@/utils/format'
import { useNow } from '@/composables/useNow'
import { pauseReason, pauseTiming, pauseTitle, pauseTone } from '@/utils/oauthPause'
import Disclosure from '@/components/ui/Disclosure.vue'
import Badge from '@/components/ui/Badge.vue'
import Btn from '@/components/ui/Btn.vue'
import Empty from '@/components/ui/Empty.vue'
import Skeleton from '@/components/ui/Skeleton.vue'
import EntityLink from '@/components/ui/EntityLink.vue'

type Job = Schemas['BackgroundJobData']
type Cooldown = Schemas['CooldownData']
type CooldownGroup = { key: 'oauth' | 'regular'; title: string; isOAuth: boolean; items: Cooldown[] }

const COOLDOWN_PAGE_SIZE = 200
const COOLDOWN_MAX_PAGES = 10

const JOB: Record<string, { label: string; hint: string }> = {
  walCheckpoint: { label: '日志库整理', hint: '定期整理日志数据库' },
  pendingCleanup: { label: '清理未完成请求', hint: '清理异常中断后遗留的“进行中”记录' },
  affinityCleanup: { label: '清理过期会话', hint: '清除已过期的会话与渠道绑定' },
  oauthRefresh: { label: 'OAuth 授权续期', hint: '在授权过期前自动刷新令牌' },
  quotaMonitor: { label: 'OAuth 额度监控', hint: '定时检查用量，自动暂停或恢复账号' },
  oauthModelSync: { label: 'OAuth 模型同步', hint: '同步各账号可用的模型列表' },
  cooldownProbe: { label: '冷却恢复探测', hint: '定时探测冷却中的渠道是否已恢复' },
  providerUsage: { label: '供应商用量刷新', hint: '刷新各供应商的额度与用量信息' },
}
const JOB_STATUS: Record<Job['status'], { label: string; tone: 'green' | 'red' | 'blue' | 'neutral' | 'orange' }> = {
  running: { label: '运行中', tone: 'blue' },
  succeeded: { label: '上次成功', tone: 'green' },
  failed: { label: '上次失败', tone: 'red' },
  unknown: { label: '尚未运行', tone: 'neutral' },
  disabled: { label: '已停用', tone: 'neutral' },
}
/** Run history is in-process (R2-13): it restarts empty, and providerUsage has no loop of its own. */
function lastText(j: Job): string {
  if (j.lastRunAt) return relative(j.lastRunAt)
  if (j.status === 'disabled') return '—'
  return j.id === 'providerUsage' ? '随请求刷新' : '本次启动后未运行'
}
function nextText(j: Job): string {
  if (!j.nextRunAt) return j.status === 'disabled' ? '不会运行' : '—'
  const left = (new Date(j.nextRunAt).getTime() - Date.now()) / 1000
  if (left <= 1) return '即将运行'
  return `${j.lastRunAt ? '' : '首次 '}${humanSeconds(left)}后`
}
/** Configured interval, or the cadence implied by the last/next run times. */
function intervalText(j: Job): string {
  if (j.intervalSeconds) return `每 ${humanSeconds(j.intervalSeconds)}`
  if (j.lastRunAt && j.nextRunAt) {
    const gap = (new Date(j.nextRunAt).getTime() - new Date(j.lastRunAt).getTime()) / 1000
    if (gap > 0) return `约每 ${humanSeconds(gap)}`
  }
  return '按需'
}

const now = useNow()
const jobs = ref<Job[]>([])
const cooldowns = ref<Cooldown[]>([])
const cooldownGroups = computed<CooldownGroup[]>(() => {
  const oauth = cooldowns.value.filter(c => Boolean(c.restriction))
  const regular = cooldowns.value.filter(c => !c.restriction)
  return [
    oauth.length ? { key: 'oauth' as const, title: 'OAuth 限制', isOAuth: true, items: oauth } : null,
    regular.length ? { key: 'regular' as const, title: '普通冷却', isOAuth: false, items: regular } : null,
  ].filter((group): group is CooldownGroup => group !== null)
})
const cdTotal = ref(0)
const cdTruncated = ref(false)
const loading = ref(true)
const ready = ref(false)
const jobsError = ref('')
const cdError = ref('')
const failed = computed(() => jobs.value.some(job => job.status === 'failed' || job.error))
const channelCount = computed(() => new Set(cooldowns.value.map(item => item.channelId)).size)
const attention = computed(() => Boolean(jobsError.value || cdError.value || failed.value || channelCount.value || cdTruncated.value))
const summary = computed(() => {
  if (!ready.value) return '后台运行状态（检查中）'
  const status = jobsError.value ? '任务读取失败' : failed.value ? '任务异常' : cdError.value ? '读取不完整' : '正常'
  const count = (cdTruncated.value ? '至少 ' : '') + channelCount.value + ' 渠道冷却'
  return '后台运行状态（' + status + ' · ' + (cdError.value ? '冷却状态未知' : count) + '）'
})
let loadSeq = 0

async function loadCooldowns(seq: number): Promise<{ data: Cooldown[]; total: number; truncated: boolean }> {
  const items: Cooldown[] = []
  let page = 1
  let total = 0
  let hasNext = true
  let truncated = false

  while (page <= COOLDOWN_MAX_PAGES) {
    if (seq !== loadSeq) return { data: items, total, truncated }
    const result = await api.get<Cooldown[]>('/runtime/cooldowns', { page, pageSize: COOLDOWN_PAGE_SIZE })
    if (seq !== loadSeq) return { data: items, total, truncated }
    items.push(...result.data)
    total = result.meta.total ?? items.length
    hasNext = Boolean(result.meta.hasNext) || total > items.length
    if (!hasNext) break
    if (!result.data.length) {
      truncated = true
      break
    }
    page += 1
  }

  if (hasNext && page > COOLDOWN_MAX_PAGES) truncated = true
  if (total > items.length) truncated = true
  return { data: items, total, truncated }
}

async function load(): Promise<void> {
  const seq = ++loadSeq
  loading.value = true
  refreshCatalog().catch(() => undefined)
  const [j, c] = await Promise.allSettled([
    api.get<Job[]>('/runtime/background-jobs', { pageSize: 200 }),
    loadCooldowns(seq),
  ])
  if (seq !== loadSeq) return
  if (j.status === 'fulfilled') {
    jobs.value = j.value.data
    jobsError.value = ''
  } else jobsError.value = errorTitle(j.reason)
  if (c.status === 'fulfilled') {
    cooldowns.value = c.value.data
    cdTotal.value = c.value.total
    cdTruncated.value = c.value.truncated
    cdError.value = ''
  } else {
    cdTruncated.value = false
    cdError.value = errorTitle(c.reason)
  }
  ready.value = true
  loading.value = false
}

let timer = 0
onMounted(() => {
  load()
  timer = window.setInterval(() => document.visibilityState === 'visible' && load(), 30_000)
})
onBeforeUnmount(() => {
  loadSeq += 1
  window.clearInterval(timer)
})

function jobName(id: string): string {
  return JOB[id]?.label || id
}
</script>

<template>
  <Disclosure :title="summary" class="runtime" :class="{ attention }" :default-open="false">
    <div class="refresh">
      <span>每 30 秒刷新，服务重启后清空任务记录。</span>
      <Btn size="sm" variant="ghost" :loading="loading" @click="load"><RefreshCw /> 刷新</Btn>
    </div>
    <h4 class="sub">后台任务</h4>
    <p v-if="jobsError" class="err"><TriangleAlert /> {{ jobsError }}</p>
    <div v-else-if="loading && !jobs.length" class="sk"><Skeleton v-for="i in 4" :key="i" h="30px" /></div>
    <Empty v-else-if="!jobs.length" title="没有后台任务" />
    <div v-else class="tbl jobs">
      <div class="tr th">
        <span>任务</span><span>状态</span><span>执行间隔</span><span>上次运行</span><span>下次运行</span>
      </div>
      <div v-for="j in jobs" :key="j.id" class="tr">
        <span class="name">
          <b>{{ jobName(j.id) }}</b>
          <small>{{ JOB[j.id]?.hint || '' }}</small>
        </span>
        <span><Badge :tone="JOB_STATUS[j.status]?.tone || 'neutral'" dot>{{ JOB_STATUS[j.status]?.label || '状态未知' }}</Badge></span>
        <span class="num c-int">{{ intervalText(j) }}</span>
        <span class="num c-last" :title="j.lastRunAt ? dateTime(j.lastRunAt) : ''">{{ lastText(j) }}</span>
        <span class="num c-next" :title="j.nextRunAt ? dateTime(j.nextRunAt) : ''">{{ nextText(j) }}</span>
        <span class="num c-mob">上次 {{ lastText(j) }} · 下次 {{ nextText(j) }}</span>
        <span v-if="j.error" class="jerr">上次失败原因：{{ j.error }}</span>
      </div>
    </div>

    <h4 class="sub"><Snowflake /> 冷却记录 <span v-if="cdTotal" class="cnt">{{ cdTotal }}</span></h4>
    <p v-if="cdError" class="err"><TriangleAlert /> {{ cdError }}</p>
    <template v-else>
      <p v-if="cdTruncated" class="err"><TriangleAlert /> 已显示前 {{ cooldowns.length }}<template v-if="cdTotal > cooldowns.length"> / 共 {{ cdTotal }}</template> 条，剩余渠道未加载。</p>
      <div v-if="loading && !cooldowns.length" class="sk"><Skeleton v-for="i in 2" :key="i" h="30px" /></div>
      <Empty v-else-if="!cooldowns.length" title="没有渠道在冷却" detail="渠道连续失败后会自动暂停，相关记录会显示在这里。" />
      <div v-else class="cooldown-groups">
        <section v-for="group in cooldownGroups" :key="group.key" class="cd-group">
          <h5 class="cd-group-title">{{ group.title }} <span>{{ group.items.length }}</span></h5>
          <div class="tbl cds" role="table" :aria-label="group.title">
            <div class="tr th" role="row">
              <span role="columnheader">渠道</span><span role="columnheader">模型</span><span role="columnheader">状态</span><span role="columnheader">{{ group.isOAuth ? '失败计数' : '连续失败' }}</span><span role="columnheader">{{ group.isOAuth ? '时间 / 处理' : '解除时间' }}</span>
            </div>
            <div v-for="c in group.items" :key="c.channelId + c.model" class="tr" role="row">
              <span class="name" role="cell"><EntityLink kind="channel" :id="c.channelId" /></span>
              <span class="mdl" role="cell">
                <EntityLink v-if="c.model && c.model !== '__account__'" kind="model" :id="c.model" />
                <span v-else class="muted">{{ c.restriction?.scope === 'account' ? '此 OAuth 账号' : '整个渠道' }}</span>
              </span>
              <template v-if="c.restriction">
                <span role="cell"><Badge :tone="pauseTone(c.restriction)" :title="pauseTitle([c.restriction], now)" dot>{{ pauseReason(c.restriction) }}</Badge></span>
                <span class="num" role="cell" title="此来源模型已有的失败计数，不代表当前限制的成因"><span class="m-lab">失败计数 </span>{{ c.errorCount ? c.errorCount + ' 次' : '—' }}</span>
                <span class="num" role="cell" :title="pauseTitle([c.restriction], now)"><span class="m-lab">时间 / 处理 </span>{{ pauseTiming(c.restriction, now) }}</span>
              </template>
              <template v-else>
                <span role="cell"><Badge :tone="c.state === 'permanent' ? 'red' : 'orange'" dot>{{ c.state === 'permanent' ? '永久冷却' : '冷却中' }}</Badge></span>
                <span class="num" role="cell"><span class="m-lab">连续失败 </span>{{ c.errorCount }} 次</span>
                <span class="num" role="cell" :title="dateTime(c.until)"><span class="m-lab">解除时间 </span>{{ c.state === 'permanent' ? '需手动解除' : c.until ? relative(c.until, now) : '—' }}</span>
              </template>
              <span v-if="c.message" class="jerr muted">{{ c.message }}</span>
            </div>
          </div>
        </section>
      </div>
    </template>
  </Disclosure>
</template>

<style scoped>
.runtime { container-type:inline-size; border-radius:14px; }
.runtime :deep(.trigger) { min-height:48px; padding:10px 14px; border-radius:14px; }
.runtime :deep(.heading),.runtime :deep(.summary) { min-width:0; }
.runtime :deep(.summary) { overflow:hidden; text-overflow:ellipsis; white-space:nowrap; }
.attention { border-color:var(--orange); }
.attention :deep(.trigger) { background:color-mix(in srgb,var(--orange) 12%,var(--surface-solid)); color:var(--text); }
.attention :deep(.heading)::before { content:''; width:9px; height:9px; border-radius:50%; background:var(--orange); }
.refresh { display:flex; flex-wrap:wrap; justify-content:space-between; align-items:center; gap:6px; font-size:12px; color:var(--text-2); }

.sub {
  display: flex;
  align-items: center;
  gap: 6px;
  margin: 12px 0 6px;
  padding: 6px 10px;
  border-radius: 10px;
  font-size: 12px;
  font-weight: 600;
  color: var(--text-2);
  background: color-mix(in srgb, var(--fill-3) 68%, transparent);
}
.sub:first-of-type {
  margin-top: 4px;
}
.sub + * {
  margin-bottom: 10px;
}
.sub svg {
  width: 13px;
  height: 13px;
  color: var(--teal);
}
.cnt {
  padding: 0 6px;
  border-radius: 999px;
  font-size: 11px;
  color: var(--text);
  background: color-mix(in srgb, var(--orange) 14%, transparent);
}
.tbl {
  display: grid;
  gap: 3px;
}
.tr {
  display: grid;
  align-items: center;
  column-gap: 12px;
  min-height: 40px;
  padding: 5px 8px;
  font-size: 12.5px;
  border: 0.5px solid var(--hairline);
  border-radius: 10px;
  background: color-mix(in srgb, var(--fill-2) 46%, transparent);
}
.tr > span { min-width: 0; }
.tr:not(.th):hover {
  background: color-mix(in srgb, var(--surface-hover) 68%, var(--fill-2));
}
.jobs .tr {
  grid-template-columns: minmax(0, 2.2fr) 90px 100px 100px 90px;
}
.cds .tr {
  grid-template-columns: minmax(0, 1.6fr) minmax(0, 1.6fr) 90px 80px 110px;
}
.cooldown-groups {
  display: grid;
  gap: 12px;
}
.cd-group-title {
  display: flex;
  align-items: center;
  gap: 6px;
  margin: 0 0 4px;
  font-size: 11.5px;
  font-weight: 650;
  color: var(--text-2);
}
.cd-group-title span {
  padding: 1px 6px;
  border-radius: 999px;
  color: var(--text-3);
  background: var(--fill-3);
  font-size: 10.5px;
  font-variant-numeric: tabular-nums;
}
.th {
  min-height: 24px;
  padding-block: 2px;
  font-size: 11px;
  color: var(--text-3);
  border: 0;
  background: transparent;
}
.name {
  display: flex;
  flex-direction: column;
  min-width: 0;
}
.name b {
  font-weight: 500;
}
.name small {
  font-size: 11px;
  line-height: 1.2;
  color: var(--text-3);
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
}
.mdl {
  min-width: 0;
  display: flex;
}
.num {
  font-variant-numeric: tabular-nums;
  color: var(--text-2);
  font-size: 12px;
}
.tr :deep(.badge) {
  font-weight: 650;
  box-shadow: inset 0 1px 0 color-mix(in srgb, var(--accent-glow, var(--accent)) 22%, transparent), 0 1px 3px color-mix(in srgb, var(--accent) 10%, transparent);
}
.c-mob,
.m-lab {
  display: none;
}
.jerr {
  grid-column: 1 / -1;
  font-size: 11.5px;
  color: var(--red);
}
.err {
  display: flex;
  align-items: center;
  gap: 6px;
  font-size: 12.5px;
  color: var(--text-2);
}
.err svg {
  width: 14px;
  height: 14px;
  color: var(--orange);
}
.sk {
  display: flex;
  flex-direction: column;
  gap: 6px;
}
@container (max-width: 720px) {
  .th {
    display: none;
  }
  .jobs .tr {
    grid-template-columns: minmax(0, 1fr) auto;
    row-gap: 2px;
  }
  .jobs .tr .c-int,
  .jobs .tr .c-last,
  .jobs .tr .c-next {
    display: none;
  }
  .jobs .tr .c-mob {
    display: block;
    grid-column: 1 / -1;
    font-size: 11px;
    color: var(--text-3);
  }
  .cds .tr {
    grid-template-columns: minmax(0, 1fr) auto;
    row-gap: 4px;
  }
  .cds .tr .m-lab {
    display: inline;
    color: var(--text-3);
  }
  .cds .tr > span { overflow-wrap: anywhere; }
  .cds .tr .mdl :deep(a),
  .cds .tr .name :deep(a) { min-width: 0; overflow: hidden; text-overflow: ellipsis; }
}
@media (prefers-reduced-transparency: reduce) {
  .sub { background: var(--surface-solid); }
  .tr:not(.th) { background: var(--surface-solid); }
  .tr :deep(.badge) { box-shadow: none; }
}
</style>
