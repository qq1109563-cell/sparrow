import { reactive } from 'vue'
import { API_BASE } from './client'
import type { ServerEventMap, ServerEventType } from './types'

export type LinkState = 'idle' | 'connecting' | 'open' | 'retrying' | 'unauthorized' | 'closed'

type Handler<K extends ServerEventType> = (data: ServerEventMap[K], ts: string) => void

const handlers = new Map<ServerEventType, Set<Handler<ServerEventType>>>()

export const eventLink = reactive({
  state: 'idle' as LinkState,
  lastMessageAt: 0,
  connectedAt: 0,
  retries: 0,
  connectCount: 0,
})

let socket: WebSocket | null = null
let retryTimer: number | undefined
let watchdog: number | undefined
let wanted = false
let connectionId = 0

function url(): string {
  const scheme = location.protocol === 'https:' ? 'wss:' : 'ws:'
  return `${scheme}//${location.host}${API_BASE}/events`
}

function dispatch(type: ServerEventType, data: unknown, ts: string): void {
  const set = handlers.get(type)
  if (!set) return
  for (const fn of set) {
    try {
      fn(data as never, ts)
    } catch (err) {
      console.error('[events] handler failed', type, err)
    }
  }
}

function scheduleRetry(): void {
  if (!wanted) return
  window.clearTimeout(retryTimer)
  eventLink.state = 'retrying'
  const delay = Math.min(30_000, 1000 * 2 ** Math.min(eventLink.retries, 5)) + Math.random() * 500
  eventLink.retries += 1
  retryTimer = window.setTimeout(() => {
    retryTimer = undefined
    open()
  }, delay)
}

function armWatchdog(): void {
  window.clearTimeout(watchdog)
  watchdog = window.setTimeout(() => socket?.close(4000, 'stale'), 65_000)
}

function open(): void {
  window.clearTimeout(retryTimer)
  retryTimer = undefined
  if (!wanted) return
  const id = ++connectionId
  eventLink.state = 'connecting'
  let ws: WebSocket
  try {
    ws = new WebSocket(url())
  } catch {
    scheduleRetry()
    return
  }
  socket = ws
  ws.onopen = () => {
    if (socket !== ws || id !== connectionId) return
    eventLink.state = 'open'
    eventLink.connectedAt = Date.now()
    eventLink.retries = 0
    eventLink.connectCount += 1
    armWatchdog()
    // lastMessageAt still belongs to the previous connection: events after it were missed.
    if (eventLink.connectCount > 1) {
      dispatch('resync', { reason: 'reconnect', since: eventLink.lastMessageAt }, new Date().toISOString())
    }
  }
  ws.onmessage = (msg) => {
    if (socket !== ws || id !== connectionId) return
    eventLink.lastMessageAt = Date.now()
    armWatchdog()
    let parsed: { type?: ServerEventType; ts?: string; data?: unknown }
    try {
      parsed = JSON.parse(String(msg.data))
    } catch {
      return
    }
    if (parsed && typeof parsed === 'object' && typeof parsed.type === 'string') {
      dispatch(parsed.type as ServerEventType, parsed.data ?? {}, parsed.ts || new Date().toISOString())
    }
  }
  ws.onclose = (ev) => {
    if (socket !== ws || id !== connectionId) return
    socket = null
    window.clearTimeout(watchdog)
    if (ev.code === 4401) {
      eventLink.state = 'unauthorized'
      return
    }
    if (!wanted) {
      eventLink.state = 'closed'
      return
    }
    scheduleRetry()
  }
}

export function connectEvents(): void {
  wanted = true
  if (socket || eventLink.state === 'connecting') return
  open()
}

/** Close the current stream and establish a fresh connection immediately. */
export function reconnectEvents(): void {
  wanted = true
  connectionId += 1
  window.clearTimeout(retryTimer)
  retryTimer = undefined
  window.clearTimeout(watchdog)
  watchdog = undefined
  const previous = socket
  socket = null
  previous?.close(1000, 'reconnect')
  eventLink.retries = 0
  open()
}

export function disconnectEvents(): void {
  wanted = false
  connectionId += 1
  window.clearTimeout(retryTimer)
  retryTimer = undefined
  window.clearTimeout(watchdog)
  watchdog = undefined
  socket?.close(1000, 'bye')
  socket = null
  eventLink.state = 'closed'
  eventLink.connectCount = 0
}

export function onEvent<K extends ServerEventType>(type: K, fn: Handler<K>): () => void {
  let set = handlers.get(type)
  if (!set) {
    set = new Set()
    handlers.set(type, set)
  }
  set.add(fn as Handler<ServerEventType>)
  return () => set!.delete(fn as Handler<ServerEventType>)
}

document.addEventListener('visibilitychange', () => {
  if (document.visibilityState === 'visible' && wanted && !socket && eventLink.state !== 'unauthorized') {
    eventLink.retries = 0
    open()
  }
})
