<script setup lang="ts">
import { computed, onBeforeUnmount, onMounted, ref, watch } from 'vue'
import { api, type Schemas } from '@/api/client'
import CopyText from '@/components/ui/CopyText.vue'
import Segmented from '@/components/ui/Segmented.vue'

const props = withDefaults(defineProps<{ secret?: string | null; allowMcp?: boolean; compact?: boolean }>(), { secret: null, allowMcp: true, compact: false })
type Tab = 'claude' | 'codex' | 'openai' | 'mcp'
const origin = ref('')
const tab = ref<Tab>('claude')
const copiedSnippet = ref(false)
let disposed = false
let snippetResetTimer: number | undefined

const keyText = computed(() => props.secret || '<YOUR_API_KEY>')
const baseOrigin = computed(() => origin.value || (typeof window === 'undefined' ? '' : window.location.origin))
const v1Origin = computed(() => `${baseOrigin.value}/v1`)
const mcpUrl = computed(() => `${baseOrigin.value}/mcp`)
const options = computed(() => ([
  { value: 'claude' as Tab, label: 'Claude Code' },
  { value: 'codex' as Tab, label: 'Codex' },
  { value: 'openai' as Tab, label: 'OpenAI 通用' },
  ...(props.allowMcp !== false ? [{ value: 'mcp' as Tab, label: 'MCP' }] : []),
]))

function cleanPublicUrl(value: string | null | undefined): string {
  const fallback = typeof window === 'undefined' ? '' : window.location.origin
  const raw = value?.trim() || fallback
  return raw.replace(/\/+$/, '').replace(/\/ui$/i, '') || fallback
}
async function loadOrigin(): Promise<void> {
  try {
    const res = await api.get<Schemas['WebUiSettingsData']>('/settings/web-ui')
    if (!disposed) origin.value = cleanPublicUrl(res.data.publicUrl)
  } catch {
    if (!disposed) origin.value = cleanPublicUrl('')
  }
}
watch(() => props.allowMcp, (allowed) => { if (allowed === false && tab.value === 'mcp') tab.value = 'claude' })
watch(tab, () => { copiedSnippet.value = false })
onMounted(loadOrigin)
onBeforeUnmount(() => {
  disposed = true
  if (snippetResetTimer !== undefined) window.clearTimeout(snippetResetTimer)
})

function markSnippetCopied(): void {
  copiedSnippet.value = true
  if (snippetResetTimer !== undefined) window.clearTimeout(snippetResetTimer)
  snippetResetTimer = window.setTimeout(() => {
    copiedSnippet.value = false
    snippetResetTimer = undefined
  }, 1400)
}

const claude = computed(() => `export ANTHROPIC_BASE_URL="${baseOrigin.value}"\nexport ANTHROPIC_API_KEY="${keyText.value}"`)
const codex = computed(() => `export OPENAI_BASE_URL="${v1Origin.value}"\nexport OPENAI_API_KEY="${keyText.value}"`)
const openai = computed(() => `# Python\nfrom openai import OpenAI\nclient = OpenAI(base_url="${v1Origin.value}", api_key="${keyText.value}")\n\n# Node.js\nimport OpenAI from "openai"\nconst client = new OpenAI({ baseURL: "${v1Origin.value}", apiKey: "${keyText.value}" })\n\n# cURL\ncurl ${v1Origin.value}/chat/completions \\n  -H "Authorization: Bearer ${keyText.value}" \\n  -H "Content-Type: application/json" \\n  -d '{"model":"<MODEL>","messages":[{"role":"user","content":"Hello"}]}'`)
const mcp = computed(() => `{\n  "mcpServers": {\n    "sparrow": {\n      "url": "${mcpUrl.value}",\n      "headers": {\n        "Authorization": "Bearer ${keyText.value}"\n      }\n    }\n  }\n}`)
const currentSnippet = computed(() => ({ claude: claude.value, codex: codex.value, openai: openai.value, mcp: mcp.value }[tab.value]))
const currentDescription = computed(() => ({ claude: '入口：/v1/messages，兼容 Claude Code 的 Anthropic API 环境变量。', codex: '入口：/v1/responses，配置后可直接用于 Codex。', openai: '入口：/v1/chat/completions，适用于 OpenAI SDK 与兼容客户端。', mcp: '标准 MCP 配置，客户端会通过 Bearer Header 访问 Sparrow。' }[tab.value]))
</script>

<template>
  <section class="connect" :class="{ compact }" aria-label="客户端接入配置">
    <div class="connect-head">
      <div><h3>接入代码</h3><p>复制下面的配置，快速连接 Sparrow。</p></div>
      <div class="copy-control base-control"><span class="field-label">Base URL</span><CopyText :text="baseOrigin" :display="baseOrigin || '读取服务地址…'" mono /></div>
    </div>
    <Segmented v-model="tab" size="sm" :options="options" aria-label="选择客户端接入方式" class="tabs" />
    <p class="description">{{ currentDescription }}</p>
    <div class="snippet-box"><pre><code>{{ currentSnippet }}</code></pre><div class="copy-control snippet-copy"><CopyText :text="currentSnippet" :display="copiedSnippet ? '已复制' : '复制片段'" mono @copied="markSnippetCopied" /></div></div>
    <p v-if="!secret" class="placeholder-note">当前仅展示占位符，真实 API Key 只会在创建后的一次性弹窗中出现。</p>
  </section>
</template>

<style scoped>
.connect { display:flex; flex-direction:column; gap:10px; min-width:0; padding:0; border:0; border-radius:0; background:transparent; box-shadow:none; }
.connect-head { display:flex; align-items:flex-start; justify-content:space-between; gap:10px; min-width:0; }
h3 { margin:0; font-size:13px; font-weight:700; }
.connect-head p,.description,.placeholder-note { margin:3px 0 0; color:var(--text-3); font-size:11.5px; line-height:1.45; }
.copy-control { display:inline-flex; align-items:center; gap:5px; min-width:0; max-width:min(60%,320px); }
.connect-head :deep(.ct) { max-width:100%; }
.copy-feedback { flex:0 0 auto; color:var(--text-3); font-size:10.5px; white-space:nowrap; }
.field-label { flex:0 0 auto; color:var(--text-3); font-size:11px; white-space:nowrap; }
.tabs { align-self:flex-start; max-width:100%; }
.snippet-box { display:flex; flex-direction:column; gap:8px; min-width:0; padding:11px; border-radius:12px; background:color-mix(in srgb,var(--surface-solid) 92%,var(--accent-soft)); }
pre { margin:0; max-height:300px; overflow:auto; white-space:pre-wrap; overflow-wrap:anywhere; }
code { font:11.5px/1.55 var(--font-mono); color:var(--text); }
.snippet-copy { align-self:flex-end; max-width:100%; }
.snippet-copy .copy-feedback { color:var(--accent); }
@media (max-width:520px) { .connect-head { flex-direction:column; } .copy-control { max-width:100%; } .tabs { width:100%; overflow-x:auto; } .tabs :deep(button) { padding-inline:9px; } }
</style>
