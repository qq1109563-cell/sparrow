import { api, enc, type Schemas } from './client'

export type Operation = Schemas['ManagementOperationData']

const TERMINAL = new Set(['succeeded', 'failed', 'cancelled'])
const DEFAULT_OPERATION_TIMEOUT_MS = 120_000

function abortError(): DOMException {
  return new DOMException('aborted', 'AbortError')
}

function operationCancelledError(): Error {
  const error = new Error('操作轮询已取消')
  error.name = 'AbortError'
  return error
}

function operationTimeoutError(timeoutMs: number): Error {
  const error = new Error(`操作轮询超时（超过 ${Math.ceil(timeoutMs / 1000)} 秒）`)
  error.name = 'TimeoutError'
  return error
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
  opts: {
    onProgress?: (op: Operation) => void
    intervalMs?: number
    signal?: AbortSignal
    timeoutMs?: number
  } = {},
): Promise<Operation> {
  let current: Operation | null = typeof op === 'string' ? null : op
  const id = typeof op === 'string' ? op : op.id
  const timeoutMs = Number.isFinite(opts.timeoutMs)
    ? Math.max(0, opts.timeoutMs as number)
    : DEFAULT_OPERATION_TIMEOUT_MS
  const controller = new AbortController()
  const abortReason: { value: 'cancelled' | 'timeout' | null } = { value: opts.signal?.aborted ? 'cancelled' : null }
  const onAbort = () => {
    abortReason.value = 'cancelled'
    controller.abort()
  }
  if (opts.signal?.aborted) throw operationCancelledError()
  opts.signal?.addEventListener('abort', onAbort, { once: true })
  const timeoutTimer = window.setTimeout(() => {
    abortReason.value = 'timeout'
    controller.abort()
  }, timeoutMs)
  try {
    while (!current || !TERMINAL.has(current.status)) {
      if (current) {
        opts.onProgress?.(current)
        await wait(Math.max(0, opts.intervalMs ?? 1000), controller.signal)
      }
      if (abortReason.value === 'timeout') throw operationTimeoutError(timeoutMs)
      if (abortReason.value === 'cancelled' || controller.signal.aborted) throw operationCancelledError()
      try {
        current = (await api.get<Operation>(`/operations/${enc(id)}`, undefined, controller.signal)).data
      } catch (error) {
        if (abortReason.value === 'timeout') throw operationTimeoutError(timeoutMs)
        if (abortReason.value === 'cancelled' || (error as Error)?.name === 'AbortError') throw operationCancelledError()
        throw error
      }
    }
    opts.onProgress?.(current)
    return current
  } catch (error) {
    if (abortReason.value === 'timeout') throw operationTimeoutError(timeoutMs)
    if (abortReason.value === 'cancelled') throw operationCancelledError()
    if ((error as Error)?.name === 'AbortError') throw operationCancelledError()
    throw error
  } finally {
    window.clearTimeout(timeoutTimer)
    opts.signal?.removeEventListener('abort', onAbort)
    controller.abort()
  }
}

export async function cancelOperation(id: string): Promise<void> {
  await api.del(`/operations/${enc(id)}`)
}

export function operationErrorText(op: Operation): string {
  const e = op.error as { message?: string; code?: string } | null
  return e?.message || e?.code || '任务失败'
}
