<script lang="ts">
import { ref as sharedRef } from 'vue'
const sharedSavingPreset = sharedRef<'personal' | 'reasoning' | 'pool' | null>(null)
</script>

<script setup lang="ts">
import { computed, ref, watch, type Component } from 'vue'
import { Brain, Gauge, Layers3, Sparkles } from '@lucide/vue'
import { api, ApiError } from '@/api/client'
import { confirmAction } from '@/stores/dialogs'
import { toast } from '@/stores/ui'
import { errorDetail, errorTitle } from '@/utils/errors'
import Btn from '@/components/ui/Btn.vue'
import {
  AFFINITY_FIELDS,
  CONCURRENCY_FIELDS,
  QUOTA_MONITOR_FIELDS,
  TIMEOUT_FIELDS,
} from './fields'

type SettingPath = '/settings/timeouts' | '/settings/affinity' | '/settings/concurrency' | '/settings/quota-monitor'
type SettingPatch = Record<string, boolean | number>
type RevisionedSettings = { revision?: string }

interface Preset {
  id: 'personal' | 'reasoning' | 'pool'
  title: string
  description: string
  icon: Component
  writes: Partial<Record<SettingPath, SettingPatch>>
}

const PRESETS: Preset[] = [
  {
    id: 'personal',
    title: '个人日常',
    description: '适合聊天和写代码。兼顾响应速度，额度快用完时自动暂停。',
    icon: Gauge,
    writes: {
      '/settings/timeouts': { connect: 10, firstByte: 30, idle: 120, total: 600, uploadMinKBps: 256 },
      '/settings/affinity': { ttlMinutes: 30 },
      '/settings/quota-monitor': { enabled: true, intervalSeconds: 300, thresholdPercent: 95 },
    },
  },
  {
    id: 'reasoning',
    title: '深度推理',
    description: '给模型更长的思考和回答时间，减少长任务中断。',
    icon: Brain,
    writes: {
      '/settings/timeouts': { connect: 15, firstByte: 120, idle: 180, total: 900, uploadMinKBps: 256 },
      '/settings/affinity': { ttlMinutes: 45 },
    },
  },
  {
    id: 'pool',
    title: '多号池并发',
    description: '多个账号轮流使用。限制每个渠道同时处理的请求数，定期检查额度。',
    icon: Layers3,
    writes: {
      '/settings/timeouts': { connect: 10, firstByte: 45, idle: 120, total: 600, uploadMinKBps: 256 },
      '/settings/affinity': { ttlMinutes: 20 },
      '/settings/concurrency': { enabled: true, queueWaitSeconds: 30, defaultMaxConcurrent: 4 },
      '/settings/quota-monitor': { enabled: true, intervalSeconds: 180, thresholdPercent: 90 },
    },
  },
]

const FIELD_LABELS: Record<SettingPath, Record<string, { label: string; unit?: string }>> = {
  '/settings/timeouts': Object.fromEntries(TIMEOUT_FIELDS.map((field) => [field.key, { label: field.label, unit: field.unit }])),
  '/settings/affinity': Object.fromEntries(AFFINITY_FIELDS.map((field) => [field.key, { label: field.label, unit: field.unit }])),
  '/settings/concurrency': Object.fromEntries(CONCURRENCY_FIELDS.map((field) => [field.key, { label: field.label, unit: field.unit }])),
  '/settings/quota-monitor': Object.fromEntries(QUOTA_MONITOR_FIELDS.map((field) => [field.key, { label: field.label, unit: field.unit }])),
}

const saving = sharedSavingPreset
const emit = defineEmits<{ applied: [paths: string[]] }>()

const groupNames: Record<SettingPath, string> = {
  '/settings/timeouts': '请求等待时间',
  '/settings/affinity': '会话固定渠道',
  '/settings/concurrency': '渠道并发',
  '/settings/quota-monitor': '额度监控',
}
type SettingSnapshot = Record<string, unknown>
const snapshot = ref<Partial<Record<SettingPath, SettingSnapshot>>>({})
const checking = ref(true)
const incomplete = computed(() => Object.keys(snapshot.value).length < Object.keys(groupNames).length)
const current = computed(() => {
  if (incomplete.value) return undefined
  return PRESETS.find(preset => writeEntries(preset).every(
  ({ path, key, value }) => snapshot.value[path]?.[key] === value,
  ))
})
type ConflictItem = { preset: Preset; path: SettingPath; patch: SettingPatch }
const conflictItems = ref<ConflictItem[]>([])
const conflictGroups = computed(() => [...new Set(conflictItems.value.map(item => groupNames[item.path]))])
let snapshotController: AbortController | null = null

async function refreshSnapshot(): Promise<void> {
  snapshotController?.abort()
  const controller = new AbortController()
  snapshotController = controller
  checking.value = true
  const values: typeof snapshot.value = {}
  await Promise.allSettled((Object.keys(groupNames) as SettingPath[]).map(async path => {
    const { data } = await api.get<SettingSnapshot>(path, undefined, controller.signal)
    if (data) values[path] = data
  }))
  if (controller.signal.aborted || snapshotController !== controller) return
  snapshot.value = values
  checking.value = false
}
// A preset owns only the keys listed in its writes. Recheck after partial writes and conflicts too.
watch(saving, pending => {
  if (pending) {
    checking.value = true
    snapshotController?.abort()
    return
  }
  void refreshSnapshot()
}, { immediate: true })

function valueText(path: SettingPath, key: string, value: boolean | number): string {
  if (typeof value === 'boolean') return value ? '开启' : '关闭'
  const unit = FIELD_LABELS[path][key]?.unit
  return unit ? String(value) + ' ' + unit : String(value)
}

function writeEntries(preset: Preset): Array<{ path: SettingPath; key: string; value: boolean | number }> {
  const entries: Array<{ path: SettingPath; key: string; value: boolean | number }> = []
  for (const [path, patch] of Object.entries(preset.writes) as Array<[SettingPath, SettingPatch | undefined]>) {
    if (!patch) continue
    for (const [key, value] of Object.entries(patch)) entries.push({ path, key, value })
  }
  return entries
}

function confirmationDetail(preset: Preset): string {
  return [
    '以下设置将对所有用户生效。各组分别保存，部分失败时，已保存的设置仍会生效。',
    ...writeEntries(preset).map(({ path, key, value }) => groupNames[path] + ' · ' + FIELD_LABELS[path][key].label + ' → ' + valueText(path, key, value)),
  ].join('\n')
}

function failureText(err: unknown): string {
  if (err instanceof ApiError && err.code === 'REVISION_CONFLICT') return '设置已在别处修改，未覆盖。'
  const title = errorTitle(err)
  const detail = errorDetail(err)?.replace(/\s*\n\s*/g, '；')
  return detail ? title + '：' + detail : title
}

async function applyPreset(preset: Preset): Promise<void> {
  if (saving.value) return
  const confirmed = await confirmAction({
    title: '应用「' + preset.title + '」预设？',
    detail: confirmationDetail(preset),
    confirmText: '应用预设',
  })
  if (!confirmed || saving.value) return

  saving.value = preset.id
  conflictItems.value = []
  const appliedPaths: string[] = []
  const failures: string[] = []
  const writes = Object.entries(preset.writes) as Array<[SettingPath, SettingPatch | undefined]>
  try {
    for (const [path, patch] of writes) {
      if (!patch) continue
      try {
        const latest = await api.get<RevisionedSettings>(path)
        const revision = latest.data?.revision
        if (!revision) throw new Error('未读取到最新版本，已跳过本组')
        await api.patch(path, patch, { ifMatch: revision })
        appliedPaths.push(path)
      } catch (err) {
        if (err instanceof ApiError && err.code === 'REVISION_CONFLICT') {
          conflictItems.value.push({ preset, path, patch })
        }
        failures.push(groupNames[path] + '：' + failureText(err))
      }
    }

    if (appliedPaths.length > 0) emit('applied', appliedPaths)
    if (!failures.length) {
      toast('已应用「' + preset.title + '」预设', 'success', '已更新 ' + appliedPaths.length + ' 组设置。')
    } else {
      const detail = ['成功 ' + appliedPaths.length + ' 组，失败 ' + failures.length + ' 组。', ...failures].join('\n')
      toast(appliedPaths.length ? '预设已部分应用' : '预设应用失败', appliedPaths.length ? 'warning' : 'error', detail, 9000)
    }
  } finally {
    saving.value = null
  }
}

async function retryConflicts(): Promise<void> {
  if (saving.value || !conflictItems.value.length) return
  const pending = [...conflictItems.value]
  const preset = pending[0].preset
  const remaining: ConflictItem[] = []
  const appliedPaths: string[] = []
  const failures: string[] = []
  saving.value = preset.id
  try {
    for (const item of pending) {
      try {
        const latest = await api.get<RevisionedSettings>(item.path)
        const revision = latest.data?.revision
        if (!revision) throw new Error('未读取到最新版本，已跳过本组')
        await api.patch(item.path, item.patch, { ifMatch: revision })
        appliedPaths.push(item.path)
      } catch (err) {
        if (err instanceof ApiError && err.code === 'REVISION_CONFLICT') remaining.push(item)
        failures.push(groupNames[item.path] + '：' + failureText(err))
      }
    }
    conflictItems.value = remaining
    if (appliedPaths.length > 0) emit('applied', appliedPaths)
    if (!failures.length) {
      toast('冲突项已重试并应用', 'success', '已更新 ' + appliedPaths.length + ' 组设置。')
    } else {
      const detail = ['成功 ' + appliedPaths.length + ' 组，失败 ' + failures.length + ' 组。', ...failures].join('\n')
      toast(appliedPaths.length ? '冲突项已部分应用' : '冲突项重试失败', appliedPaths.length ? 'warning' : 'error', detail, 9000)
    }
  } finally {
    saving.value = null
  }
}
</script>

<template>
  <section class="presets" aria-labelledby="presets-title">
    <header class="intro">
      <div class="intro-icon" aria-hidden="true"><Sparkles /></div>
      <div>
        <h2 id="presets-title">场景预设</h2>
        <p>选择适合的使用场景，确认后对所有用户生效。未列出的设置保持不变。</p>
        <p role="status">
          <span>{{ saving ? '正在应用预设…' : checking ? '正在核对当前设置…' : current ? '当前已应用 · ' + current.title : incomplete ? '部分配置读取失败，暂时无法判断当前预设' : '自定义参数' }}</span>
          <Btn v-if="incomplete && !saving" size="sm" variant="ghost" @click="refreshSnapshot">刷新</Btn>
        </p>
        <p v-if="conflictGroups.length" class="conflict-note" role="alert">
          版本冲突分组：{{ conflictGroups.join('、') }}
          <Btn size="sm" variant="primary" :loading="Boolean(saving)" :disabled="Boolean(saving)" @click="retryConflicts">刷新并重试冲突项</Btn>
        </p>
      </div>
    </header>

    <div class="preset-grid">
      <article v-for="preset in PRESETS" :key="preset.id" class="preset-card" :class="{ current: !checking && current === preset }">
        <div class="preset-icon" aria-hidden="true"><component :is="preset.icon" /></div>
        <h3>{{ preset.title }}</h3>
        <p class="description">{{ preset.description }}</p>
        <details>
          <summary>查看具体变更</summary>
          <ul>
            <li v-for="entry in writeEntries(preset)" :key="entry.path + entry.key">
              {{ FIELD_LABELS[entry.path][entry.key].label }}
              <span>{{ valueText(entry.path, entry.key, entry.value) }}</span>
            </li>
          </ul>
        </details>
        <div class="preset-operation">
          <p v-if="!checking && current === preset" class="applied">当前已应用</p>
          <Btn
            v-else
            variant="primary"
            block
            :loading="saving === preset.id"
            :disabled="saving !== null"
            @click="applyPreset(preset)"
          >
            应用预设
          </Btn>
        </div>
      </article>
    </div>
  </section>
</template>

<style scoped>
.presets {
  min-width: 0;
  padding: 20px;
  border: 1px solid var(--border);
  border-radius: 16px;
  background: var(--glass-bg);
  box-shadow: var(--glass-specular), var(--shadow-sm);
  -webkit-backdrop-filter: var(--glass-blur);
  backdrop-filter: var(--glass-blur);
}
.intro {
  display: flex;
  align-items: flex-start;
  gap: 11px;
  margin-bottom: 16px;
}
.intro-icon,
.preset-icon {
  display: inline-flex;
  align-items: center;
  justify-content: center;
  flex: 0 0 auto;
  color: var(--accent);
  background: var(--accent-soft);
  border: 1px solid color-mix(in srgb, var(--accent-line) 50%, transparent);
}
.intro-icon {
  width: 34px;
  height: 34px;
  border-radius: 9px;
}
.intro-icon svg {
  width: 17px;
  height: 17px;
}
h2 {
  font-size: 16px;
  font-weight: 650;
  letter-spacing: -0.02em;
}
.intro p {
  margin-top: 4px;
  font-size: 12px;
  line-height: 1.5;
  color: var(--text-3);
}
.conflict-note {
  display:flex;
  flex-wrap:wrap;
  align-items:center;
  gap:8px;
  color:var(--danger, var(--text));
}
.preset-grid {
  display: grid;
  grid-template-columns: repeat(3, minmax(0, 1fr));
  gap: 12px;
}
.preset-card {
  display: flex;
  flex-direction: column;
  min-width: 0;
  padding: 16px;
  border: 1px solid var(--border);
  border-radius: 12px;
  min-height: 250px;
  background: color-mix(in srgb, var(--surface-solid) 88%, var(--surface-sunken));
  box-shadow: inset 0 1px 0 var(--rome-glass-highlight), 0 1px 2px rgb(15 23 42 / 4%);
  transition: border-color 0.2s ease, background 0.2s ease, box-shadow 0.2s ease, transform 0.2s ease;
}
.preset-card:hover {
  border-color: color-mix(in srgb, var(--accent) 48%, var(--border));
  background: color-mix(in srgb, var(--accent-soft) 32%, var(--surface-solid));
  box-shadow: var(--shadow-sm);
  transform: translateY(-1px);
}
.preset-icon {
  width: 34px;
  height: 34px;
  margin-bottom: 12px;
  border-radius: 9px;
}
.preset-icon svg {
  width: 17px;
  height: 17px;
}
h3 {
  font-size: 14px;
  font-weight: 650;
  line-height: 1.35;
}
.description {
  min-height: 38px;
  margin-top: 6px;
  font-size: 12px;
  line-height: 1.55;
  color: var(--text-2);
}
.preset-card.current {
  border-color: var(--accent);
  background: color-mix(in srgb, var(--accent-soft) 36%, var(--surface-solid));
  box-shadow: 0 0 0 3px color-mix(in srgb, var(--accent) 14%, transparent);
}
.preset-operation { display:flex; align-items:center; min-height:38px; margin-top:auto; }
.applied { width:100%; margin:0; text-align:center; padding:8px 0; font-size:13px; font-weight:600; color:var(--accent); background:var(--accent-soft); border:1px solid var(--accent-line); border-radius:9px; }
details { margin:10px 0 14px; font-size:12px; color:var(--text-2); }
summary { cursor:pointer; padding:6px 0; font-weight:600; color:var(--text); }
ul { list-style:none; padding:0; }
li { display:flex; justify-content:space-between; flex-wrap:wrap; gap:4px; padding:5px 0; border-top:1px solid var(--hairline); }
li span { font-variant-numeric:tabular-nums; color:var(--text); }
.preset-card :deep(.btn) { margin:0; }
@container (max-width: 885px) {
  .preset-grid {
    grid-template-columns: 1fr;
  }
  .description {
    min-height: 0;
  }
}
@media (prefers-reduced-motion: reduce) {
  .preset-card {
    transition: border-color 0.01ms, background 0.01ms;
  }
  .preset-card:hover {
    transform: none;
  }
}
@media (prefers-reduced-transparency: reduce) {
  .presets,
  .preset-card {
    background: var(--glass-bg-strong);
    -webkit-backdrop-filter: none;
    backdrop-filter: none;
  }
}
</style>
