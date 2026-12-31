<script lang="ts">
import { ref as sharedRef } from 'vue'
const sharedSavingPreset = sharedRef<'personal' | 'reasoning' | 'pool' | null>(null)
</script>

<script setup lang="ts">
import type { Component } from 'vue'
import { Brain, Gauge, Layers3, Sparkles } from '@lucide/vue'
import { api } from '@/api/client'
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
  tags: string[]
  writes: Partial<Record<SettingPath, SettingPatch>>
}

const PRESETS: Preset[] = [
  {
    id: 'personal',
    title: '个人自用推荐',
    description: '平衡速度与稳定，适合日常个人开发与对话',
    icon: Gauge,
    tags: ['首字 30 秒', '会话 30 分钟', '阈值 95%'],
    writes: {
      '/settings/timeouts': { connect: 10, firstByte: 30, idle: 120, total: 600, uploadMinKBps: 256 },
      '/settings/affinity': { ttlMinutes: 30 },
      '/settings/quota-monitor': { enabled: true, intervalSeconds: 300, thresholdPercent: 95 },
    },
  },
  {
    id: 'reasoning',
    title: '长思考 / 推理优化',
    description: '放宽首字与流式空闲等待，避免深度思考模型中途断流',
    icon: Brain,
    tags: ['首字 120 秒', '空闲 180 秒', '总时长 15 分钟'],
    writes: {
      '/settings/timeouts': { connect: 15, firstByte: 120, idle: 180, total: 900, uploadMinKBps: 256 },
      '/settings/affinity': { ttlMinutes: 45 },
    },
  },
  {
    id: 'pool',
    title: '多号池高稳模式',
    description: '开启渠道并发保护，默认渠道并发上限 4，每 180 秒检查额度，适合多账号轮询',
    icon: Layers3,
    tags: ['并发上限 4', '排队 30 秒', '阈值 90%'],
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
    '每个设置区块都会先读取最新 revision，再按下面的精确参数执行 PATCH。',
    ...writeEntries(preset).map(({ path, key, value }) => path + '.' + key + ' = ' + valueText(path, key, value)),
  ].join('\n')
}

function failureText(err: unknown): string {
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
  if (!confirmed) return

  saving.value = preset.id
  const appliedPaths: string[] = []
  const failures: string[] = []
  const writes = Object.entries(preset.writes) as Array<[SettingPath, SettingPatch | undefined]>
  try {
    for (const [path, patch] of writes) {
      if (!patch) continue
      try {
        const latest = await api.get<RevisionedSettings>(path)
        const revision = latest.data?.revision
        if (!revision) throw new Error('服务端未返回 revision，未写入此设置区块')
        await api.patch(path, patch, { ifMatch: revision })
        appliedPaths.push(path)
      } catch (err) {
        failures.push(path + '：' + failureText(err))
      }
    }

    if (appliedPaths.length > 0) emit('applied', appliedPaths)
    if (!failures.length) {
      toast('已应用「' + preset.title + '」预设', 'success', '已更新 ' + appliedPaths.length + ' 个设置区块。')
    } else {
      const detail = ['成功 ' + appliedPaths.length + ' 个，失败 ' + failures.length + ' 个。', ...failures].join('\n')
      toast(appliedPaths.length ? '预设已部分应用' : '预设应用失败', appliedPaths.length ? 'warning' : 'error', detail, 9000)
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
        <h2 id="presets-title">一键推荐预设</h2>
        <p>不用逐个研究参数，选择一套配置即可快速调整常用运行策略。</p>
      </div>
    </header>

    <div class="preset-grid">
      <article v-for="preset in PRESETS" :key="preset.id" class="preset-card">
        <div class="preset-icon" aria-hidden="true"><component :is="preset.icon" /></div>
        <h3>{{ preset.title }}</h3>
        <p class="description">{{ preset.description }}</p>
        <ul class="tags" aria-label="关键参数">
          <li v-for="tag in preset.tags" :key="tag">{{ tag }}</li>
        </ul>
        <Btn
          variant="primary"
          block
          :loading="saving === preset.id"
          :disabled="saving !== null"
          @click="applyPreset(preset)"
        >
          应用预设
        </Btn>
      </article>
    </div>
  </section>
</template>

<style scoped>
.presets {
  min-width: 0;
  padding: 20px;
  border: 1px solid var(--border);
  border-radius: 20px;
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
}
.intro-icon {
  width: 34px;
  height: 34px;
  border-radius: 11px;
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
  border-radius: 16px;
  background: var(--glass-bg-strong);
  box-shadow: var(--glass-specular);
  transition: border-color 0.2s ease, background 0.2s ease, transform 0.2s ease;
}
.preset-card:hover {
  border-color: var(--accent);
  background: var(--accent-soft);
  transform: translateY(-2px);
}
.preset-icon {
  width: 36px;
  height: 36px;
  margin-bottom: 12px;
  border-radius: 12px;
}
.preset-icon svg {
  width: 18px;
  height: 18px;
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
.tags {
  display: flex;
  flex-wrap: wrap;
  gap: 6px;
  margin: 14px 0 16px;
  list-style: none;
}
.tags li {
  padding: 4px 8px;
  border: 1px solid var(--border);
  border-radius: 999px;
  color: var(--accent);
  background: var(--accent-soft);
  font-size: 11px;
  line-height: 1.2;
  white-space: nowrap;
}
.preset-card :deep(.btn) {
  margin-top: auto;
}
@media (max-width: 820px) {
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
