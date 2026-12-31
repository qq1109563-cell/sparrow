<script setup lang="ts">
import { computed, onBeforeUnmount, ref, watch } from 'vue'
import { RefreshCw } from '@lucide/vue'
import { api, enc, type Schemas } from '@/api/client'
import { toast } from '@/stores/ui'
import Badge from '@/components/ui/Badge.vue'
import Btn from '@/components/ui/Btn.vue'
import Disclosure from '@/components/ui/Disclosure.vue'
import Modal from '@/components/ui/Modal.vue'
import Skeleton from '@/components/ui/Skeleton.vue'
import { errorLine } from './oauthApi'
import { pick, type LoginFlow, type LoginPoll } from './meta'

type Mutation = Schemas['OAuthMutationData']

const props = defineProps<{ open: boolean; accountId: string }>()
const emit = defineEmits<{ close: []; saved: [] }>()

const flow = ref<LoginFlow | null>(null)
const poll = ref<LoginPoll | null>(null)
const busy = ref(false)
const error = ref('')
let seq = 0

const choices = computed(() => {
  const list = pick<Record<string, unknown>[]>(poll.value?.accountPreview, 'choices')
  return Array.isArray(list) ? list : []
})

async function cancelFlow(f: LoginFlow | null): Promise<void> {
  if (!f) return
  try {
    await api.post(`/oauth/login-flows/${enc(f.flowId)}/cancel`, { flowSecret: f.flowSecret })
  } catch {
    /* already finished */
  }
}

async function start(): Promise<void> {
  const mine = ++seq
  const id = props.accountId
  const prev = flow.value
  flow.value = null
  if (prev) void cancelFlow(prev)
  busy.value = true
  error.value = ''
  poll.value = null
  try {
    const created = (await api.post<LoginFlow>(`/oauth/accounts/${enc(id)}/zhipu/project-flows`)).data
    if (mine !== seq || !props.open || id !== props.accountId) {
      void cancelFlow(created)
      return
    }
    flow.value = created
    const polled = (await api.post<LoginPoll>(`/oauth/login-flows/${enc(created.flowId)}/poll`, { flowSecret: created.flowSecret })).data
    if (mine !== seq || !props.open || id !== props.accountId) return
    poll.value = polled
  } catch (err) {
    if (mine !== seq || !props.open) return
    error.value = errorLine(err)
  } finally {
    if (mine === seq) busy.value = false
  }
}

async function cancel(): Promise<void> {
  seq++
  const f = flow.value
  flow.value = null
  await cancelFlow(f)
}

watch(
  () => props.open,
  (o) => (o ? start() : cancel()),
)
onBeforeUnmount(() => {
  void cancel()
})

async function select(c: Record<string, unknown>): Promise<void> {
  const f = flow.value
  if (!f || busy.value) return
  const mine = ++seq
  const id = props.accountId
  busy.value = true
  try {
    const res = await api.post<Mutation>(`/oauth/login-flows/${enc(f.flowId)}/zhipu/project`, {
      flowSecret: f.flowSecret,
      organizationId: String(pick(c, 'organizationId')),
      projectId: String(pick(c, 'projectId')),
    })
    if (mine !== seq || !props.open || id !== props.accountId) return
    flow.value = null
    toast('已切换团队 / 项目', 'success', res.data.accountId)
    emit('saved')
  } catch (err) {
    if (mine !== seq || !props.open || id !== props.accountId) return
    error.value = errorLine(err)
  } finally {
    if (mine === seq) busy.value = false
  }
}
</script>

<template>
  <Modal :open="open" title="切换团队 / 项目" subtitle="选择这个智谱账号要使用的组织和项目" width="md" @close="emit('close')">
    <Disclosure title="选择使用范围" summary="不会改变账号凭据">
      <div class="sheet-hint"><span class="hint-index">1</span><div><strong>选择使用范围</strong><span>选择后会单独核验席位和订阅状态，账号凭据不会改变。</span></div></div>
    </Disclosure>
    <p v-if="error" class="err" role="alert" aria-live="assertive">{{ error }}</p>
    <div v-else-if="busy && !choices.length" class="sk"><Skeleton v-for="i in 3" :key="i" h="38px" /></div>
    <p v-else-if="!choices.length" class="faint">没有查到可选择的项目。账号保持不变，可以稍后重新查询。</p>
    <div v-else class="list">
      <p class="faint small">席位和订阅状态会在选择后单独核验。</p>
      <button v-for="c in choices" :key="String(pick(c, 'projectId'))" type="button" class="choice" :disabled="busy" @click="select(c)">
        <span class="t">
          <span class="truncate">{{ pick(c, 'organizationName') || pick(c, 'organizationId') }}</span>
          <span class="faint small truncate">{{ pick(c, 'projectName') || pick(c, 'projectId') }}</span>
        </span>
        <Badge :tone="pick(c, 'planScope') === 'team' ? 'purple' : 'blue'">{{ pick(c, 'planScope') === 'team' ? '团队' : '个人' }}</Badge>
      </button>
    </div>
    <template #footer>
      <Btn variant="ghost" @click="emit('close')">取消</Btn>
      <Btn :loading="busy" @click="start"><RefreshCw /> 重新查询</Btn>
    </template>
  </Modal>
</template>

<style scoped>
.list {
  display: flex;
  flex-direction: column;
  gap: 6px;
}
.sheet-hint {
  display: flex;
  align-items: flex-start;
  gap: 10px;
  margin-bottom: 12px;
  padding: 11px 12px;
  border: 1px solid var(--glass-border);
  border-radius: var(--radius-md);
  background: var(--glass-bg);
  box-shadow: var(--glass-specular);
}
.hint-index { display: grid; place-items: center; width: 22px; height: 22px; border-radius: 50%; color: var(--rome-primary-contrast); background: var(--rome-primary-solid); font-size: 11px; font-weight: 700; flex: 0 0 auto; }
.sheet-hint div { display: flex; flex-direction: column; gap: 2px; }
.sheet-hint strong { font-size: 12.5px; }
.sheet-hint span:not(.hint-index) { color: var(--text-2); font-size: 11.5px; line-height: 1.5; }
.choice {
  display: flex;
  align-items: center;
  gap: 10px;
  min-height: 44px;
  padding: 6px 10px;
  border-radius: var(--radius-sm);
  background: var(--glass-bg);
  border: 1px solid var(--border);
  box-shadow: var(--card-highlight);
  text-align: left;
}
.choice:hover:not(:disabled) {
  background: var(--accent-soft);
  border-color: var(--accent-line);
}
.choice:focus-visible {
  outline: 2px solid var(--accent);
  outline-offset: 2px;
}
.choice:active:not(:disabled) { transform: scale(.99); }
.t {
  flex: 1;
  min-width: 0;
  display: flex;
  flex-direction: column;
  font-size: 12.5px;
}
.small {
  font-size: 11.5px;
}
.err {
  color: var(--text-2);
  font-size: 12.5px;
}
.sk {
  display: flex;
  flex-direction: column;
  gap: 6px;
}


/* Rome glass alignment: project choices use a consistent accent focus edge. */
:deep(.faint),
.faint { color: var(--text-2); }
:deep(.modal) { border-color: color-mix(in srgb, var(--accent) 24%, var(--glass-border)); }
.sheet-hint,
.choice { border-color: color-mix(in srgb, var(--accent) 18%, var(--glass-border)); }
.choice:hover:not(:disabled) {
  border-color: var(--accent);
  box-shadow: inset 0 0 0 1px var(--accent-line), var(--shadow-sm);
}
.hint-index { color: var(--text-inverse); }
@media (max-width: 520px) {
  .sheet-hint { padding: 10px; }
  .choice { align-items: flex-start; }
  .choice :deep(.badge) { flex: 0 0 auto; }
}
</style>
