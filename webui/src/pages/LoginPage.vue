<script setup lang="ts">
import { computed, onMounted, ref } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { TriangleAlert } from '@lucide/vue'
import { api, ApiError, type Schemas } from '@/api/client'
import type { LoginOptions } from '@/api/types'
import { deviceSummary, loadSession } from '@/stores/session'
import BrandMark from '@/components/shell/BrandMark.vue'
import Btn from '@/components/ui/Btn.vue'

type Phase = 'idle' | 'approved'
type ManagementLoginOptions = Pick<LoginOptions, 'managementKey'>

const route = useRoute()
const router = useRouter()

const options = ref<ManagementLoginOptions | null>(null)
const phase = ref<Phase>('idle')
const keyValue = ref('')
const keyBusy = ref(false)
const keyError = ref('')

const expiredBanner = computed(() => route.query.expired === '1')

onMounted(async () => {
  try {
    options.value = (await api.get<LoginOptions>('/auth/login-options')).data
  } catch {
    options.value = { managementKey: { available: true } }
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
    const grant: Schemas['ManagementKeyGrant'] = {
      grantType: 'managementKey',
      managementKey: keyValue.value.trim(),
      sessionTransport: 'cookie',
      clientName: 'Sparrow WebUI',
      deviceSummary: deviceSummary(),
    }
    await api.post('/auth/sessions', grant)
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
        <div class="mark-wrap">
          <BrandMark :size="72" />
        </div>
        <p class="eyebrow">SPARROW ADMIN</p>
        <h1>Sparrow</h1>
        <p class="subtitle">轻盈、安全的管理控制台</p>
      </header>

      <p v-if="expiredBanner && phase === 'idle'" class="banner"><TriangleAlert /> 登录已过期，请重新登录。</p>

      <Transition name="swap" mode="out-in">
        <section v-if="phase === 'approved'" key="ok" class="stage">
          <span class="success-mark" aria-hidden="true">✓</span>
          <p class="lead">登录成功，正在进入…</p>
        </section>
        <section v-else key="idle" class="stage">
          <p class="lead">使用管理密钥登录</p>
          <p class="supporting">输入密钥以继续访问 Sparrow 控制台</p>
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
              <Btn type="submit" variant="primary" size="lg" :loading="keyBusy" :disabled="!keyValue.trim()">登录</Btn>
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
  padding: 32px 16px;
  overflow: hidden;
  isolation: isolate;
  background:
    radial-gradient(circle at 12% 18%, rgba(100, 210, 255, 0.22), transparent 34%),
    radial-gradient(circle at 86% 72%, rgba(10, 132, 255, 0.18), transparent 36%),
    linear-gradient(145deg, #eaf5ff 0%, #f7fbff 48%, #e9f0fb 100%);
}
:global(:root[data-theme='dark']) .login {
  background:
    radial-gradient(circle at 12% 18%, rgba(64, 200, 224, 0.18), transparent 34%),
    radial-gradient(circle at 86% 72%, rgba(10, 132, 255, 0.2), transparent 36%),
    linear-gradient(145deg, #081526 0%, #101e32 48%, #070e1c 100%);
}
.aurora {
  position: absolute;
  inset: -25%;
  filter: blur(74px) saturate(145%);
  opacity: 0.86;
  z-index: -1;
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
  background: radial-gradient(circle, rgba(92, 201, 255, 0.5), transparent 65%);
}
.b2 {
  width: 52vmax;
  height: 52vmax;
  right: 2%;
  top: 18%;
  background: radial-gradient(circle, rgba(76, 139, 255, 0.46), transparent 65%);
  animation-duration: 28s;
  animation-delay: -6s;
}
.b3 {
  width: 40vmax;
  height: 40vmax;
  left: 32%;
  bottom: 0;
  background: radial-gradient(circle, rgba(206, 226, 255, 0.56), transparent 65%);
  animation-duration: 25s;
  animation-delay: -12s;
}
:global(:root[data-theme='light']) .aurora {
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
  opacity: 0.035;
  pointer-events: none;
  background-image: url("data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' width='160' height='160'%3E%3Cfilter id='n'%3E%3CfeTurbulence type='fractalNoise' baseFrequency='0.9' numOctaves='3' stitchTiles='stitch'/%3E%3C/filter%3E%3Crect width='100%25' height='100%25' filter='url(%23n)'/%3E%3C/svg%3E");
}
.panel {
  position: relative;
  width: min(430px, 100%);
  padding: 42px 38px 34px;
  border-radius: 28px;
  border: 1px solid color-mix(in srgb, white 62%, transparent);
  background: color-mix(in srgb, var(--surface-raised) 58%, transparent);
  box-shadow:
    0 34px 90px -28px rgba(25, 72, 132, 0.42),
    0 14px 34px -22px rgba(16, 44, 84, 0.28),
    inset 0 1px 0 rgba(255, 255, 255, 0.94),
    inset 0 -1px 0 rgba(255, 255, 255, 0.2);
  backdrop-filter: blur(36px) saturate(200%);
  -webkit-backdrop-filter: blur(36px) saturate(200%);
  animation: fade-up 0.6s var(--ease-out) both;
}
:global(:root[data-theme='dark']) .panel {
  border-color: rgba(255, 255, 255, 0.2);
  background: color-mix(in srgb, #17273d 64%, transparent);
  box-shadow:
    0 34px 90px -28px rgba(0, 0, 0, 0.78),
    0 14px 34px -22px rgba(0, 0, 0, 0.5),
    inset 0 1px 0 rgba(255, 255, 255, 0.28),
    inset 0 -1px 0 rgba(255, 255, 255, 0.06);
}
.brand {
  display: flex;
  flex-direction: column;
  align-items: center;
  gap: 5px;
  margin-bottom: 32px;
}
.mark-wrap {
  display: grid;
  place-items: center;
  width: 94px;
  height: 94px;
  margin-bottom: 8px;
  border-radius: 30px;
  border: 1px solid rgba(255, 255, 255, 0.76);
  background: linear-gradient(145deg, rgba(255, 255, 255, 0.66), rgba(255, 255, 255, 0.18));
  box-shadow: 0 18px 34px -16px rgba(33, 93, 173, 0.48), inset 0 1px 0 rgba(255, 255, 255, 0.9);
}
.mark-wrap :deep(.mark) {
  border-radius: 26%;
  box-shadow: 0 10px 22px -10px rgba(21, 87, 164, 0.66);
}
.brand h1 {
  margin-top: 0;
  font-family: var(--font-display);
  font-size: 32px;
  font-weight: 750;
  letter-spacing: -0.04em;
}
.eyebrow {
  order: 2;
  margin-top: 4px;
  color: var(--accent);
  font-size: 10px;
  font-weight: 700;
  letter-spacing: 0.2em;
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
  gap: 6px;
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
}
.success-mark {
  display: grid;
  place-items: center;
  width: 42px;
  height: 42px;
  margin-bottom: 4px;
  border-radius: 50%;
  color: white;
  background: var(--green);
  box-shadow: 0 8px 18px -8px color-mix(in srgb, var(--green) 80%, transparent);
}
.key {
  margin-top: 25px;
}
.key-form label {
  display: block;
  margin-bottom: 8px;
  font-size: 12px;
  font-weight: 600;
  color: var(--text-2);
}
.key-row {
  display: flex;
  flex-direction: column;
  gap: 10px;
}
.key-row input {
  width: 100%;
  height: 46px;
  padding: 0 15px;
  border-radius: 15px;
  border: 1px solid color-mix(in srgb, var(--border-strong) 76%, transparent);
  outline: 0;
  background: color-mix(in srgb, var(--surface-sunken) 72%, white 28%);
  box-shadow: inset 0 1px 2px rgba(20, 47, 81, 0.05);
  font-size: 14px;
  transition: border-color 0.2s, box-shadow 0.2s, background 0.2s;
}
.key-row input:focus {
  border-color: var(--accent);
  background: color-mix(in srgb, var(--surface) 82%, white 18%);
  box-shadow: 0 0 0 4px var(--accent-soft), 0 6px 16px -12px var(--accent);
}
.key-row :deep(.btn) {
  width: 100%;
  height: 46px;
  border-radius: 15px;
  font-weight: 650;
  letter-spacing: 0.01em;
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
    padding: 34px 22px 26px;
  }
}
</style>
