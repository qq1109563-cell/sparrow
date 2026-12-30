<script setup lang="ts">
import { computed, onMounted, ref } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { TriangleAlert } from '@lucide/vue'
import { api, ApiError } from '@/api/client'
import type { LoginOptions } from '@/api/types'
import { deviceSummary, loadSession } from '@/stores/session'
import BrandMark from '@/components/shell/BrandMark.vue'
import Btn from '@/components/ui/Btn.vue'

type Phase = 'idle' | 'approved' | 'error'
type ManagementLoginOptions = Pick<LoginOptions, 'webUiEnabled' | 'managementKey'>

const route = useRoute()
const router = useRouter()

const options = ref<ManagementLoginOptions | null>(null)
const phase = ref<Phase>('idle')
const errorText = ref('')
const keyValue = ref('')
const keyBusy = ref(false)
const keyError = ref('')

const expiredBanner = computed(() => route.query.expired === '1')

onMounted(async () => {
  try {
    options.value = (await api.get<LoginOptions>('/auth/login-options')).data
  } catch {
    options.value = { webUiEnabled: true, managementKey: { available: true } }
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

async function enter(): Promise<void> {
  await loadSession()
  const next = typeof route.query.next === 'string' && route.query.next.startsWith('/') ? route.query.next : '/'
  window.setTimeout(() => router.replace(next), 450)
}

async function submitKey(): Promise<void> {
  if (!keyValue.value.trim() || keyBusy.value) return
  keyBusy.value = true
  keyError.value = ''
  try {
    await api.post('/auth/sessions', {
      grantType: 'managementKey',
      managementKey: keyValue.value.trim(),
      sessionTransport: 'cookie',
      clientName: 'Sparrow WebUI',
      deviceSummary: deviceSummary(),
    })
    keyValue.value = ''
    phase.value = 'approved'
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
    <div class="aurora" aria-hidden="true">
      <span class="blob b1" />
      <span class="blob b2" />
      <span class="blob b3" />
    </div>
    <div class="grain" aria-hidden="true" />

    <main class="panel glass">
      <header class="brand">
        <BrandMark :size="54" />
        <h1>Sparrow</h1>
        <p>控制台</p>
      </header>

      <p v-if="expiredBanner && phase === 'idle'" class="banner"><TriangleAlert /> 登录已过期，请重新登录。</p>

      <Transition name="swap" mode="out-in">
        <section v-if="phase === 'approved'" key="ok" class="stage">
          <p class="lead">登录成功，正在进入…</p>
        </section>
        <section v-else-if="phase === 'error'" key="fail" class="stage">
          <div class="result bad"><TriangleAlert /></div>
          <p class="lead">登录没有成功</p>
          <p class="hint">{{ errorText }}</p>
        </section>
        <section v-else key="idle" class="stage">
          <p class="lead">使用管理密钥登录</p>
        </section>
      </Transition>

      <Transition name="swap">
        <section v-if="options?.managementKey.available !== false && phase !== 'approved'" class="key">
          <form class="key-form" @submit.prevent="submitKey">
            <label for="mk">管理密钥</label>
            <div class="key-row">
              <input
                id="mk"
                v-model="keyValue"
                type="password"
                autocomplete="current-password"
                placeholder="请输入管理密钥"
              />
              <Btn type="submit" variant="primary" :loading="keyBusy" :disabled="!keyValue.trim()">登录</Btn>
            </div>
            <p v-if="keyError" class="key-error">{{ keyError }}</p>
          </form>
        </section>
      </Transition>
    </main>
  </div>
</template>

<style scoped>
.login {
  position: relative;
  min-height: 100dvh;
  display: flex;
  align-items: center;
  justify-content: center;
  padding: 24px 16px;
  overflow: hidden;
  background: var(--bg);
}
.aurora {
  position: absolute;
  inset: -20%;
  filter: blur(80px) saturate(140%);
  opacity: 0.9;
}
.blob {
  position: absolute;
  border-radius: 50%;
  animation: drift 22s ease-in-out infinite alternate;
}
.b1 {
  width: 46vmax;
  height: 46vmax;
  left: 8%;
  top: 6%;
  background: radial-gradient(circle, rgba(48, 209, 88, 0.42), transparent 65%);
}
.b2 {
  width: 52vmax;
  height: 52vmax;
  right: 2%;
  top: 18%;
  background: radial-gradient(circle, rgba(10, 132, 255, 0.45), transparent 65%);
  animation-duration: 28s;
  animation-delay: -6s;
}
.b3 {
  width: 40vmax;
  height: 40vmax;
  left: 32%;
  bottom: 0;
  background: radial-gradient(circle, rgba(100, 210, 255, 0.32), transparent 65%);
  animation-duration: 25s;
  animation-delay: -12s;
}
:root[data-theme='light'] .aurora {
  opacity: 0.55;
}
@keyframes drift {
  0% {
    transform: translate(0, 0) scale(1);
  }
  100% {
    transform: translate(6vmax, -4vmax) scale(1.12);
  }
}
.grain {
  position: absolute;
  inset: 0;
  opacity: 0.06;
  pointer-events: none;
  background-image: url("data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' width='160' height='160'%3E%3Cfilter id='n'%3E%3CfeTurbulence type='fractalNoise' baseFrequency='0.9' numOctaves='3' stitchTiles='stitch'/%3E%3C/filter%3E%3Crect width='100%25' height='100%25' filter='url(%23n)'/%3E%3C/svg%3E");
}
.panel {
  position: relative;
  width: min(392px, 100%);
  padding: 34px 30px 26px;
  border-radius: 22px;
  background: color-mix(in srgb, var(--surface-raised) 72%, transparent);
  box-shadow: var(--shadow-lg), inset 0 1px 0 rgba(255, 255, 255, 0.08);
  animation: fade-up 0.6s var(--ease-out) both;
}
.brand {
  display: flex;
  flex-direction: column;
  align-items: center;
  gap: 4px;
  margin-bottom: 26px;
}
.brand h1 {
  margin-top: 12px;
  font-family: var(--font-display);
  font-size: 28px;
  font-weight: 700;
  letter-spacing: -0.02em;
}
.brand p {
  font-size: 13px;
  color: var(--text-2);
  letter-spacing: 0.3em;
  padding-left: 0.3em;
}
.banner {
  display: flex;
  align-items: center;
  gap: 8px;
  margin-bottom: 16px;
  padding: 9px 12px;
  border-radius: var(--radius-md);
  font-size: 12.5px;
  color: var(--orange);
  background: color-mix(in srgb, var(--orange) 12%, transparent);
}
.banner svg {
  width: 15px;
  height: 15px;
}
.stage {
  display: flex;
  flex-direction: column;
  align-items: center;
  gap: 12px;
  text-align: center;
}
.hint {
  font-size: 12.5px;
  line-height: 1.6;
  color: var(--text-2);
  max-width: 300px;
}
.lead {
  font-size: 15px;
  font-weight: 650;
}
.result {
  width: 64px;
  height: 64px;
  border-radius: 50%;
  display: grid;
  place-items: center;
  animation: fade-up 0.4s var(--ease-spring) both;
}
.result svg {
  width: 30px;
  height: 30px;
}
.result.ok {
  color: #fff;
  background: var(--green);
  box-shadow: 0 10px 30px -8px color-mix(in srgb, var(--green) 70%, transparent);
}
.result.bad {
  color: var(--red);
  background: color-mix(in srgb, var(--red) 14%, transparent);
}
.key {
  margin-top: 22px;
  padding-top: 18px;
  border-top: 0.5px solid var(--border);
}
.key-form label {
  display: block;
  margin-bottom: 6px;
  font-size: 12px;
  color: var(--text-2);
}
.key-row {
  display: flex;
  gap: 8px;
}
.key-row input {
  flex: 1;
  min-width: 0;
  height: 32px;
  padding: 0 10px;
  border-radius: var(--radius-sm);
  border: 0;
  outline: 0;
  background: var(--surface-sunken);
  box-shadow: inset 0 0 0 0.5px var(--border-strong);
  font-size: 13px;
}
.key-row input:focus {
  box-shadow: inset 0 0 0 1px var(--accent), 0 0 0 3px var(--accent-soft);
}
.key-row :deep(.btn) {
  height: 32px;
}
.key-error {
  margin-top: 8px;
  font-size: 12px;
  color: var(--red);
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
@media (max-width: 480px) {
  .panel {
    padding: 28px 20px 22px;
  }
}
</style>
