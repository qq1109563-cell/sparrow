import { reactive } from 'vue'
import { api } from '@/api/client'
import type { RuntimeStatusData } from '@/api/types'
import { shortChannel } from '@/utils/format'

export const catalog = reactive({
  channels: {} as Record<string, { name: string; type: string; protocol: string; health: string }>,
  status: null as RuntimeStatusData | null,
  loadedAt: 0,
  failed: false,
})

let inflight: Promise<void> | null = null
let refreshQueued = false
let requestSeq = 0

export function refreshCatalog(force = false): Promise<void> {
  if (!force && Date.now() - catalog.loadedAt < 30_000) return Promise.resolve()
  if (inflight) {
    if (force) refreshQueued = true
    return inflight
  }
  const run = async (): Promise<void> => {
    do {
      refreshQueued = false
      const seq = ++requestSeq
      try {
        const res = await api.get<RuntimeStatusData>('/runtime/status')
        if (seq !== requestSeq) continue
        const map: typeof catalog.channels = {}
        for (const ch of res.data.channels) {
          map[ch.id] = { name: ch.name, type: ch.type, protocol: ch.protocol, health: ch.health }
        }
        catalog.channels = map
        catalog.status = res.data
        catalog.loadedAt = Date.now()
        catalog.failed = false
      } catch (err) {
        if (seq === requestSeq) catalog.failed = true
        throw err
      }
    } while (refreshQueued)
  }
  inflight = run().finally(() => {
    inflight = null
  })
  return inflight
}

export function channelName(id: string | null | undefined): string {
  if (!id) return '—'
  return catalog.channels[id]?.name || shortChannel(id)
}
