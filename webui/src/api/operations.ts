import { api, enc, type Schemas } from './client'

export type Operation = Schemas['ManagementOperationData']

const TERMINAL = new Set(['succeeded', 'failed', 'cancelled'])

function abortError(): DOMException {
  return new DOMException('aborted', 'AbortError')
}

function wait(ms: number, signal?: AbortSignal): Promise<void> {
  if (signal?.aborted) return Promise.reject(abortError())
  return new Promise((resolve, reject) => {
    let timer: number
    const finish = () => {
      window.clearTimeout(timer)
      signal?.removeEventListener('abort', abort)
      resolve()
    }
    const abort = () => {
      window.clearTimeout(timer)
      signal?.removeEventListener('abort', abort)
      reject(abortError())
    }
    timer = window.setTimeout(finish, ms)
    signal?.addEventListener('abort', abort, { once: true })
  })
}

export function isOperation(value: unknown): value is Operation {
  return Boolean(value && typeof value === 'object' && 'id' in value && 'status' in value && 'kind' in value)
}

/** Poll a 202 Operation until it reaches a terminal state. */
export async function waitOperation(
  op: Operation | string,
  opts: { onProgress?: (op: Operation) => void; intervalMs?: number; signal?: AbortSignal } = {},
): Promise<Operation> {
  let current: Operation | null = typeof op === 'string' ? null : op
  const id = typeof op === 'string' ? op : op.id
  while (!current || !TERMINAL.has(current.status)) {
    if (current) {
      opts.onProgress?.(current)
      await wait(Math.max(0, opts.intervalMs ?? 1000), opts.signal)
    }
    if (opts.signal?.aborted) throw abortError()
    current = (await api.get<Operation>(`/operations/${enc(id)}`, undefined, opts.signal)).data
  }
  opts.onProgress?.(current)
  return current
}

export async function cancelOperation(id: string): Promise<void> {
  await api.del(`/operations/${enc(id)}`)
}

export function operationErrorText(op: Operation): string {
  const e = op.error as { message?: string; code?: string } | null
  return e?.message || e?.code || '任务失败'
}
