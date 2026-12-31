// Field descriptors for the flat system-settings resources. Ranges follow the backend
// schemas (src/management_api/schemas/system.py) and the management input validation.

export interface FieldDef {
  key: string
  label: string
  hint: string
  advanced?: boolean
  defaultLabel?: string
  type: 'int' | 'float' | 'bool' | 'select'
  min?: number
  max?: number
  unit?: string
  options?: { value: string; label: string }[]
  /** Caption shown when the value is 0, e.g. “不限”. */
  zeroText?: string
  humanize?: 'seconds' | 'minutes'
}

export const TIMEOUT_FIELDS: FieldDef[] = [
  { key: 'connect', label: '连接超时', type: 'int', min: 1, unit: '秒', humanize: 'seconds', advanced: true, defaultLabel: '默认 10 秒', hint: '建立上游连接最多等待多久。' },
  { key: 'firstByte', label: '首字超时', type: 'int', min: 1, unit: '秒', humanize: 'seconds', advanced: true, defaultLabel: '默认 30 秒', hint: '等待上游返回首段内容最多多久。' },
  { key: 'idle', label: '空闲超时', type: 'int', min: 1, unit: '秒', humanize: 'seconds', advanced: true, defaultLabel: '默认 120 秒', hint: '流式输出两段内容之间最多允许空闲多久。' },
  { key: 'total', label: '总时长上限', type: 'int', min: 1, unit: '秒', humanize: 'seconds', advanced: true, defaultLabel: '默认 600 秒', hint: '一次请求从开始到结束最多允许多久。' },
  { key: 'uploadMinKBps', label: '最低上传速率', type: 'int', min: 1, unit: 'KB/s', advanced: true, defaultLabel: '默认 256 KB/s', hint: '按请求体大小计算上传超时，避免大请求被误判为连接超时。' },
]

export const SCORING_FIELDS: FieldDef[] = [
  { key: 'emaAlpha', label: '平滑系数', type: 'float', min: 0, max: 1, advanced: true, defaultLabel: '默认 0.25', hint: '控制新结果对渠道评分的影响，越大越看重最近请求。' },
  { key: 'recentWindow', label: '统计窗口', type: 'int', min: 1, max: 1000, unit: '次', advanced: true, defaultLabel: '默认 50 次', hint: '计算成功率时参考最近多少次请求。' },
  { key: 'errorPenaltyFactor', label: '失败对评分的影响倍数', type: 'int', min: 0, max: 100, unit: '倍', advanced: true, defaultLabel: '默认 8 倍', hint: '放大失败率对渠道评分的影响，越大越快降权。' },
  { key: 'explorationRate', label: '尝试其他渠道的比例', type: 'float', min: 0, max: 1, advanced: true, defaultLabel: '默认 0.2', hint: '按比例随机尝试非最优渠道，用于发现恢复中的渠道。' },
]

export const AFFINITY_FIELDS: FieldDef[] = [
  { key: 'ttlMinutes', label: '会话绑定时长', type: 'int', min: 1, max: 1440, unit: '分钟', humanize: 'minutes', defaultLabel: '默认 30 分钟', hint: '同一会话在这段时间内尽量复用上次渠道。' },
]

export const CCH_FIELDS: FieldDef[] = [
  {
    key: 'mode',
    label: 'Claude Code 校验头',
    type: 'select',
    options: [
      { value: 'disabled', label: '关闭' },
      { value: 'dynamic', label: '动态计算' },
    ],
    advanced: true,
    defaultLabel: '默认关闭',
    hint: '控制是否按请求内容计算并附带 Claude Code 校验值。',
  },
]

export const CONCURRENCY_FIELDS: FieldDef[] = [
  { key: 'enabled', label: '启用渠道并发限制', type: 'bool', defaultLabel: '默认开启', hint: '限制每个渠道同时处理的请求数，超出的请求进入队列。' },
  { key: 'queueWaitSeconds', label: '排队等待', type: 'int', min: 0, unit: '秒', humanize: 'seconds', zeroText: '不排队', advanced: true, defaultLabel: '默认 30 秒', hint: '渠道满载时请求最多排队等待多久。' },
  { key: 'defaultMaxConcurrent', label: '默认并发上限', type: 'int', min: 0, zeroText: '不限', defaultLabel: '默认不限', hint: '渠道未单独设置上限时使用此值。' },
]

export const API_KEY_CONCURRENCY_FIELDS: FieldDef[] = [
  { key: 'enabled', label: '启用 API Key 限流', type: 'bool', defaultLabel: '默认开启', hint: '限制每个下游 API Key 的并发和排队。' },
  { key: 'defaultMaxConcurrent', label: '默认并发上限', type: 'int', min: 0, zeroText: '不限', defaultLabel: '默认 5', hint: '每个 Key 同时处理的请求数上限。' },
  { key: 'defaultMaxQueue', label: '默认排队上限', type: 'int', min: 0, zeroText: '不排队', advanced: true, defaultLabel: '默认 50', hint: '每个 Key 超出并发后最多排队的请求数。' },
  { key: 'defaultQueueWaitSeconds', label: '默认最长等待', type: 'int', min: 0, unit: '秒', humanize: 'seconds', zeroText: '不等待', advanced: true, defaultLabel: '默认 1800 秒', hint: '排队请求最多等待多久。' },
]

export const QUOTA_MONITOR_FIELDS: FieldDef[] = [
  { key: 'enabled', label: '启用额度监控', type: 'bool', defaultLabel: '默认关闭', hint: '定时检查 OAuth 额度，达到设定用量时自动暂停账号或模型。' },
  { key: 'thresholdPercent', label: '用到多少时暂停', type: 'float', min: 1, max: 100, unit: '%', defaultLabel: '默认 95%', hint: '已用额度达到这个百分比时暂停。' },
  { key: 'intervalSeconds', label: '检查间隔', type: 'int', min: 10, max: 86400, unit: '秒', humanize: 'seconds', defaultLabel: '默认 60 秒', hint: '两次额度检查之间的间隔。' },
]

export const WEBSOCKET_FIELDS: FieldDef[] = [
  {
    key: 'responsesUpstreamWsForOAuth',
    label: 'HTTP 请求改走 WebSocket 上游',
    type: 'bool',
    advanced: true,
    defaultLabel: '默认关闭',
    hint: '让 OpenAI OAuth 的 /v1/responses HTTP 请求改用 WebSocket 上游。',
  },
]

// Only these four resources offer a one-click reset. Keys must match the PATCH schema.
export const RECOMMENDED: Partial<Record<string, Record<string, boolean | number>>> = {
  '/settings/scoring': { emaAlpha: 0.25, recentWindow: 50, errorPenaltyFactor: 8, explorationRate: 0.2 },
  '/settings/affinity': { ttlMinutes: 30 },
  '/settings/concurrency': { enabled: true, queueWaitSeconds: 30, defaultMaxConcurrent: 0 },
  '/settings/api-key-concurrency': { enabled: true, defaultMaxConcurrent: 5, defaultMaxQueue: 50, defaultQueueWaitSeconds: 1800 },
}
