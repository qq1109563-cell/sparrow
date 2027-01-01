<script setup lang="ts">
import { computed, nextTick, onMounted, ref } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { Eye, EyeOff, Moon, Sun, TriangleAlert } from '@lucide/vue'
import { api, ApiError, type Schemas } from '@/api/client'
import type { LoginOptions } from '@/api/types'
import { deviceSummary, loadSession } from '@/stores/session'
import { currentCharacterThemeOption, setTheme, ui } from '@/stores/ui'
import { CHARACTER_THEME_ART } from '@/assets/characters'
import BrandMark from '@/components/shell/BrandMark.vue'
import PalettePicker from '@/components/PalettePicker.vue'
import Btn from '@/components/ui/Btn.vue'

type Phase = 'idle' | 'approved'
type ManagementLoginOptions = Pick<LoginOptions, 'managementKey'>

const route = useRoute()
const router = useRouter()

const options = ref<ManagementLoginOptions | null>(null)
const phase = ref<Phase>('idle')
const keyValue = ref('')
const keyInput = ref<HTMLInputElement | null>(null)
const keyVisible = ref(false)
const keyBusy = ref(false)
const keyError = ref('')

const expiredBanner = computed(() => route.query.expired === '1')
const isDark = computed(() => ui.dark)
const characterTheme = computed(() => currentCharacterThemeOption())
const characterArt = computed(() => CHARACTER_THEME_ART[ui.character] ?? CHARACTER_THEME_ART.rome)

function toggleKeyVisibility(): void {
  keyVisible.value = !keyVisible.value
}

onMounted(async () => {
  try {
    options.value = (await api.get<LoginOptions>('/auth/login-options')).data
  } catch {
    options.value = { managementKey: { available: true } }
  }
  await nextTick()
  if (document.activeElement === document.body && window.innerWidth >= 768) {
    keyInput.value?.focus({ preventScroll: true })
  }
})

function describe(err: unknown): string {
  if (err instanceof ApiError) {
    if (err.code === 'RATE_LIMITED') return '请求太频繁了，请稍等一分钟再试。'
    if (err.code === 'ORIGIN_DENIED') return '当前访问地址未被允许，请检查反向代理配置。'
    if (err.code === 'SERVICE_NOT_READY') return 'Sparrow 管理服务尚未就绪，请稍后再试。'
    if (err.status === 0) return '无法连接到 Sparrow，请检查网络。'
    return err.message
  }
  return '出现了意外错误，请重试。'
}

async function enter(): Promise<boolean> {
  try {
    const authenticated = await loadSession()
    if (!authenticated) {
      phase.value = 'idle'
      keyError.value = '登录已完成，但会话验证失败，请重新输入管理密钥。'
      return false
    }
  } catch (err) {
    phase.value = 'idle'
    keyError.value = '登录已完成，但无法验证会话。' + describe(err)
    return false
  }
  phase.value = 'approved'
  const next = typeof route.query.next === 'string' && route.query.next.startsWith('/') ? route.query.next : '/'
  window.setTimeout(() => router.replace(next), 450)
  return true
}

async function submitKey(): Promise<void> {
  if (!keyValue.value.trim() || keyBusy.value) return
  keyBusy.value = true
  keyError.value = ''
  try {
    const grant: Schemas['ManagementKeyGrant'] = {
      grantType: 'managementKey',
      managementKey: keyValue.value.trim(),
      sessionTransport: 'cookie',
      clientName: 'Sparrow WebUI',
      deviceSummary: deviceSummary(),
    }
    await api.post('/auth/sessions', grant)
    keyValue.value = ''
    await enter()
  } catch (err) {
    keyError.value = err instanceof ApiError && err.code === 'AUTHENTICATION_FAILED' ? '管理密钥不正确。' : describe(err)
  } finally {
    keyBusy.value = false
  }
}
</script>

<template>
  <div class="login">
    <div class="scenery" aria-hidden="true" />

    <div class="appearance-controls rome-glass" aria-label="外观设置">
      <PalettePicker mode="popover" align="right" compact />
      <button
        type="button"
        class="theme-toggle"
        :aria-label="isDark ? '当前夜间模式，切换日夜模式' : '当前日间模式，切换日夜模式'"
        :title="isDark ? '当前夜间模式，点击切换' : '当前日间模式，点击切换'"
        @click="setTheme(ui.dark ? 'light' : 'dark')"
      >
        <Sun v-if="isDark" aria-hidden="true" />
        <Moon v-else aria-hidden="true" />
        <span>{{ isDark ? '日间' : '夜间' }}</span>
      </button>
    </div>

    <div class="layout" :class="{ 'minimal-layout': !characterArt.hero }">
      <section v-if="characterArt.hero" class="rome-hero" aria-hidden="true">
        <p class="rome-title hero-title">{{ characterTheme.slogan }}</p>
        <Transition name="char-fade" mode="out-in">
          <img
            :key="ui.character"
            :src="characterArt.hero"
            alt=""
            :width="ui.character === 'rome' ? 1671 : 1024"
            :height="ui.character === 'rome' ? 941 : 768"
            decoding="async"
            fetchpriority="high"
            class="hero-art"
            :class="characterArt.framed ? 'framed' : 'rome-bob'"
          />
        </Transition>
      </section>

      <main class="panel rome-glass">
        <header class="brand">
          <div class="mark-wrap" :data-character="ui.character">
            <BrandMark :size="68" />
          </div>
          <p class="eyebrow">SPARROW GATEWAY</p>
          <h1 class="rome-title brand-title">Sparrow</h1>
          <p class="subtitle">模型聚合与调度控制台</p>
        </header>

        <p v-if="expiredBanner && phase === 'idle'" class="banner" role="status" aria-live="polite"><TriangleAlert /> 登录已过期，请重新登录。</p>

        <Transition name="swap" mode="out-in">
          <section v-if="phase === 'approved'" key="ok" class="stage">
            <span class="success-mark" aria-hidden="true">✓</span>
            <p class="lead">登录成功，正在进入…</p>
          </section>
          <section v-else key="idle" class="stage">
            <p class="lead">使用管理密钥登录</p>
            <p class="supporting">输入管理密钥继续</p>
          </section>
        </Transition>

        <Transition name="swap">
          <section v-if="options?.managementKey.available !== false && phase !== 'approved'" class="key">
            <form class="key-form" @submit.prevent="submitKey">
              <label for="mk">管理密钥</label>
              <div class="key-row">
                <div class="input-wrap">
                  <input
                    id="mk"
                    ref="keyInput"
                    v-model="keyValue"
                    :type="keyVisible ? 'text' : 'password'"
                    autocomplete="current-password"
                    placeholder="请输入管理密钥"
                    :aria-invalid="keyError ? 'true' : 'false'"
                    :aria-describedby="keyError ? 'key-error' : undefined"
                  />
                  <button
                    type="button"
                    class="reveal-key"
                    :aria-label="keyVisible ? '隐藏管理密钥' : '显示管理密钥'"
                    :title="keyVisible ? '隐藏管理密钥' : '显示管理密钥'"
                    @click="toggleKeyVisibility"
                  >
                    <EyeOff v-if="keyVisible" aria-hidden="true" />
                    <Eye v-else aria-hidden="true" />
                  </button>
                </div>
                <Btn type="submit" variant="primary" size="lg" :loading="keyBusy" :disabled="!keyValue.trim()">登录</Btn>
              </div>
              <p v-if="keyError" id="key-error" class="key-error" role="alert" aria-live="polite">{{ keyError }}</p>
              <p class="sr-only" aria-live="polite">{{ keyBusy ? '正在验证管理密钥。' : '' }}</p>
            </form>
          </section>
        </Transition>
      </main>
    </div>
  </div>
</template>

<style scoped>
.login {
  position: relative;
  height: 100dvh;
  max-height: 100dvh;
  width: 100%;
  display: flex;
  align-items: safe center;
  justify-content: center;
  padding: clamp(24px, 5vh, 52px) clamp(16px, 4vw, 64px);
  overflow-x: hidden;
  overflow-y: auto;
  -webkit-overflow-scrolling: touch;
  overscroll-behavior-y: contain;
  touch-action: pan-y;
  isolation: isolate;
}
.scenery {
  position: fixed;
  inset: 0;
  z-index: -1;
  pointer-events: none;
  background-color: var(--bg);
  background-image: var(--rome-scene);
  background-position: center;
  background-size: cover;
  background-repeat: no-repeat;
}
.scenery::after {
  content: '';
  position: absolute;
  inset: 0;
  background: color-mix(in srgb, var(--bg) 16%, transparent);
}
:root[data-theme='dark'] .scenery::after {
  background: color-mix(in srgb, var(--bg) 28%, transparent);
}
:root[data-theme='dark'][data-character='cosmos'] .scenery::after {
  background: color-mix(in srgb, var(--bg) 10%, transparent);
}
.theme-toggle {
  display: inline-flex;
  align-items: center;
  gap: 6px;
  min-height: 38px;
  padding: 0 13px 0 11px;
  border-radius: 999px;
  font-size: 13px;
  font-weight: 600;
  border: 0;
  white-space: nowrap;
  flex-shrink: 0;
  color: var(--text);
  background: transparent;
  transition: transform 0.2s var(--ease-spring), background 0.2s ease, box-shadow 0.2s ease;
}
.appearance-controls {
  position: fixed;
  top: clamp(16px, 3vw, 28px);
  right: clamp(16px, 3vw, 32px);
  z-index: 10;
  display: inline-flex;
  align-items: center;
  gap: 4px;
  min-height: 42px;
  padding: 3px;
  border: 1px solid color-mix(in srgb, var(--border) 84%, var(--accent));
  background: color-mix(in srgb, var(--glass-bg) 88%, transparent);
  box-shadow: var(--glass-specular), 0 8px 20px -16px var(--accent-shadow, var(--accent));
}
:root[data-theme='light'][data-palette='snow'] .appearance-controls {
  border: 1px solid var(--border);
  box-shadow: var(--shadow-md);
}
.theme-toggle:hover {
  transform: translateY(-1px);
  background: var(--accent-soft);
  box-shadow: 0 10px 24px -15px var(--accent-shadow, var(--accent));
}
.theme-toggle svg {
  width: 15px;
  height: 15px;
  color: var(--accent);
}
.layout {
  width: min(1180px, 100%);
  display: grid;
  grid-template-columns: minmax(0, 1.15fr) minmax(340px, 420px);
  align-items: center;
  gap: clamp(28px, 5vw, 72px);
}
.layout.minimal-layout {
  grid-template-columns: minmax(320px, 420px);
  justify-content: center;
}
.rome-hero {
  display: flex;
  flex-direction: column;
  align-items: center;
  justify-content: center;
  gap: clamp(16px, 2.4vw, 28px);
  padding: 12px;
  text-align: center;
}
.hero-title {
  font-size: clamp(38px, 4.6vw, 68px);
  line-height: 1.18;
  -webkit-text-stroke: clamp(5px, 0.55vw, 9px) var(--border);
  text-shadow: 0 2px 0 color-mix(in srgb, var(--border) 75%, transparent), 0 12px 28px var(--accent-shadow, var(--accent));
}
.hero-art {
  width: min(100%, 620px);
  height: auto;
  object-fit: contain;
  filter: drop-shadow(0 20px 30px var(--accent-shadow, var(--accent)));
}
.hero-art.framed {
  width: min(100%, 560px);
  max-height: 440px;
  aspect-ratio: 4 / 3;
  object-fit: cover;
  object-position: center 18%;
  border-radius: 26px;
  border: 1px solid var(--rome-glass-border);
  filter: none;
  box-shadow:
    inset 0 1px 0 var(--rome-glass-highlight),
    var(--shadow-md);
  transition: filter 0.2s ease;
}
:root[data-theme='dark']:not([data-character='cosmos']) .hero-art.framed {
  filter: brightness(0.86) contrast(1.04) saturate(0.94);
}
.char-fade-enter-active,
.char-fade-leave-active {
  transition: opacity 0.22s ease, transform 0.22s var(--ease-out);
}
.char-fade-enter-from,
.char-fade-leave-to {
  opacity: 0;
  transform: translateY(4px);
}
.panel {
  position: relative;
  width: 100%;
  padding: clamp(32px, 4vw, 44px) clamp(24px, 3.2vw, 38px) clamp(28px, 3vw, 36px);
  border-radius: 28px;
  animation: fade-up 0.55s var(--ease-out) both;
}
.brand {
  display: flex;
  flex-direction: column;
  align-items: center;
  gap: 4px;
  margin-bottom: 26px;
}
.mark-wrap {
  position: relative;
  isolation: isolate;
  display: grid;
  place-items: center;
  width: 86px;
  height: 86px;
  margin-bottom: 8px;
  border-radius: 26px;
  border: 1px solid var(--border);
  background: var(--fill-2);
  box-shadow: 0 14px 28px -16px var(--accent-glow, var(--accent)), var(--glass-specular);
}
.mark-wrap::before {
  content: '';
  position: absolute;
  z-index: -1;
  inset: -5px;
  border: 1px solid color-mix(in srgb, var(--accent) 28%, transparent);
  border-radius: 30px;
  opacity: 0.72;
  pointer-events: none;
}
.mark-wrap[data-character='minimal'] {
  box-shadow: var(--glass-specular);
}
.mark-wrap[data-character='minimal']::before {
  inset: -3px;
  border-color: color-mix(in srgb, var(--border) 72%, transparent);
  opacity: 0.8;
}
.mark-wrap[data-character='cyber'] {
  box-shadow: 0 14px 28px -16px color-mix(in srgb, var(--accent) 58%, transparent), var(--glass-specular);
}
.mark-wrap[data-character='cyber']::before {
  border-color: color-mix(in srgb, var(--accent) 58%, transparent);
  box-shadow: 0 0 22px -8px color-mix(in srgb, var(--accent) 72%, transparent);
}
.mark-wrap[data-character='sakura'] {
  box-shadow: 0 14px 28px -16px color-mix(in srgb, var(--accent) 48%, transparent), var(--glass-specular);
}
.mark-wrap[data-character='sakura']::before {
  border-color: color-mix(in srgb, var(--accent) 44%, transparent);
  box-shadow: 0 0 20px -10px color-mix(in srgb, var(--accent) 66%, transparent);
}
.mark-wrap[data-character='cosmos'] {
  box-shadow: 0 14px 28px -16px color-mix(in srgb, var(--accent) 52%, transparent), var(--glass-specular);
}
.mark-wrap[data-character='cosmos']::before {
  inset: -6px;
  border-color: color-mix(in srgb, var(--accent) 48%, transparent);
  border-radius: 50%;
  box-shadow: 0 0 24px -9px color-mix(in srgb, var(--accent) 70%, transparent);
}
:root[data-theme='light'][data-palette='snow'] .panel {
  border: 1px solid var(--border);
  box-shadow: var(--shadow-md);
}
:root[data-theme='light'][data-palette='snow'] .key-row input {
  border: 1px solid var(--border);
  box-shadow: var(--shadow-sm);
}
.mark-wrap :deep(.mark) {
  border-radius: 24%;
}
.brand-title {
  font-size: clamp(32px, 3vw, 38px);
  line-height: 1.15;
}
.eyebrow {
  order: 2;
  margin-top: 2px;
  color: var(--accent);
  font-size: 10.5px;
  font-weight: 700;
  letter-spacing: 0.18em;
}
.subtitle {
  order: 3;
  margin-top: 2px;
  font-size: 13px;
  color: var(--text-2);
}
.banner {
  display: flex;
  align-items: center;
  gap: 8px;
  margin-bottom: 16px;
  padding: 9px 12px;
  border-radius: var(--radius-md);
  font-size: 12.5px;
  color: var(--text-orange);
  background: var(--banner-overlay, color-mix(in srgb, var(--orange) 16%, transparent));
}
.banner svg {
  width: 15px;
  height: 15px;
}
.stage {
  display: flex;
  flex-direction: column;
  align-items: center;
  gap: 5px;
  text-align: center;
}
.supporting {
  font-size: 12.5px;
  line-height: 1.6;
  color: var(--text-2);
  max-width: 300px;
}
.lead {
  font-size: 16px;
  font-weight: 650;
  color: var(--text);
}
.success-mark {
  display: grid;
  place-items: center;
  width: 42px;
  height: 42px;
  margin-bottom: 4px;
  border-radius: 50%;
  color: var(--text-inverse);
  background: var(--green);
  box-shadow: 0 8px 18px -8px color-mix(in srgb, var(--green) 75%, transparent);
}
.key {
  margin-top: 22px;
}
.key-form label {
  display: block;
  margin-bottom: 8px;
  font-size: 12.5px;
  font-weight: 600;
  color: var(--text-2);
}
.key-row {
  display: flex;
  flex-direction: column;
  gap: 11px;
}
.input-wrap {
  position: relative;
  min-width: 0;
}
.key-row input {
  width: 100%;
  height: 46px;
  padding: 0 48px 0 16px;
  border-radius: 14px;
  border: 1px solid var(--border-strong);
  outline: 0;
  background: var(--surface-solid);
  color: var(--text);
  font-size: 14px;
  transition: border-color 0.2s, box-shadow 0.2s, background 0.2s;
}
@media (max-width: 768px) {
  .key-row input {
    font-size: 16px;
  }
}
.key-row input[aria-invalid='true'] {
  border-color: var(--text-red);
  box-shadow: 0 0 0 4px color-mix(in srgb, var(--text-red) 18%, transparent);
}
.reveal-key {
  position: absolute;
  top: 50%;
  right: 8px;
  display: grid;
  place-items: center;
  width: 32px;
  height: 32px;
  padding: 0;
  border: 0;
  border-radius: 10px;
  color: var(--text-2);
  background: transparent;
  transform: translateY(-50%);
  transition: color 0.2s ease, background 0.2s ease;
}
.reveal-key:hover {
  color: var(--accent);
  background: var(--accent-soft);
}
.reveal-key:focus-visible {
  outline: 2px solid var(--accent);
  outline-offset: 2px;
}
.reveal-key svg {
  width: 16px;
  height: 16px;
}
.key-row input:focus {
  border-color: var(--accent);
  background: color-mix(in srgb, var(--surface-solid) 88%, var(--accent-soft));
  box-shadow: 0 0 0 4px color-mix(in srgb, var(--accent-soft) 72%, transparent), 0 0 22px -6px color-mix(in srgb, var(--accent) 72%, transparent);
}
.key-row :deep(.btn.v-primary) {
  color: var(--text-inverse);
  background: var(--accent);
  box-shadow: var(--glass-specular), 0 8px 18px -8px var(--accent-shadow, var(--accent));
}
.key-row :deep(.btn.v-primary:hover:not(:disabled)) {
  color: var(--text-inverse);
  background: var(--accent-hover);
}
.key-row :deep(.btn.v-primary:disabled) {
  opacity: 1;
  color: color-mix(in srgb, var(--text) 76%, var(--text-2));
  background: color-mix(in srgb, var(--accent) 42%, var(--surface-raised));
  box-shadow: var(--glass-specular), 0 4px 12px -10px var(--accent-shadow, var(--accent));
}
.key-row :deep(.btn) {
  width: 100%;
  height: 46px;
  border-radius: 14px;
  font-size: 14.5px;
  font-weight: 700;
}
.key-error {
  margin-top: 8px;
  font-size: 12.5px;
  color: var(--text-red);
}
.sr-only {
  position: absolute;
  width: 1px;
  height: 1px;
  padding: 0;
  margin: -1px;
  overflow: hidden;
  clip: rect(0, 0, 0, 0);
  white-space: nowrap;
  border: 0;
}
.swap-enter-active,
.swap-leave-active {
  transition: opacity 0.2s, transform 0.25s var(--ease-out);
}
.swap-enter-from {
  opacity: 0;
  transform: translateY(6px);
}
.swap-leave-to {
  opacity: 0;
  transform: translateY(-4px);
}
@media (max-width: 960px) {
  .layout {
    grid-template-columns: 1fr;
    max-width: 460px;
    gap: 18px;
  }
  .hero-title {
    font-size: clamp(28px, 7vw, 40px);
    -webkit-text-stroke-width: 6px;
  }
  .hero-art {
    max-width: 340px;
  }
  .login {
    align-items: flex-start;
    padding-top: clamp(76px, 11vh, 112px);
  }
}
@media (max-width: 767px) {
  .login {
    height: auto;
    max-height: none;
    min-height: 100dvh;
    overflow: visible;
  }
}
@media (max-width: 480px) {
  .login {
    padding: 48px 14px 16px;
  }
  .theme-toggle {
    height: 34px;
    min-height: 34px;
    padding-inline: 9px;
    font-size: 12px;
  }
  .appearance-controls {
    top: 14px;
    right: 14px;
    min-height: 34px;
  }
  .appearance-controls :deep(.palette-trigger) {
    height: 34px;
    min-height: 34px;
    padding-block: 4px;
  }
  .appearance-controls :deep(.current-name) {
    display: inline;
    max-width: 3em;
  }
  .rome-hero {
    gap: 6px;
    padding: 0 8px;
  }
  .hero-title {
    font-size: clamp(24px, 7vw, 32px);
  }
  .hero-art {
    max-width: min(66vw, 250px);
  }
  .panel {
    padding: 22px 20px 20px;
  }
  .mark-wrap {
    width: 64px;
    height: 64px;
    margin-bottom: 4px;
  }
  .brand {
    margin-bottom: 18px;
  }
  .key {
    margin-top: 16px;
  }
}
@media (max-width: 360px) {
  .appearance-controls {
    right: 8px;
    max-width: calc(100vw - 16px);
  }
  .appearance-controls :deep(.palette-menu) {
    position: fixed;
    top: 60px;
    right: 8px;
    left: auto;
    width: calc(100vw - 16px);
    max-width: calc(100vw - 16px);
  }
}
@media (prefers-reduced-motion: reduce) {
  .panel {
    animation: none;
  }
}
</style>
