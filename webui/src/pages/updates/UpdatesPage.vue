<script setup lang="ts">
import { computed, nextTick, onBeforeUnmount, onMounted, ref } from 'vue'
import { Archive, BellOff, Bell, CircleArrowUp, ExternalLink, FileWarning, Power, RefreshCw, Trash2, TriangleAlert, X } from '@lucide/vue'
import { api, enc, type Schemas } from '@/api/client'
import { runAction, useResource } from '@/composables/useResource'
import { confirmAction } from '@/stores/dialogs'
import { toast } from '@/stores/ui'
import { errorDetail, errorTitle } from '@/utils/errors'
import { dateTime, fullTime, humanSeconds, relative } from '@/utils/format'
import Page from '@/components/ui/Page.vue'
import Card from '@/components/ui/Card.vue'
import SettingsSection from '@/components/ui/SettingsSection.vue'
import Field from '@/components/ui/Field.vue'
import Switch from '@/components/ui/Switch.vue'
import NumberInput from '@/components/ui/NumberInput.vue'
import Badge from '@/components/ui/Badge.vue'
import Callout from '@/components/ui/Callout.vue'
import Btn from '@/components/ui/Btn.vue'
import Empty from '@/components/ui/Empty.vue'
import Skeleton from '@/components/ui/Skeleton.vue'
import CopyText from '@/components/ui/CopyText.vue'
import Pager from '@/components/ui/Pager.vue'
import Disclosure from '@/components/ui/Disclosure.vue'
import UpdateFlow from './UpdateFlow.vue'
import { MODE_LABEL, showVersion, STAGE_LABEL, TRANSIENT_STAGES, type UpdateState } from './version'

type Settings = Schemas['UpdateSettingsData']
type Check = Schemas['UpdateCheckData']
type Backup = Schemas['UpdateBackupData']

// ── settings ──
const res = useResource<Settings>('/updates/settings')
const { data: settings, draft, dirty, saving, loading, error } = res

function applySettings(v: Settings): void {
  const wasDirty = dirty.value
  settings.value = v
  if (!wasDirty) res.reset()
}

// ── version / state / check ──
const upd = ref<UpdateState | null>(null)
const stateError = ref('')
const check = ref<Check | null>(null)
const checkLoaded = ref(false)
const checking = ref(false)

let pollTimer = 0
async function loadState(): Promise<void> {
  try {
    upd.value = (await api.get<UpdateState>('/updates/state')).data
    stateError.value = ''
  } catch (err) {
    stateError.value = errorTitle(err)
  }
  window.clearTimeout(pollTimer)
  // Follow updates started elsewhere, such as the background updater, while they are in progress.
  if (upd.value && (TRANSIENT_STAGES.has(upd.value.stage) || upd.value.busy)) pollTimer = window.setTimeout(loadState, 3000)
}
async function loadCachedCheck(): Promise<void> {
  try {
    check.value = (await api.get<Check>('/updates/check')).data
  } catch {
    /* shown as “尚未检查” */
  } finally {
    checkLoaded.value = true
  }
}
async function runCheck(): Promise<void> {
  checking.value = true
  try {
    check.value = (await api.post<Check>('/updates/actions/check')).data
    if (!check.value.candidateVersion) toast('没有找到可用的发布版本', 'warning')
    else toast(check.value.newer ? `发现新版本 ${showVersion(check.value.candidateVersion)}` : '已是最新版本', check.value.newer ? 'info' : 'success')
  } catch (err) {
    toast(errorTitle(err), 'error', errorDetail(err), 7000)
  } finally {
    checking.value = false
  }
}

const current = computed(() => upd.value?.currentVersion || check.value?.currentVersion || '')
const latest = computed(() => check.value?.candidateVersion || null)
const ignored = computed(() => Boolean(latest.value && settings.value?.ignoredVersions.includes(latest.value)))
const newer = computed(() => Boolean(check.value?.newer))
const state = computed<{ label: string; tone: 'green' | 'blue' | 'neutral' }>(() => {
  if (!latest.value) return { label: '尚未检查', tone: 'neutral' }
  if (newer.value && ignored.value) return { label: '新版本已忽略', tone: 'neutral' }
  if (newer.value) return { label: '有新版本', tone: 'blue' }
  return { label: '已是最新', tone: 'green' }
})
type UpdateStageKey = 'checking' | 'backing_up' | 'downloading' | 'restarting' | 'verifying'
type UpdateStageStatus = 'pending' | 'active' | 'done' | 'failed' | 'rolled-back'
const UPDATE_STAGE_STEPS: { key: UpdateStageKey; label: string }[] = [
  { key: 'checking', label: '检查' },
  { key: 'backing_up', label: '备份' },
  { key: 'downloading', label: '下载' },
  { key: 'restarting', label: '重启' },
  { key: 'verifying', label: '健康检查 / 回滚' },
]
const UPDATE_STAGE_LABEL: Record<string, { label: string; tone: 'neutral' | 'blue' | 'green' | 'orange' | 'red' }> = {
  checking: { label: '正在检查更新', tone: 'blue' },
  backing_up: { label: '正在备份', tone: 'blue' },
  downloading: { label: '正在下载新版本', tone: 'blue' },
  pulling: { label: '正在下载新版本', tone: 'blue' },
  restarting: { label: '正在重启', tone: 'blue' },
  verifying: { label: '正在健康检查', tone: 'blue' },
  success: { label: '上次更新成功', tone: 'green' },
  failed: { label: '上次更新失败', tone: 'red' },
  rolled_back: { label: '上次更新已回滚', tone: 'orange' },
}
const stageBadge = computed(() => {
  if (checking.value) return UPDATE_STAGE_LABEL.checking
  return upd.value && upd.value.stage !== 'idle' ? UPDATE_STAGE_LABEL[upd.value.stage] || STAGE_LABEL[upd.value.stage] || { label: '更新状态未知', tone: 'neutral' as const } : null
})
const serverStageKey = computed<UpdateStageKey | null>(() => {
  if (checking.value) return 'checking'
  const stage = upd.value?.stage
  if (stage === 'checking') return 'checking'
  if (stage === 'backing_up') return 'backing_up'
  if (stage === 'pulling' || stage === 'downloading') return 'downloading'
  if (stage === 'restarting') return 'restarting'
  if (stage === 'verifying') return 'verifying'
  return null
})
const stageProgress = computed(() => {
  const stage = upd.value?.stage
  const active = serverStageKey.value
  const activeIndex = active ? UPDATE_STAGE_STEPS.findIndex((item) => item.key === active) : -1
  const completedThrough = activeIndex >= 0 ? activeIndex - 1 : stage === 'staged' ? 2 : stage === 'success' ? UPDATE_STAGE_STEPS.length - 1 : -1
  return UPDATE_STAGE_STEPS.map((item, index) => {
    let status: UpdateStageStatus = 'pending'
    if (stage === 'failed' && index === UPDATE_STAGE_STEPS.length - 1) status = 'failed'
    else if (stage === 'rolled_back' && index === UPDATE_STAGE_STEPS.length - 1) status = 'rolled-back'
    else if (active && index === activeIndex) status = 'active'
    else if (index <= completedThrough) status = 'done'
    return { ...item, status }
  })
})
const stageNotice = computed(() => {
  if (upd.value?.stage === 'failed') return { tone: 'danger' as const, text: upd.value.message || '更新失败，请查看失败日志。' }
  if (upd.value?.stage === 'rolled_back') return { tone: 'warning' as const, text: upd.value.message || '更新未通过健康检查，已自动回滚。' }
  if (upd.value?.busy) return { tone: 'info' as const, text: '更新锁已占用，正在执行更新流程，请稍候。' }
  return null
})
const flowRef = ref<{ primaryAction: () => Promise<void> } | null>(null)
const flowBusy = ref(false)
const logOpen = ref(false)

const settingsSummary = computed(() => {
  const s = settings.value
  if (!s) return '正在读取更新设置…'
  const mode = s.enabled ? `每 ${humanSeconds(s.intervalSeconds)} 检查` : '自动检查已关闭'
  const prerelease = s.includePrerelease ? '含预发布' : '仅正式版'
  const staged = s.autoUpdate ? '发现后自动暂存' : '发现后手动暂存'
  const source = upd.value?.repository ? `Sparrow/${upd.value.repository}` : 'Sparrow 发布源'
  return `${source} · ${mode} · ${prerelease} · ${staged}`
})

const ignoring = ref(false)
async function ignore(v: string): Promise<void> {
  ignoring.value = true
  const r = await runAction(() => api.put<Settings>(`/updates/ignored-versions/${enc(v)}`, undefined, { ifMatch: settings.value?.revision }), `已忽略 ${showVersion(v)}，不再提醒`)
  ignoring.value = false
  if (r) applySettings(r)
}
async function unignore(v: string): Promise<void> {
  ignoring.value = true
  const r = await runAction(() => api.del(`/updates/ignored-versions/${enc(v)}`, { ifMatch: settings.value?.revision }), `已取消忽略 ${showVersion(v)}`)
  if (r) {
    try {
      applySettings((await api.get<Settings>('/updates/settings')).data)
    } catch {
      res.load()
    }
  }
  ignoring.value = false
}
async function clearIgnored(): Promise<void> {
  if (ignoring.value) return
  ignoring.value = true
  try {
    const n = settings.value?.ignoredVersions.length || 0
    const ok = await confirmAction({ title: `清空忽略列表（${n} 个版本）？`, detail: '这些版本之后会重新出现在更新提醒中。', confirmText: '清空' })
    if (!ok) return
    const r = await api.patch<Settings>('/updates/settings', { ignoredVersions: [] }, { ifMatch: settings.value?.revision })
    applySettings(r.data)
    toast('已清空忽略列表', 'success')
  } catch (err) {
    toast(errorTitle(err), 'error', errorDetail(err), 7000)
  } finally {
    ignoring.value = false
  }
}

// ── backups ──
const backups = ref<Backup[]>([])
const bTotal = ref(0)
const bPage = ref(1)
const bLoading = ref(true)
const bDeleting = ref('')
const bError = ref('')
const hasDeletableBackups = computed(() => backups.value.some((b) => !b.protected))
const protectedBackupCount = computed(() => backups.value.filter((b) => b.protected).length)
const backupSummary = computed(() => {
  if (bLoading.value && !bTotal.value) return '正在读取备份状态…'
  if (!bTotal.value) return '尚无备份记录 · 更新时自动创建回滚锚点'
  return `${bTotal.value} 份记录 · 当前页 ${protectedBackupCount.value ? `${protectedBackupCount.value} 份受回滚保护` : '暂无受保护备份'}`
})

async function loadBackups(p = bPage.value): Promise<void> {
  bLoading.value = true
  try {
    const r = await api.get<{ items: Backup[] }>('/updates/backups', { page: p, pageSize: 10 })
    backups.value = r.data.items
    bTotal.value = r.meta.total ?? r.data.items.length
    bPage.value = p
    bError.value = ''
  } catch (err) {
    bError.value = errorTitle(err)
  } finally {
    bLoading.value = false
  }
}

async function removeBackup(b: Backup): Promise<void> {
  if (b.protected || bDeleting.value) return
  bDeleting.value = b.ref
  try {
    const detail =
      b.mode === 'docker'
        ? `将删除备份 ${b.ref} 及其关联的 Sparrow 备份镜像标签。删除后无法再使用该备份回滚；仍被其他标签或容器引用的镜像不会释放空间。`
        : `将删除备份归档 ${b.ref}。删除后无法再使用该备份回滚。`
    const ok = await confirmAction({ title: '删除这条备份？', detail, confirmText: '删除', danger: true })
    if (!ok) return
    await api.del(`/updates/backups/${enc(b.ref)}`)
    toast('已删除备份', 'success')
    const nextPage = backups.value.length <= 1 && bPage.value > 1 ? bPage.value - 1 : bPage.value
    await loadBackups(nextPage)
  } catch (err) {
    toast(errorTitle(err), 'error', errorDetail(err), 7000)
    await loadBackups()
  } finally {
    bDeleting.value = ''
  }
}

async function clearAllBackups(): Promise<void> {
  if (bDeleting.value) return
  bDeleting.value = 'all'
  try {
    const ok = await confirmAction({
      title: '清空历史备份？',
      detail: '将删除本实例可删备份及对应标签，保留活跃回滚备份和归属未知的标签。其他标签或容器引用的镜像不会释放空间。',
      confirmText: '清空备份',
      danger: true,
    })
    if (!ok) return
    const r = await api.del<Schemas['UpdateBackupClearData']>('/updates/backups')
    const msg = r.data.keptProtected
      ? `已清理 ${r.data.deleted} 份备份（保留了当前更新回滚锚点）`
      : `已清理 ${r.data.deleted} 份备份`
    toast(r.data.keptUnowned ? `${msg}，另保留 ${r.data.keptUnowned} 个归属未知的标签` : msg, 'success')
    await loadBackups(1)
  } catch (err) {
    toast(errorTitle(err), 'error', errorDetail(err), 7000)
    await loadBackups()
  } finally {
    bDeleting.value = ''
  }
}

// ── failure log ──
const log = ref<string | null>(null)
const logLoading = ref(false)
const logError = ref('')
const logCard = ref<HTMLElement | null>(null)
async function loadLog(): Promise<void> {
  logLoading.value = true
  try {
    log.value = (await api.get<Schemas['UpdateFailureLogData']>('/updates/failure-log')).data.content
    logError.value = ''
  } catch (err) {
    logError.value = errorTitle(err)
  } finally {
    logLoading.value = false
  }
}
async function showLog(): Promise<void> {
  logOpen.value = true
  await loadLog()
  await nextTick()
  logCard.value?.scrollIntoView({ behavior: 'smooth', block: 'start' })
}

async function startUpgrade(): Promise<void> {
  await flowRef.value?.primaryAction()
}

function onFlowChanged(): void {
  loadState()
  loadCachedCheck()
  loadBackups(1)
}
function onFlowBusy(value: boolean): void {
  flowBusy.value = value
}

onMounted(() => {
  loadState()
  loadCachedCheck()
  loadBackups(1)
  loadLog()
})
onBeforeUnmount(() => window.clearTimeout(pollTimer))
</script>

<template>
  <Page title="版本更新" subtitle="检查新版本、一键备份并更新，失败自动回滚。" width="normal">
    <Card class="update-hero">
      <div class="hero-kicker">
        <span class="hero-icon"><CircleArrowUp /></span>
        <span>软件更新</span>
        <span class="hero-kicker-note">安全、可回滚</span>
      </div>
      <div class="hero-center">
        <div class="vstate">
          <Badge :tone="state.tone" dot>{{ state.label }}</Badge>
          <Badge v-if="check?.prerelease" tone="orange">预发布</Badge>
          <Badge v-if="stageBadge" :tone="stageBadge.tone">{{ stageBadge.label }}</Badge>
        </div>
        <div class="ver">
          <div class="vcol">
            <span class="lab">当前版本</span>
            <b v-if="current" class="mono big">{{ showVersion(current) }}</b>
            <Skeleton v-else w="80px" h="26px" />
          </div>
          <CircleArrowUp class="arrow" :class="{ hot: newer && !ignored }" />
          <div class="vcol candidate">
            <span class="lab">最新版本</span>
            <b class="mono big">{{ latest ? showVersion(latest) : '—' }}</b>
          </div>
        </div>
        <p class="hero-caption">{{ newer && !ignored ? '新版本已准备好，查看更新说明后即可开始备份。' : state.label }}</p>
      </div>
      <div class="vacts">
        <Btn size="lg" :loading="checking" @click="runCheck"><RefreshCw /> 检查更新</Btn>
        <Btn
          v-if="latest && newer && !ignored || upd?.activationAvailable"
          size="lg"
          variant="primary"
           :disabled="checking || flowBusy"
          @click="startUpgrade"
        >
          <Power /> {{ upd?.activationAvailable ? '重启并激活' : '一键升级' }}
        </Btn>
        <Btn v-if="latest && newer && !ignored" variant="ghost" :loading="ignoring" @click="ignore(latest)"><BellOff /> 忽略此版本</Btn>
        <Btn v-if="latest && ignored" variant="ghost" :loading="ignoring" @click="unignore(latest)"><Bell /> 取消忽略</Btn>
      </div>
      <div v-if="upd" class="meta">
        <span>运行形态 <b>{{ MODE_LABEL[upd.mode] || upd.mode }}</b></span>
        <span>仓库 <a :href="`https://github.com/${upd.repository}`" target="_blank" rel="noopener noreferrer" class="mono">{{ upd.repository }}</a></span>
        <span v-if="check?.candidateVersion && check.publishedAt">最新发布 <b :title="dateTime(check.publishedAt)">{{ relative(check.publishedAt) }}</b></span>
      </div>
      <p v-else-if="stateError" class="err"><TriangleAlert /> 无法读取更新状态：{{ stateError }}</p>

      <div v-if="check?.candidateVersion" class="rel">
        <p class="rel-h">
          <b>{{ check.candidateName || showVersion(check.candidateVersion) }}</b>
          <span v-if="check.publishedAt" class="muted" :title="dateTime(check.publishedAt)">发布于 {{ fullTime(check.publishedAt) }}</span>
          <a v-if="check.releaseUrl" :href="check.releaseUrl" target="_blank" rel="noopener noreferrer" class="ext">发布页 <ExternalLink /></a>
        </p>
        <pre v-if="check.changelog" class="log-body">{{ check.changelog }}</pre>
        <p v-else class="muted small">这个版本没有提供更新说明。</p>
      </div>
      <p v-else-if="checkLoaded" class="muted small tip">还没有检查过新版本，点击「检查更新」联网获取。</p>

      <div class="divider" />
      <ol class="update-stages" aria-label="升级阶段">
        <li v-for="(step, index) in stageProgress" :key="step.key" :class="'stage-' + step.status" :aria-current="step.status === 'active' ? 'step' : undefined">
          <span class="stage-mark" aria-hidden="true">{{ step.status === 'done' ? '✓' : step.status === 'failed' || step.status === 'rolled-back' ? '!' : index + 1 }}</span>
          <span>{{ step.label }}</span>
          <span v-if="step.status === 'active'" class="stage-state">进行中</span>
          <span v-else-if="step.status === 'failed'" class="stage-state">失败</span>
          <span v-else-if="step.status === 'rolled-back'" class="stage-state">已回滚</span>
        </li>
      </ol>
      <Callout v-if="stageNotice" :tone="stageNotice.tone" compact role="status">{{ stageNotice.text }}</Callout>
      <UpdateFlow ref="flowRef" :state="upd" :candidate="latest" :can-update="newer && !ignored" @changed="onFlowChanged" @show-log="showLog" @busy="onFlowBusy" />
    </Card>

    <Disclosure title="自定义更新源 / 渠道高级设置" :summary="settingsSummary" :count="7" :default-open="false">
      <SettingsSection
        title="发布源、检查渠道与回滚"
        description="Sparrow 使用当前仓库的发布源检查版本。这里仅调整检查策略和升级保护，不改变运行中的服务。"
        :dirty="dirty"
        :saving="saving"
        :loading="loading && !draft"
        :error="error ? errorTitle(error) : ''"
        @save="res.save()"
        @reset="res.reset()"
      >
        <template v-if="draft">
          <div class="source-line">
            <span class="source-label">当前发布源</span>
            <a v-if="upd?.repository" :href="`https://github.com/${upd.repository}`" target="_blank" rel="noopener noreferrer" class="mono source-link">{{ upd.repository }}</a>
            <span v-else class="muted">读取中…</span>
          </div>
          <Field label="自动检查更新" hint="定时检查是否有新版本并提醒。关闭后不再后台检查，但页面上的「检查更新」仍会联网获取（不推送通知）。" inline>
            <Switch v-model="draft.enabled" label="自动检查更新" />
          </Field>
          <Field label="包含预发布版本" hint="开启后也会提示 beta / rc 等预发布版本；关闭只提示正式版。" inline>
            <Switch v-model="draft.includePrerelease" label="包含预发布版本" />
          </Field>
          <Field label="自动下载新版本" hint="发现新版本时自动备份并下载（暂存）。未开启静默自动更新时，重启仍需人工确认。" inline>
            <Switch v-model="draft.autoUpdate" label="自动下载新版本" />
          </Field>
          <Field label="静默自动更新" hint="开启后发现非破坏性更新（无主版本号跨代及不兼容变更（升级前请留意））时不再推送待更新提醒，自动备份下载并在无模型/MCP 请求连续空闲 3 分钟后自动重启生效，完成后推送通知。" inline>
            <Switch v-model="draft.silentUpdate" label="静默自动更新" />
          </Field>
          <Field label="检查间隔" :hint="`多久检查一次（300–604800 秒，即 5 分钟到 7 天）。当前约 ${humanSeconds(draft.intervalSeconds)}，推荐 3600 秒。`" inline>
            <NumberInput :model-value="draft.intervalSeconds" :min="300" :max="604800" integer unit="秒" @update:model-value="$event !== null && (draft!.intervalSeconds = $event)" />
          </Field>
          <Field label="保留备份份数" hint="更新成功并通过健康检查后自动保留最近几份备份（0–20，默认 1 份）。设为 0 表示升级成功后自动删空备份；更新进行中的回滚备份始终受保护。" inline>
            <NumberInput :model-value="draft.keepBackups" :min="0" :max="20" integer unit="份" @update:model-value="$event !== null && (draft!.keepBackups = $event)" />
          </Field>
          <Field label="已忽略的版本" hint="这些版本不会再提醒或出现在一键更新中。点 × 取消忽略。">
            <div class="ign">
              <span v-if="!settings?.ignoredVersions.length" class="muted small">没有忽略的版本</span>
              <span v-for="v in settings?.ignoredVersions || []" :key="v" class="chip">
                <span class="mono">{{ showVersion(v) }}</span>
                <button type="button" :disabled="ignoring" :aria-label="`取消忽略 ${v}`" @click="unignore(v)"><X /></button>
              </span>
              <Btn v-if="(settings?.ignoredVersions.length || 0) > 1" size="sm" variant="ghost" :loading="ignoring" @click="clearIgnored"><Trash2 /> 清空</Btn>
            </div>
          </Field>
        </template>
      </SettingsSection>
    </Disclosure>

    <Disclosure title="备份历史与镜像管理" :summary="backupSummary" :count="bTotal" :default-open="false">
      <Card class="backup-card" title="回滚保护" subtitle="清理本实例的备份归档和镜像标签。归属未知的标签只展示不删除；镜像仍被其他标签或容器引用时不会释放磁盘空间。">
        <template #icon><Archive /></template>
        <template #actions>
          <Btn v-if="hasDeletableBackups" size="sm" variant="ghost" :loading="bDeleting === 'all'" :disabled="Boolean(bDeleting)" @click="clearAllBackups"><Trash2 /> 清空备份</Btn>
          <Btn size="sm" variant="ghost" :loading="bLoading" :disabled="Boolean(bDeleting)" @click="loadBackups()"><RefreshCw /> 刷新</Btn>
        </template>
        <p v-if="bError" class="err"><TriangleAlert /> {{ bError }}</p>
        <div v-else-if="bLoading && !backups.length" class="sk"><Skeleton v-for="i in 2" :key="i" h="30px" /></div>
        <Empty v-else-if="!backups.length" title="还没有备份" detail="第一次通过这里更新时会自动创建。" />
        <template v-else>
          <div class="backup-heading">
            <span>历史快照</span>
            <span class="muted">{{ bTotal }} 份记录 · 当前页 {{ protectedBackupCount }} 份受保护</span>
          </div>
          <div class="backup-list">
            <div v-for="b in backups" :key="b.ref" class="brow">
              <span class="bv mono">{{ b.targetVersion ? `${showVersion(b.version)} → ${showVersion(b.targetVersion)}` : showVersion(b.version) }}</span>
              <div class="btags">
                <Badge>{{ MODE_LABEL[b.mode] || '其他方式' }}</Badge>
                <Badge v-if="b.orphan" tone="neutral">历史镜像标签</Badge>
                <Badge v-if="b.unowned" tone="orange">归属未知 · 不清理</Badge>
                <Badge v-else-if="b.protected" tone="orange">当前回滚保护</Badge>
              </div>
              <span class="bref"><CopyText :text="b.ref" /></span>
              <span class="bt muted" :title="dateTime(b.createdAt)">{{ b.createdAt ? relative(b.createdAt) : '—' }}</span>
              <Btn size="sm" variant="ghost" :loading="bDeleting === b.ref" :disabled="Boolean(bDeleting) || b.protected" :title="b.unowned ? '无法确认实例归属，不允许删除' : b.protected ? '更新进行中，当前回滚备份不可删除' : `删除备份 ${b.ref}`" :aria-label="`删除备份 ${b.ref}`" @click="removeBackup(b)"><Trash2 /></Btn>
            </div>
          </div>
          <Pager :page="bPage" :page-size="10" :total="bTotal" :disabled="bLoading || Boolean(bDeleting)" @update:page="loadBackups" />
        </template>
      </Card>
    </Disclosure>

    <Disclosure title="更新失败日志" :summary="log ? '最近一次失败或回滚记录已加载' : '最近一次失败或回滚记录'" :open="logOpen" @update:open="logOpen = $event">
      <div ref="logCard">
        <Card title="脱敏日志" subtitle="最近一次更新失败或回滚时的日志。">
          <template #icon><FileWarning /></template>
          <template #actions>
            <Btn size="sm" variant="ghost" :loading="logLoading" @click="loadLog"><RefreshCw /> 刷新</Btn>
          </template>
          <p v-if="logError" class="err"><TriangleAlert /> {{ logError }}</p>
          <div v-else-if="log === null" class="sk"><Skeleton h="60px" /></div>
          <Empty v-else-if="!log.trim()" title="没有失败记录" detail="更新一直很顺利。" />
          <pre v-else class="log-body">{{ log }}</pre>
        </Card>
      </div>
    </Disclosure>
  </Page>
</template>

<style scoped>
.ver {
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  gap: 12px 20px;
  justify-content: center;
}
.update-hero {
  overflow: hidden;
  position: relative;
  background: linear-gradient(145deg, color-mix(in srgb, var(--rome-primary-solid) 15%, var(--rome-glass)), color-mix(in srgb, var(--surface) 92%, transparent));
  border-color: color-mix(in srgb, var(--rome-primary-solid) 28%, var(--border));
  box-shadow: var(--glass-specular), 0 22px 48px -30px color-mix(in srgb, var(--rome-primary-solid) 54%, transparent);
}
.update-hero::before {
  position: absolute;
  inset: 0 0 auto;
  height: 1px;
  content: '';
  background: linear-gradient(90deg, transparent, color-mix(in srgb, var(--rome-primary-solid) 68%, var(--rome-glass-highlight)), transparent);
  opacity: 0.7;
}
.hero-kicker {
  display: flex;
  align-items: center;
  gap: 8px;
  color: var(--text-2);
  font-size: 12px;
  font-weight: 650;
}
.hero-icon {
  display: grid;
  place-items: center;
  width: 28px;
  height: 28px;
  border-radius: 9px;
  color: var(--rome-primary-contrast);
  background: color-mix(in srgb, var(--rome-primary-solid) 68%, var(--accent-soft));
}
.hero-icon svg {
  width: 16px;
  height: 16px;
}
.hero-kicker-note {
  margin-left: auto;
  color: var(--text-3);
  font-size: 11.5px;
  font-weight: 450;
}
.hero-center {
  display: flex;
  flex-direction: column;
  align-items: center;
  gap: 12px;
  margin: 22px 0 18px;
  text-align: center;
}
.vstate {
  align-items: center;
  justify-content: center;
  padding: 4px 6px;
  border: 1px solid color-mix(in srgb, var(--rome-primary-solid) 18%, var(--border));
  border-radius: 999px;
  background: color-mix(in srgb, var(--surface-sunken) 54%, transparent);
}
.hero-center .vstate {
  justify-content: center;
}
.hero-caption {
  margin: 0;
  font-size: 12.5px;
  color: var(--text-2);
}
.vcol {
  display: flex;
  flex-direction: column;
  gap: 2px;
}
.lab {
  font-size: 11.5px;
  color: var(--text-3);
}
.big {
  font-size: 22px;
  font-weight: 650;
  letter-spacing: -0.01em;
  font-variant-numeric: tabular-nums;
}
.arrow {
  width: 22px;
  height: 22px;
  color: var(--text-3);
  transform: rotate(90deg);
}
.arrow.hot {
  color: var(--rome-primary-solid);
}
.vstate {
  display: flex;
  gap: 6px;
}
.vacts {
  display: flex;
  flex-wrap: wrap;
  gap: 8px;
  justify-content: center;
}
.meta {
  display: flex;
  flex-wrap: wrap;
  gap: 4px 18px;
  margin-top: 12px;
  font-size: 12px;
  color: var(--text-3);
}
.meta b {
  font-weight: 500;
  color: var(--text-2);
}
.meta a {
  color: var(--accent);
}
.rel {
  margin-top: 14px;
}
.rel-h {
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  gap: 4px 12px;
  margin-bottom: 8px;
  font-size: 13px;
}
.ext {
  display: inline-flex;
  align-items: center;
  gap: 3px;
  font-size: 12px;
  color: var(--accent);
}
.ext svg {
  width: 12px;
  height: 12px;
}
.log-body {
  max-height: 340px;
  overflow: auto;
  margin: 0;
  padding: 10px 12px;
  border-radius: var(--radius-md);
  background: color-mix(in srgb, var(--rome-glass) 72%, var(--surface-sunken));
  box-shadow: inset 0 0 0 0.5px var(--border);
  font-family: var(--font-mono);
  font-size: 12px;
  line-height: 1.6;
  white-space: pre-wrap;
  overflow-wrap: anywhere;
  color: var(--text-2);
}
.small {
  font-size: 12px;
}
.tip {
  margin-top: 12px;
}
.divider {
  height: 0.5px;
  margin: 16px 0 14px;
  background: var(--hairline);
}
.ign {
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  gap: 6px;
}
.source-line {
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  gap: 6px 12px;
  margin: 0 6px 8px;
  padding: 9px 10px;
  border: 1px solid var(--hairline);
  border-radius: 12px;
  background: color-mix(in srgb, var(--surface-sunken) 62%, transparent);
  font-size: 12px;
}
.source-label {
  color: var(--text-3);
}
.source-link {
  color: var(--accent);
  overflow-wrap: anywhere;
}
.chip {
  display: inline-flex;
  align-items: center;
  gap: 2px;
  height: 28px;
  padding: 0 4px 0 10px;
  border-radius: 999px;
  font-size: 12px;
  background: var(--fill-2);
}
.chip button {
  display: grid;
  place-items: center;
  width: 22px;
  height: 22px;
  border-radius: 50%;
  color: var(--text-3);
}
.chip button:hover {
  color: var(--red);
  background: var(--fill);
}
.chip button svg {
  width: 12px;
  height: 12px;
}
.brow {
  display: grid;
  grid-template-columns: minmax(140px, auto) auto minmax(0, 1fr) 90px auto;
  align-items: center;
  gap: 12px;
  min-height: 36px;
  font-size: 12.5px;
  border-bottom: 0.5px solid var(--hairline);
}
.backup-heading {
  display: flex;
  align-items: center;
  justify-content: space-between;
  margin: 0 0 4px;
  font-size: 12px;
  font-weight: 650;
  color: var(--text-2);
}
.backup-list {
  overflow: hidden;
  border-radius: var(--radius-md);
  background: color-mix(in srgb, var(--surface-sunken) 78%, transparent);
  box-shadow: inset 0 0 0 0.5px var(--hairline);
}
.backup-list .brow {
  position: relative;
}
.bv {
  min-width: 0;
  overflow-wrap: anywhere;
  font-variant-numeric: tabular-nums;
}
.backup-card,
.update-hero {
  border-radius: 26px;
}
:deep(.update-hero + .sec),
:deep(.backup-card),
:deep(.sec) {
  border-color: color-mix(in srgb, var(--rome-primary-solid) 14%, var(--border));
  box-shadow: var(--glass-specular), 0 16px 38px -30px var(--accent-glow, color-mix(in srgb, var(--accent) 44%, transparent));
}
:deep(.sec .head h3) {
  font-family: var(--font-rome);
  font-size: 17px;
}
.backup-list .brow {
  padding: 8px 10px;
  border-color: var(--hairline);
}
.backup-list .brow:last-child {
  border-bottom: 0;
}
.btags {
  display: inline-flex;
  flex-wrap: wrap;
  align-items: center;
  gap: 6px;
}
.bref {
  min-width: 0;
  overflow: hidden;
  font-size: 11.5px;
  color: var(--text-2);
}
.bref :deep(*) {
  min-width: 0;
  max-width: 100%;
}
.bref :deep(button),
.bref :deep(span) {
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
}
.bt {
  font-size: 12px;
  text-align: right;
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
  gap: 8px;
}
@container (max-width: 640px) {
  .hero-kicker-note {
    display: none;
  }
  .hero-center {
    margin: 18px 0 16px;
  }
  .vacts {
    width: 100%;
  }
  .brow {
    grid-template-columns: minmax(0, 1fr) auto auto;
    padding: 6px 0;
  }
  .bv {
    font-size: 12px;
  }
  .bref {
    grid-column: 1 / -1;
    padding-top: 2px;
  }
  .bt {
    display: none;
  }
}
.hero, .backup-card, :deep(.backup-card) { border-radius: 20px; }
.update-stages { display: flex; flex-wrap: wrap; gap: 8px; margin: 0; padding: 0; list-style: none; }
.update-stages li { display: inline-flex; align-items: center; gap: 6px; min-height: 28px; padding: 4px 10px; border: 1px solid var(--border); border-radius: 999px; background: color-mix(in srgb, var(--surface-raised) 78%, transparent); color: var(--text-2); font-size: 12px; line-height: 1.3; transition: border-color 0.2s ease, background 0.2s ease, color 0.2s ease; }
.update-stages .stage-mark { display: grid; place-items: center; width: 20px; height: 20px; border-radius: 50%; background: var(--fill-2); color: var(--text-3); font-size: 11px; font-weight: 700; }
.update-stages .stage-active { border-color: color-mix(in srgb, var(--accent) 55%, var(--border)); background: color-mix(in srgb, var(--accent) 12%, var(--surface-raised)); color: var(--text); }
.update-stages .stage-active .stage-mark { background: var(--accent-soft); color: var(--accent); }
.update-stages .stage-done .stage-mark { background: color-mix(in srgb, var(--green) 16%, var(--surface-raised)); color: var(--green); }
.update-stages .stage-failed, .update-stages .stage-rolled-back { background: color-mix(in srgb, var(--red) 12%, var(--surface-raised)); color: var(--red); }
.update-stages .stage-rolled-back { border-color: color-mix(in srgb, var(--orange) 55%, var(--border)); background: color-mix(in srgb, var(--orange) 12%, var(--surface-raised)); color: var(--orange); }
.update-stages .stage-failed .stage-mark { background: color-mix(in srgb, var(--red) 18%, var(--surface-raised)); color: var(--red); }
.update-stages .stage-rolled-back .stage-mark { background: color-mix(in srgb, var(--orange) 18%, var(--surface-raised)); color: var(--orange); }
.stage-state { font-size: 11px; font-weight: 650; }
@media (prefers-reduced-motion: reduce) { .update-stages li { transition: none; } }
</style>
