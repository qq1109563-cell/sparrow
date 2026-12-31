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
  busy.value = s.sessionId
  try {
    await api.del(`/auth/sessions/${enc(s.sessionId)}`)
    sessions.value = sessions.value.filter((x) => x.sessionId !== s.sessionId)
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
      <div v-if="others.length" class="head-actions">
        <template v-if="!confirmOthers">
          <Btn variant="danger" @click="confirmOthers = true"><LogOut /> 移除其他设备</Btn>
        </template>
        <template v-else>
          <span class="confirm-text">确定让其他 {{ others.length }} 台设备下线？</span>
          <Btn variant="danger" :loading="busy === 'others'" @click="revokeOthers">确定</Btn>
          <Btn variant="ghost" @click="confirmOthers = false">取消</Btn>
        </template>
      </div>
    </header>

    <p v-if="error" class="err"><TriangleAlert /> {{ error }}</p>
    <div v-else-if="loading" class="list"><Skeleton v-for="i in 3" :key="i" h="76px" r="14px" /></div>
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
        <Btn class="revoke" :variant="s.current ? 'secondary' : 'danger'" size="sm" :loading="busy === s.sessionId" @click="revoke(s)">
          {{ s.current ? '退出' : '移除' }}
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
  display: flex;
  align-items: center;
  gap: 14px;
  min-height: 92px;
  padding: 16px 18px;
  border-radius: 22px;
  background: color-mix(in srgb, var(--rome-glass) 88%, transparent);
  box-shadow: inset 0 1px 0 var(--rome-glass-highlight), 0 16px 34px -24px rgb(74 60 110 / 44%);
  transition: transform 0.2s var(--ease-out), box-shadow 0.2s, border-color 0.2s;
}
.item.current {
  border-color: color-mix(in srgb, var(--accent) 52%, var(--rome-glass-border));
  background: color-mix(in srgb, var(--accent-soft) 70%, var(--rome-glass));
  box-shadow: inset 0 1px 0 var(--rome-glass-highlight), 0 18px 36px -24px color-mix(in srgb, var(--accent) 72%, transparent);
}
.item:hover {
  transform: translateY(-1px);
  box-shadow: 0 16px 30px -22px rgba(14, 40, 78, 0.42), inset 0 1px 0 rgba(255, 255, 255, 0.72);
}
.dev {
  width: 46px;
  height: 46px;
  border-radius: 15px;
  display: grid;
  place-items: center;
  flex-shrink: 0;
  color: var(--accent);
  background: color-mix(in srgb, var(--accent-soft) 82%, white 18%);
  box-shadow: inset 0 1px 0 rgba(255, 255, 255, 0.7);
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
  color: var(--rome-primary-contrast);
  background: var(--rome-primary-solid);
  border-color: color-mix(in srgb, var(--rome-primary-solid) 80%, white);
}
.meta {
  display: flex;
  flex-wrap: wrap;
  align-items: baseline;
  gap: 2px 12px;
  margin-top: 3px;
  font-size: 12px;
  color: var(--text-2);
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
  gap: 8px;
  color: var(--text-2);
}
.err svg {
  width: 16px;
  height: 16px;
  color: var(--orange);
}

@media (prefers-color-scheme: dark) {
  .item {
    box-shadow: 0 12px 28px -22px rgba(0, 0, 0, 0.7), inset 0 1px 0 rgba(255, 255, 255, 0.12);
  }
}
@media (max-width: 767px) {
  .page {
    padding: 24px 14px 30px;
  }
  .head h2 {
    font-size: 26px;
  }
  .item {
    flex-wrap: wrap;
  }
  .item .revoke {
    margin-left: 60px;
  }
}
</style>
