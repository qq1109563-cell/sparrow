<script setup lang="ts">
import { computed } from 'vue'
import type { Schemas } from '@/api/client'
import { dateTime, integer, ms } from '@/utils/format'
import { goPage, openAccount, openApiKey, openModel } from '@/links'
import Badge from '@/components/ui/Badge.vue'
import CopyText from '@/components/ui/CopyText.vue'
import DetailSection from '@/components/DetailSection.vue'
import Disclosure from '@/components/ui/Disclosure.vue'
import McpResult from './McpResult.vue'
import { bytes, errorLabel, STATUS_LABEL, STATUS_TONE, subjectOf, toolIcon, toolLabel } from './labels'

const props = defineProps<{ log: Schemas['McpCallLogData'] }>()
const l = computed(() => props.log)
const ERROR_CODE_EXPLANATION: Record<string, string> = {
  invalid_search_input: '搜索参数不正确',
  unsupported_search_parameter: '搜索参数暂不支持',
  search_rate_limited: '搜索请求过于频繁',
  search_upstream_error: '搜索来源返回错误',
  search_timeout: '搜索来源响应超时',
  search_backend_error: '搜索来源配置错误',
  search_network_error: '连接搜索来源失败',
  invalid_search_response: '搜索来源返回格式错误',
  empty_extract_response: '网页没有可提取的正文',
  api_key_limit_queue_full: '凭据并发排队已满',
  api_key_restricted: '凭据受到限制',
  tool_disabled: '工具已关闭',
  tool_not_allowed: '工具未获授权',
  invalid_tool_arguments: '工具参数不正确',
  unknown_tool: '工具不存在',
  mcp_not_allowed: '该凭据未开启 MCP',
  timeout: '调用超时',
  cancelled: '调用已取消',
  partial_result: '仅返回部分结果',
  internal_error: '服务内部错误',
  quota_exhausted: '额度已用尽',
  rate_limit_exceeded: '请求过于频繁',
  authentication_error: '认证失败',
  insufficient_quota: '可用额度不足',
}
const errorCodeText = computed(() => {
  const code = l.value.errorCode
  return (code && ERROR_CODE_EXPLANATION[code]) || errorLabel(code, '调用失败')
})
const subject = computed(() => subjectOf(l.value))
const reason = computed(() => {
  const { errorMessage, errorCode } = l.value
  if (!errorMessage || errorMessage === errorCode) return ''
  return errorMessage
})
const params = computed(() => {
  const p = l.value.params
  if (p === null || p === undefined) return ''
  if (typeof p === 'object' && !Array.isArray(p) && !Object.keys(p).length) return ''
  try {
    return JSON.stringify(p, null, 2)
  } catch {
    return String(p)
  }
})
const isSearch = computed(() => l.value.toolName === 'web_search' || l.value.toolName === 'web_fetch')
</script>

<template>
  <div class="d">
    <div class="hero">
      <span class="ic"><component :is="toolIcon(l.toolName)" /></span>
      <div class="t">
        <p class="name">{{ toolLabel(l.toolName) }}</p>
        <p class="sub mono">{{ l.toolName }}</p>
      </div>
      <Badge :tone="STATUS_TONE[l.status] || 'neutral'" dot>{{ STATUS_LABEL[l.status] || l.status }}</Badge>
    </div>

    <DetailSection v-if="subject.value" :title="subject.label">
      <p class="subject" :class="{ mono: subject.label === '网址' || subject.label === '任务' }">{{ subject.value }}</p>
    </DetailSection>

    <div v-if="l.errorCode || l.errorMessage" class="error-box">
      <p class="ec">{{ errorCodeText }}<span v-if="l.errorCode && !reason.includes(l.errorCode)" class="mono faint"> · {{ l.errorCode }}</span></p>
      <p v-if="reason" class="em">{{ reason }}</p>
    </div>

    <dl class="kv">
      <div>
        <dt>API Key</dt>
        <dd><button v-if="l.apiKeyName" type="button" class="lk" @click="openApiKey(l.apiKeyName)">{{ l.apiKeyName }}</button><span v-else>—</span></dd>
      </div>
      <div><dt>时间</dt><dd>{{ dateTime(l.createdAt) }}</dd></div>
      <div><dt>耗时</dt><dd class="mono">{{ ms(l.elapsedMs) }}</dd></div>
      <div><dt>结果</dt><dd class="mono">{{ integer(l.resultCount) }} 项 · {{ bytes(l.resultBytes) }}</dd></div>
      <div v-if="l.sourceId || l.sourceType">
        <dt>来源</dt>
        <dd>
          <button v-if="isSearch && l.sourceId" type="button" class="lk mono" @click="goPage('/search', { source: l.sourceId })">{{ l.sourceId }}</button>
          <span v-else class="mono">{{ l.sourceId || l.sourceType }}</span>
        </dd>
      </div>
      <div v-if="l.provider"><dt>提供方</dt><dd class="mono">{{ l.provider }}</dd></div>
      <div v-if="l.model"><dt>模型</dt><dd><button type="button" class="lk mono" @click="openModel(l.model)">{{ l.model }}</button></dd></div>
      <div v-if="l.accountKey" class="full">
        <dt>账户</dt>
        <dd><button type="button" class="lk mono" @click="openAccount(l.accountKey)">{{ l.accountKey }}</button></dd>
      </div>
      <div v-if="l.inputTokens || l.outputTokens"><dt>Token 输入 / 输出</dt><dd class="mono">{{ integer(l.inputTokens) }} / {{ integer(l.outputTokens) }}</dd></div>
      <div v-if="l.videoRequestId" class="full"><dt>视频任务</dt><dd><CopyText :text="l.videoRequestId" /></dd></div>
      <div v-if="l.mediaTokens.length"><dt>媒体资源</dt><dd>{{ l.mediaTokens.length }} 个</dd></div>
    </dl>

    <Disclosure title="客户端信息" summary="调用方、协议版本与调用 ID" :default-open="false">
      <dl class="kv">
        <div><dt>名称</dt><dd>{{ l.clientName ? `${l.clientName}${l.clientVersion ? ` ${l.clientVersion}` : ''}` : '未上报' }}</dd></div>
        <div><dt>协议版本</dt><dd class="mono">{{ l.protocolVersion || '—' }}</dd></div>
        <div class="full"><dt>调用 ID</dt><dd><CopyText :text="l.callId" /></dd></div>
      </dl>
    </Disclosure>

    <DetailSection title="调用结果" note="留存的结果正文">
      <McpResult :key="l.callId" :call-id="l.callId" />
    </DetailSection>

    <Disclosure v-if="params" title="调用参数" summary="原始 JSON 参数" :default-open="false">
      <pre class="json">{{ params }}</pre>
    </Disclosure>

    <p v-if="isSearch" class="hint">这次调用实际发起的上游搜索记录在「搜索」页的调用记录中。</p>
  </div>
</template>

<style scoped>
.d {
  padding: 16px 18px 28px;
  display: flex;
  flex-direction: column;
  gap: 18px;
}
/* Glass detail treatment */
.hero { padding: 12px; border: 0.5px solid color-mix(in srgb, var(--border) 70%, var(--accent) 30%); border-radius: 16px; background: color-mix(in srgb, var(--surface-raised) 84%, var(--accent-soft) 16%); box-shadow: inset 0 1px 0 color-mix(in srgb, var(--rome-glass-highlight) 32%, transparent); }
.subject, .json { border: 0.5px solid var(--border); background: color-mix(in srgb, var(--surface-sunken) 78%, var(--accent-soft) 22%); }
.kv { padding: 12px; border: 0.5px solid var(--border); border-radius: 14px; background: color-mix(in srgb, var(--surface-raised) 76%, transparent); }
.hero {
  display: flex;
  align-items: center;
  gap: 12px;
}
.ic {
  display: grid;
  place-items: center;
  width: 36px;
  height: 36px;
  border-radius: 10px;
  color: var(--green);
  background: color-mix(in srgb, var(--green) 14%, transparent);
  flex-shrink: 0;
}
.ic svg {
  width: 18px;
  height: 18px;
}
.t {
  flex: 1;
  min-width: 0;
}
.name {
  font-size: 15px;
  font-weight: 650;
}
.sub {
  font-size: 11.5px;
  color: var(--text-3);
}
.subject {
  padding: 10px 12px;
  border-radius: var(--radius-md);
  background: var(--surface-sunken);
  font-size: 12.5px;
  line-height: 1.55;
  white-space: pre-wrap;
  word-break: break-all;
}
.error-box {
  padding: 10px 12px;
  border-radius: var(--radius-md);
  background: color-mix(in srgb, var(--red) 10%, transparent);
  color: var(--red);
  display: flex;
  flex-direction: column;
  gap: 4px;
}
.ec {
  overflow-wrap: anywhere;
  font-weight: 600;
  font-size: 12.5px;
}
.em {
  font-family: var(--font-mono);
  font-size: 12px;
  word-break: break-word;
}
.kv {
  margin: 0;
  display: grid;
  grid-template-columns: repeat(2, minmax(0, 1fr));
  gap: 10px 16px;
}
.kv .full {
  grid-column: 1 / -1;
}
dt {
  font-size: 11px;
  color: var(--text-3);
  letter-spacing: .01em;
}
dd {
  margin: 2px 0 0;
  font-size: 12.5px;
  min-width: 0;
  word-break: break-all;
}
.kv > div { min-width: 0; }
.kv dd { overflow-wrap: anywhere; }
.lk {
  color: var(--accent);
  text-align: left;
  word-break: break-all;
}
.lk:hover {
  text-decoration: underline;
}
.json {
  margin: 0;
  padding: 10px 12px;
  border-radius: var(--radius-md);
  background: var(--surface-sunken);
  font-family: var(--font-mono);
  font-size: 11.5px;
  line-height: 1.55;
  white-space: pre-wrap;
  word-break: break-all;
  max-height: 360px;
  overflow: auto;
}
.hint {
  font-size: 11.5px;
  color: var(--text-3);
}
.d .subject, .d .json { background: color-mix(in srgb, var(--surface-sunken) 78%, var(--accent-soft) 22%); }
.hero { border-color: color-mix(in srgb, var(--accent-line) 78%, var(--border)); background: linear-gradient(135deg, color-mix(in srgb, var(--surface-raised) 84%, var(--accent-soft) 16%), color-mix(in srgb, var(--surface-raised) 92%, var(--accent-soft) 8%)); }
.ic { color: var(--accent); background: var(--accent-soft); }
.kv { border-color: color-mix(in srgb, var(--border) 74%, var(--accent)); background: color-mix(in srgb, var(--surface-raised) 80%, var(--accent-soft) 20%); }
.json { border-color: var(--accent-line); background: color-mix(in srgb, var(--surface-sunken) 86%, var(--accent-soft) 14%) !important; color: var(--text); box-shadow: inset 0 1px 0 color-mix(in srgb, var(--rome-glass-highlight) 70%, transparent); }
</style>
