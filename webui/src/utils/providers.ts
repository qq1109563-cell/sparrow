// Provider avatars: Rome character head portraits for the 10 core model families,
// with brand icons for every remaining API channel and OAuth provider.
import manifest from '@/assets/provider-icons/manifest.json'
import claudeHead from '@/assets/rome/s_claude_h.webp'
import gptHead from '@/assets/rome/s_gpt_h.webp'
import dsHead from '@/assets/rome/s_ds_h.webp'
import qwenHead from '@/assets/rome/s_qwen_h.webp'
import kimiHead from '@/assets/rome/s_kimi_h.webp'
import minimaxHead from '@/assets/rome/s_minimax_h.webp'
import geminiHead from '@/assets/rome/s_gemini_h.webp'
import grokHead from '@/assets/rome/s_grok_h.webp'
import glmHead from '@/assets/rome/s_glm_h.webp'
import doubaoHead from '@/assets/rome/s_doubao_h.webp'
import workbuddyHead from '@/assets/rome/s_workbuddy_h.webp'
import opencodeHead from '@/assets/rome/s_opencode_h.webp'
import opendesignHead from '@/assets/rome/s_opendesign_h.webp'

interface Tile {
  label: string
  color: string
  glyph: string
}

export type AvatarKind = 'rome' | 'brand' | 'glyph'

export interface ProviderAvatar {
  url: string
  kind: AvatarKind
}

const TILES: Record<string, Tile> = {
  claude: { label: 'Claude', color: '#d97757', glyph: 'C' },
  openai: { label: 'OpenAI', color: '#10a37f', glyph: 'O' },
  xai: { label: 'Grok', color: '#8e8e93', glyph: 'X' },
  cursor: { label: 'Cursor', color: '#7c7c86', glyph: '▲' },
  antigravity: { label: 'Antigravity', color: '#4285f4', glyph: 'G' },
  'google-ai-studio': { label: 'Google AI Studio', color: '#3186ff', glyph: 'G' },
  workbuddy: { label: 'WorkBuddy', color: '#14b8a6', glyph: 'W' },
  zhipu: { label: '智谱', color: '#3c6cff', glyph: '智' },
  qoder: { label: 'Qoder', color: '#a259ff', glyph: 'Q' },
  kimi: { label: 'Kimi', color: '#111827', glyph: 'K' },
  deepseek: { label: 'DeepSeek', color: '#4d6bfe', glyph: 'D' },
  minimax: { label: 'MiniMax', color: '#e5484d', glyph: 'M' },
  'alibaba-bailian': { label: '阿里云百炼', color: '#ff6a00', glyph: '百' },
  'volcengine-ark': { label: '火山引擎方舟', color: '#3370ff', glyph: '豆' },
  'tencent-cloud': { label: '腾讯云', color: '#006eff', glyph: '腾' },
  'jd-cloud': { label: '京东云', color: '#e1251b', glyph: '京' },
  'baidu-qianfan': { label: '百度智能云千帆', color: '#2932e1', glyph: '千' },
  'xiaomi-mimo': { label: 'Xiaomi MiMo', color: '#ff6900', glyph: 'M' },
  'ctyun-xirang': { label: '天翼云息壤', color: '#2b7cff', glyph: '翼' },
  'ollama-cloud': { label: 'Ollama Cloud', color: 'var(--accent)', glyph: 'O' },
  openrouter: { label: 'OpenRouter', color: '#6466f1', glyph: 'R' },
  iflytek: { label: '科大讯飞星火', color: '#2667ff', glyph: '讯' },
  'opencode-go': { label: 'OpenCode Go', color: '#19c3b8', glyph: 'G' },
  opendesign: { label: 'OpenDesign', color: '#7c3aed', glyph: 'D' },
  siliconflow: { label: '硅基流动', color: '#6c5ce7', glyph: '硅' },
}

const ALIASES: Record<string, string> = {
  anthropic: 'claude',
  codex: 'openai',
  gpt: 'openai',
  grok: 'xai',
  gemini: 'google-ai-studio',
  gemma: 'google-ai-studio',
  aistudio: 'google-ai-studio',
  vertex: 'google-ai-studio',
  moonshot: 'kimi',
  moonshotai: 'kimi',
  'z.ai': 'zhipu',
  zai: 'zhipu',
  glm: 'zhipu',
  ds: 'deepseek',
  qwen: 'alibaba-bailian',
  bailian: 'alibaba-bailian',
  doubao: 'volcengine-ark',
  volc: 'volcengine-ark',
  volcengine: 'volcengine-ark',
  seed: 'volcengine-ark',
  'opencode_go': 'opencode-go',
  opencode: 'opencode-go',
  'open-design': 'opendesign',
}

const DARK_MONO_BRANDS = new Set([
  'cursor',
  'kimi',
  'openrouter',
  'xiaomi-mimo',
  'xai',
  'ollama-cloud',
  'opencode-go',
])

const ROME_FACES: Record<string, string> = {
  claude: claudeHead,
  openai: gptHead,
  deepseek: dsHead,
  'alibaba-bailian': qwenHead,
  kimi: kimiHead,
  minimax: minimaxHead,
  'google-ai-studio': geminiHead,
  antigravity: geminiHead,
  xai: grokHead,
  zhipu: glmHead,
  workbuddy: workbuddyHead,
  'volcengine-ark': doubaoHead,
  'opencode-go': opencodeHead,
  opendesign: opendesignHead,
}

const files = manifest as Record<string, string>
const urls = import.meta.glob('@/assets/provider-icons/*.{png,webp,svg}', { eager: true, import: 'default' }) as Record<string, string>
const byFile: Record<string, string> = {}
for (const [path, url] of Object.entries(urls)) byFile[path.slice(path.lastIndexOf('/') + 1)] = url

function normalizeProviderToken(provider: unknown): string {
  return typeof provider === 'string' ? provider.trim().toLowerCase() : ''
}

export function providerKey(provider: string | null | undefined): string {
  const p = normalizeProviderToken(provider)
  return ALIASES[p] || p
}

export function isDarkMonoBrand(provider?: string | null): boolean {
  return DARK_MONO_BRANDS.has(providerKey(provider))
}

export function romeFaceUrl(provider: string | null | undefined): string {
  return ROME_FACES[providerKey(provider)] || ''
}

export function providerBrandIconUrl(provider: string | null | undefined): string {
  const file = files[providerKey(provider)]
  return (file && byFile[file]) || ''
}

export function brandLogoUrl(provider: string | null | undefined): string {
  return providerBrandIconUrl(provider)
}

export function providerAvatar(
  provider: string | null | undefined,
  options?: { preferOfficial?: boolean },
): ProviderAvatar {
  const brand = brandLogoUrl(provider)
  if (options?.preferOfficial === true) {
    if (brand) return { url: brand, kind: 'brand' }
    return { url: '', kind: 'glyph' }
  }

  const face = romeFaceUrl(provider)
  if (face) return { url: face, kind: 'rome' }
  if (brand) return { url: brand, kind: 'brand' }
  return { url: '', kind: 'glyph' }
}

export function providerIconUrl(provider: string | null | undefined): string {
  return providerAvatar(provider).url
}

export function providerTile(provider: string | null | undefined): Tile {
  const key = providerKey(provider)
  if (TILES[key]) return TILES[key]
  const raw = String(provider || '?')
  return { label: raw, color: 'var(--accent)', glyph: raw.slice(0, 1).toUpperCase() }
}

/** Provider of a routing channel key: `oauth:<provider>:…` or an API channel's catalog provider. */
export function channelProvider(channelKey: string | null | undefined, apiProvider?: string | null): string {
  const key = String(channelKey || '')
  if (key.startsWith('oauth:')) return providerKey(key.split(':')[1] || '')
  return providerKey(apiProvider || key.replace(/^(?:api|channel):/, '').split(':')[0])
}
