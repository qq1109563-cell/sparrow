import { reactive } from 'vue'
import { api, type Schemas } from '@/api/client'
import { onEvent } from '@/api/events'

export type NotificationItem = Schemas['NotificationItemData']
export type NotificationView = 'unread' | 'read'

interface Page {
  items: NotificationItem[]
  unreadCount: number
}

export const notifications = reactive({
  unread: 0,
  /** Bumped on every server-side change so an open list knows to reload. */
  version: 0,
})

let timer: number | undefined
let unreadRequestSeq = 0
let refreshQueued = false
let visible = typeof document === 'undefined' || document.visibilityState === 'visible'

export async function refreshUnread(): Promise<void> {
  const seq = ++unreadRequestSeq
  try {
    const r = await api.get<Page>('/notifications', { view: 'unread', pageSize: 1 })
    if (seq !== unreadRequestSeq) return
    notifications.unread = r.data.unreadCount
  } catch {
    /* the badge keeps its last known value */
  }
}

function changed(): void {
  // Bursts (one sweep pausing several accounts) collapse into one read.
  if (!visible) {
    if (typeof window !== 'undefined') window.clearTimeout(timer)
    timer = undefined
    refreshQueued = true
    return
  }
  if (typeof window === 'undefined') {
    notifications.version += 1
    void refreshUnread()
    return
  }
  window.clearTimeout(timer)
  timer = window.setTimeout(() => {
    timer = undefined
    if (!visible) {
      refreshQueued = true
      return
    }
    notifications.version += 1
    void refreshUnread()
  }, 400)
}

onEvent('notification.created', changed)
onEvent('hello', changed)

if (typeof document !== 'undefined') {
  document.addEventListener('visibilitychange', () => {
    visible = document.visibilityState === 'visible'
    if (visible && refreshQueued) {
      refreshQueued = false
      changed()
    }
  })
}

export async function fetchNotifications(view: NotificationView, page: number, pageSize = 30) {
  const seq = ++unreadRequestSeq
  const r = await api.get<Page>('/notifications', { view, page, pageSize })
  if (seq === unreadRequestSeq) notifications.unread = r.data.unreadCount
  return { items: r.data.items, hasNext: Boolean(r.meta.hasNext), total: r.meta.total ?? r.data.items.length }
}

export async function markRead(ids: string[], all = false): Promise<void> {
  const seq = ++unreadRequestSeq
  const r = await api.post<{ unreadCount: number }>('/notifications/actions/mark-read', { ids, all })
  if (seq === unreadRequestSeq) notifications.unread = r.data.unreadCount
}
