<script setup lang="ts">
import { onMounted, ref, watch } from 'vue'
import { ImagePlay, RefreshCw } from '@lucide/vue'
import { api } from '@/api/client'
import { oauthBus } from '../oauth/oauthApi'
import { goPage } from '@/links'
import Page from '@/components/ui/Page.vue'
import Btn from '@/components/ui/Btn.vue'
import MediaSettingsCard from './MediaSettingsCard.vue'
import SourcesCard from './SourcesCard.vue'
import ImageAccounts from './ImageAccounts.vue'
import XaiModels from './XaiModels.vue'

const imageModels = ref<string[]>([])
const videoModels = ref<string[]>([])

async function loadModelChoices(): Promise<void> {
  const list = async (type: string) => {
    try {
      return (await api.get<{ modelId: string }[]>('/models', { type, pageSize: 200 })).data.map((m) => m.modelId)
    } catch {
      return []
    }
  }
  ;[imageModels.value, videoModels.value] = await Promise.all([list('image'), list('video')])
}
onMounted(loadModelChoices)

const img = ref<InstanceType<typeof MediaSettingsCard> | null>(null)
const vid = ref<InstanceType<typeof MediaSettingsCard> | null>(null)
const imgSrc = ref<InstanceType<typeof SourcesCard> | null>(null)
const vidSrc = ref<InstanceType<typeof SourcesCard> | null>(null)
const accounts = ref<InstanceType<typeof ImageAccounts> | null>(null)
const xai = ref<InstanceType<typeof XaiModels> | null>(null)

/** Model names and account authorisations are shared between panels; refresh the dependants. */
function onModelsChanged(): void {
  img.value?.reload()
  vid.value?.reload()
  loadModelChoices()
}
function onSourcesChanged(): void {
  imgSrc.value?.reload()
  vidSrc.value?.reload()
  accounts.value?.reload()
}
watch(() => oauthBus.version, onSourcesChanged)
function refreshAll(): void {
  onModelsChanged()
  onSourcesChanged()
  xai.value?.reload()
}
</script>

<template>
  <Page title="图片与视频" subtitle="管理 GPT、Grok、Gemini 和 OpenDesign 的图片与视频生成接口、模型、缓存及可用账号。">
    <template #actions>
      <Btn @click="goPage('/media')"><ImagePlay /> 查看媒体日志</Btn>
      <Btn icon title="刷新" @click="refreshAll"><RefreshCw /></Btn>
    </template>
    <p class="expert-notice" role="note">当前状态：先配置图片或视频来源，再开始调用。</p>

    <div class="pair pair-settings">
      <MediaSettingsCard ref="img" kind="image" :model-choices="imageModels" />
      <MediaSettingsCard ref="vid" kind="video" :model-choices="videoModels" />
    </div>

    <div class="pair pair-sources">
      <SourcesCard ref="imgSrc" kind="image" @changed="onSourcesChanged" />
      <SourcesCard ref="vidSrc" kind="video" @changed="onSourcesChanged" />
    </div>

    <ImageAccounts ref="accounts" @changed="onSourcesChanged" />

    <XaiModels ref="xai" @changed="onModelsChanged" />
  </Page>
</template>

<style scoped>
.pair {
  display: grid;
  grid-template-columns: minmax(0, 1fr) minmax(0, 1fr);
  gap: 18px;
  align-items: stretch;
}
.pair-settings {
  position: relative;
}
.pair-settings::before {
  content: "";
  position: absolute;
  inset: -10px -14px;
  z-index: -1;
  border-radius: 30px;
  background: linear-gradient(135deg, color-mix(in srgb, var(--accent) 8%, transparent), transparent 62%);
  pointer-events: none;
}
.pair-sources {
  gap: 18px;
}
.pair > * {
  height: 100%;
}
@container (max-width: 900px) {
  .pair {
    grid-template-columns: minmax(0, 1fr);
  }
}

/* Rome glass grouping keeps the paired controls visually calm in both scenes. */
.pair-settings,
.pair-sources {
  isolation: isolate;
}
.pair-settings::after,
.pair-sources::after {
  content: '';
  position: absolute;
  inset: 8px -8px;
  z-index: -2;
  border-radius: 28px;
  background: radial-gradient(circle at 18% 0%, color-mix(in srgb, var(--accent) 12%, transparent), transparent 58%);
  pointer-events: none;
}
.pair-sources {
  position: relative;
}
.pair > :deep(.card), .pair > :deep(.settings-section) { border-radius: 20px; }
.pair > :deep(.card-body), .pair > :deep(.settings-section .body) { border-radius: 14px; }
.expert-notice { box-sizing: border-box; width: 100%; margin: 0 0 16px; padding: 10px 14px; border: 1px solid var(--border); border-radius: 14px; background: color-mix(in srgb, var(--surface-solid) 62%, transparent); color: var(--text-2); font-size: 13px; line-height: 1.5; overflow-wrap: anywhere; }
</style>
