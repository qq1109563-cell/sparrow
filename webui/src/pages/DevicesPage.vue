<script setup lang="ts">
import { computed, onMounted, ref } from 'vue'
import { useRouter } from 'vue-router'
import { KeyRound, Laptop, LogOut, Smartphone, TriangleAlert } from '@lucide/vue'
import { api, ApiError, enc } from '@/api/client'
import type { LoginSession } from '@/api/types'
import { logout } from '@/stores/session'
import { toast } from '@/stores/ui'
import { dateTime, relative } from '@/utils/format'
import Badge from '@/components/ui/Badge.vue'
import Btn from '@/components/ui/Btn.vue'
import Skeleton from '@/components/ui/Skeleton.vue'

const router = useRouter()
const sessions = ref<LoginSession[]>([])
const loading = ref(true)
const error = ref('')
const busy = ref('')
const confirmOthers = ref(false)
const confirmSessionId = ref('')

async function load(): Promise<void> {
  loading.value = true
  try {
    const res = await api.get<LoginSession[]>('/auth/sessions')
    sessions.value = [...res.data].sort((a, b) => Number(b.current) - Number(a.current) || (a.lastSeenAt < b.lastSeenAt ? 1 : -1))
    error.value = ''
  } catch (err) {
    error.value = err instanceof ApiError && (err.status === 404 || err.status === 405) ? '登录设备接口尚未启用。' : (err as Error).message
  } finally {
    loading.value = false
  }
}
onMounted(load)

const others = computed(() => sessions.value.filter((s) => !s.current))

function isPhone(s: LoginSession): boolean {
  return /手机|iOS|Android/.test(s.deviceSummary || '')
}

async function revoke(s: LoginSession): Promise<void> {
  if (s.current) {
    await logout()
    router.replace({ name: 'login' })
    return
  }
  if (confirmSessionId.value !== s.sessionId) {
    confirmSessionId.value = s.sessionId
    return
  }
  busy.value = s.sessionId
  try {
    await api.del(`/auth/sessions/${enc(s.sessionId)}`)
    sessions.value = sessions.value.filter((x) => x.sessionId !== s.sessionId)
    confirmSessionId.value = ''
    toast('该设备已下线', 'success')
  } catch (err) {
    toast('操作失败', 'error', (err as Error).message)
  } finally {
    busy.value = ''
  }
}

async function revokeOthers(): Promise<void> {
  busy.value = 'others'
  try {
    const res = await api.post<{ revoked: number }>('/auth/sessions/actions/revoke-others')
    toast(`已让 ${res.data.revoked} 台设备下线`, 'success')
    confirmOthers.value = false
    await load()
  } catch (err) {
    toast('操作失败', 'error', (err as Error).message)
  } finally {
    busy.value = ''
  }
}
</script>

<template>
  <div class="page">
    <header class="head">
      <div>
        <p class="eyebrow">APPLE ID 风格的安全管理</p>
        <h2>受信任的设备</h2>
        <p class="muted">管理登录过 Sparrow 的设备，会话将在 3 天不使用后自动失效。</p>
      </div>
      <div v-if="others.length" class="head-actions" :aria-live="confirmOthers ? 'polite' : undefined">
        <template v-if="!confirmOthers">
          <Btn variant="danger" @click="confirmOthers = true"><LogOut /> 撤销其他设备</Btn>
        </template>
        <template v-else>
          <span class="confirm-text">确定撤销其他 {{ others.length }} 台设备？</span>
          <Btn variant="danger" :loading="busy === 'others'" @click="revokeOthers">确定</Btn>
          <Btn variant="ghost" @click="confirmOthers = false">取消</Btn>
        </template>
      </div>
    </header>

    <div v-if="error" class="err" role="alert" aria-live="polite">
      <TriangleAlert />
      <span>{{ error }}</span>
      <Btn variant="ghost" size="sm" @click="load">重试</Btn>
    </div>
    <div v-else-if="loading" class="list"><Skeleton v-for="i in 3" :key="i" h="76px" r="14px" /></div>
    <div v-else-if="!sessions.length" class="empty rome-glass" role="status">
      <Laptop aria-hidden="true" />
      <p>暂时没有其他登录设备</p>
      <span>新的登录会话会显示在这里。</span>
    </div>
    <div v-else class="list stagger">
      <p class="section-label">已登录的设备</p>
      <article v-for="s in sessions" :key="s.sessionId" class="item rome-glass" :class="{ current: s.current }">
        <span class="dev"><component :is="isPhone(s) ? Smartphone : Laptop" /></span>
        <div class="info">
          <p class="title">
            {{ s.deviceSummary || s.clientName || '未知设备' }}
            <Badge v-if="s.current" class="current-badge" tone="blue" dot>此设备</Badge>
          </p>
          <p class="meta">
            <span class="method">
              <KeyRound />
              管理密钥
            </span>
            <span v-if="s.sourceAddress" class="mono">{{ s.sourceAddress }}</span>
            <span>最近活动 {{ relative(s.lastSeenAt) }}</span>
          </p>
          <p class="meta faint">登录于 {{ dateTime(s.issuedAt) }} · 最晚 {{ dateTime(s.expiresAt) }} 失效</p>
        </div>
        <div v-if="!s.current && confirmSessionId === s.sessionId" class="revoke-confirm" role="group" :aria-label="'确认撤销' + (s.deviceSummary || s.clientName || '此设备')">
          <span>确定撤销？</span>
          <Btn variant="danger" size="sm" :loading="busy === s.sessionId" @click="revoke(s)">确定</Btn>
          <Btn variant="ghost" size="sm" @click="confirmSessionId = ''">取消</Btn>
        </div>
        <Btn v-else class="revoke" :aria-label="s.current ? '退出当前设备' : ('撤销' + (s.deviceSummary || s.clientName || '此设备'))" :variant="s.current ? 'secondary' : 'danger'" size="sm" :loading="busy === s.sessionId" @click="revoke(s)">
          {{ s.current ? '退出' : '撤销' }}
        </Btn>
      </article>
    </div>
  </div>
</template>

<style scoped>
.page {
  max-width: 860px;
  margin: 0 auto;
  padding: 38px 28px 42px;
  display: flex;
  flex-direction: column;
  gap: 22px;
}
.head {
  display: flex;
  flex-wrap: wrap;
  align-items: flex-start;
  justify-content: space-between;
  gap: 12px;
}
.head h2 {
  font-family: var(--font-display);
  font-size: 30px;
  font-weight: 750;
  letter-spacing: -0.04em;
  color: var(--text);
}
.eyebrow {
  margin-bottom: 6px;
  color: var(--accent);
  font-size: 10px;
  font-weight: 700;
  letter-spacing: 0.14em;
}
.head p {
  margin-top: 4px;
  font-size: 12.5px;
  line-height: 1.6;
}
.head-actions {
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  gap: 8px;
  max-width: 100%;
}
.confirm-text {
  font-size: 12.5px;
  color: var(--text-2);
}
.list {
  display: flex;
  flex-direction: column;
  gap: 10px;
}
.section-label {
  padding: 0 14px 3px;
  color: var(--text-2);
  font-size: 11px;
  font-weight: 650;
  letter-spacing: 0.02em;
}
.item {
  position: relative;
  display: grid;
  grid-template-columns: 46px minmax(0, 1fr) auto;
  align-items: center;
  gap: 14px;
  min-height: 92px;
  padding: 16px 18px;
  border-radius: 22px;
  background: color-mix(in srgb, var(--glass-bg) 88%, transparent);
  box-shadow: var(--glass-specular), 0 16px 34px -24px var(--accent-shadow, var(--accent));
  transition: transform 0.2s var(--ease-out), box-shadow 0.2s, border-color 0.2s;
}
.item.current {
  border-color: color-mix(in srgb, var(--accent) 52%, var(--border));
  background: color-mix(in srgb, var(--accent-soft) 70%, var(--glass-bg));
  box-shadow: var(--glass-specular), 0 18px 36px -24px color-mix(in srgb, var(--accent) 72%, transparent);
}
.item.current::before {
  position: absolute;
  left: 0;
  top: 50%;
  width: 4px;
  height: 42px;
  border-radius: 0 999px 999px 0;
  background: var(--accent);
  content: '';
  transform: translateY(-50%);
}
.item:hover {
  transform: translateY(-1px);
  box-shadow: var(--glass-specular), 0 16px 30px -22px var(--accent-shadow, var(--accent));
}
.dev {
  width: 46px;
  height: 46px;
  border-radius: 15px;
  display: grid;
  place-items: center;
  flex-shrink: 0;
  color: var(--accent);
  background: color-mix(in srgb, var(--accent-soft) 82%, var(--surface-solid) 18%);
  box-shadow: var(--glass-specular);
}
.dev svg {
  width: 21px;
  height: 21px;
}
.info {
  flex: 1;
  min-width: 0;
}
.title {
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  gap: 6px 8px;
  min-width: 0;
  overflow-wrap: anywhere;
  word-break: break-word;
  font-weight: 650;
  letter-spacing: -0.01em;
  color: var(--text);
}
.current-badge {
  color: var(--text-inverse);
  background: var(--accent);
  border-color: var(--border);
}
.meta {
  display: flex;
  flex-wrap: wrap;
  align-items: baseline;
  gap: 2px 12px;
  margin-top: 3px;
  font-size: 12px;
  color: var(--text-2);
  min-width: 0;
  overflow-wrap: anywhere;
  word-break: break-word;
}
.mono {
  min-width: 0;
  overflow-wrap: anywhere;
  word-break: break-word;
}
.meta.faint {
  color: var(--text-3);
  font-size: 11.5px;
}
.method {
  display: inline-flex;
  align-items: center;
  gap: 4px;
}
.method svg {
  width: 12px;
  height: 12px;
}
.err {
  display: flex;
  align-items: center;
  flex-wrap: wrap;
  gap: 8px;
  padding: 14px 16px;
  border: 1px solid color-mix(in srgb, var(--orange) 30%, var(--border));
  border-radius: 18px;
  background: var(--banner-overlay, color-mix(in srgb, var(--orange) 10%, var(--glass-bg)));
  color: var(--text-2);
}
.err > span {
  min-width: 0;
  flex: 1 1 180px;
}
.err svg {
  width: 16px;
  height: 16px;
  color: var(--orange);
}
.empty {
  display: flex;
  flex-direction: column;
  align-items: center;
  gap: 7px;
  padding: 42px 20px;
  border-radius: 22px;
  text-align: center;
  color: var(--text-2);
}
.empty svg {
  width: 28px;
  height: 28px;
  margin-bottom: 4px;
  color: var(--accent);
}
.empty p {
  color: var(--text);
  font-weight: 650;
}
.empty span {
  font-size: 12px;
}
.revoke-confirm {
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  justify-content: flex-end;
  gap: 6px;
  min-width: 0;
  color: var(--text-2);
  font-size: 12px;
  grid-column: 2 / -1;
}

@media (max-width: 767px) {
  .page {
    padding: 24px 14px 30px;
  }
  .head h2 {
    font-size: 26px;
  }
  .item {
    align-items: flex-start;
  }
  .item .revoke {
    grid-column: 2 / -1;
    width: 100%;
    max-width: none;
  }
  .item .revoke-confirm {
    width: 100%;
    grid-column: 2 / -1;
    justify-content: flex-start;
  }
  .head-actions {
    width: 100%;
  }
  .confirm-text {
    flex: 1 1 100%;
  }
}
@media (max-width: 480px) {
  .item {
    grid-template-columns: 40px minmax(0, 1fr);
    gap: 12px;
    padding: 14px;
  }
  .item.current::before {
    height: 36px;
  }
  .dev {
    width: 40px;
    height: 40px;
  }
}
</style>
