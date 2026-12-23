import type { ChatMessage, Conversation, ModelInfo, StreamHandlers } from './types'

const BASE = import.meta.env.VITE_API_BASE ?? ''
const TOKEN_KEY = 'ds_token'
const USER_KEY = 'ds_user'

export const tokenStore = {
  get: () => localStorage.getItem(TOKEN_KEY),
  set: (t: string) => localStorage.setItem(TOKEN_KEY, t),
  clear: () => {
    localStorage.removeItem(TOKEN_KEY)
    localStorage.removeItem(USER_KEY)
  },
  user: () => localStorage.getItem(USER_KEY),
  setUser: (u: string) => localStorage.setItem(USER_KEY, u),
}

export class ApiError extends Error {
  status: number
  constructor(message: string, status: number) {
    super(message)
    this.status = status
  }
}

async function request<T>(path: string, options: RequestInit = {}): Promise<T> {
  const token = tokenStore.get()
  const headers: Record<string, string> = {
    'Content-Type': 'application/json',
    ...(options.headers as Record<string, string>),
  }
  if (token) headers.Authorization = `Bearer ${token}`

  const res = await fetch(`${BASE}${path}`, { ...options, headers })
  if (res.status === 401) {
    tokenStore.clear()
    throw new ApiError('登录已过期，请重新登录', 401)
  }
  if (!res.ok) {
    let detail = `请求失败 (${res.status})`
    try {
      const body = await res.json()
      if (typeof body.detail === 'string') detail = body.detail
      else if (Array.isArray(body.detail) && body.detail[0]?.msg) detail = body.detail[0].msg
    } catch {
      /* ignore */
    }
    throw new ApiError(detail, res.status)
  }
  if (res.status === 204) return undefined as T
  return (await res.json()) as T
}

export const api = {
  register: (username: string, password: string) =>
    request<{ access_token: string; username: string }>('/api/auth/register', {
      method: 'POST',
      body: JSON.stringify({ username, password }),
    }),
  login: (username: string, password: string) =>
    request<{ access_token: string; username: string }>('/api/auth/login', {
      method: 'POST',
      body: JSON.stringify({ username, password }),
    }),
  models: () => request<ModelInfo[]>('/api/models'),
  conversations: () => request<Conversation[]>('/api/conversations'),
  createConversation: (title?: string) =>
    request<Conversation>('/api/conversations', {
      method: 'POST',
      body: JSON.stringify({ title }),
    }),
  renameConversation: (id: number, title: string) =>
    request<Conversation>(`/api/conversations/${id}`, {
      method: 'PATCH',
      body: JSON.stringify({ title }),
    }),
  deleteConversation: (id: number) =>
    request<void>(`/api/conversations/${id}`, { method: 'DELETE' }),
  messages: (id: number) => request<ChatMessage[]>(`/api/conversations/${id}/messages`),
}

/** 手写 SSE 解析：POST + Authorization，EventSource 做不到 */
export async function streamChat(
  payload: {
    conversation_id: number | null
    content: string
    model: string
    thinking: boolean
    web_search: boolean
  },
  handlers: StreamHandlers,
  signal?: AbortSignal,
): Promise<void> {
  const token = tokenStore.get()
  const res = await fetch(`${BASE}/api/chat/stream`, {
    method: 'POST',
    headers: {
      'Content-Type': 'application/json',
      Accept: 'text/event-stream',
      ...(token ? { Authorization: `Bearer ${token}` } : {}),
    },
    body: JSON.stringify(payload),
    signal,
  })

  if (!res.ok || !res.body) {
    let detail = `流式请求失败 (${res.status})`
    try {
      const body = await res.json()
      if (typeof body.detail === 'string') detail = body.detail
    } catch {
      /* ignore */
    }
    handlers.onError?.(detail)
    return
  }

  const reader = res.body.getReader()
  const decoder = new TextDecoder('utf-8')
  let buffer = ''

  const dispatch = (event: string, data: string) => {
    let parsed: any = {}
    try {
      parsed = data ? JSON.parse(data) : {}
    } catch {
      return
    }
    switch (event) {
      case 'meta':
        handlers.onMeta?.(parsed)
        break
      case 'reasoning':
        handlers.onReasoning?.(parsed.text ?? '')
        break
      case 'delta':
        handlers.onDelta?.(parsed.text ?? '')
        break
      case 'search':
        handlers.onSearch?.(parsed)
        break
      case 'done':
        handlers.onDone?.(parsed)
        break
      case 'error':
        handlers.onError?.(parsed.message ?? '未知错误')
        break
      default:
        break
    }
  }

  while (true) {
    const { value, done } = await reader.read()
    if (done) break
    buffer += decoder.decode(value, { stream: true })

    let idx: number
    while ((idx = buffer.indexOf('\n\n')) !== -1) {
      const raw = buffer.slice(0, idx)
      buffer = buffer.slice(idx + 2)
      let event = 'message'
      const dataLines: string[] = []
      for (const line of raw.split('\n')) {
        if (line.startsWith('event:')) event = line.slice(6).trim()
        else if (line.startsWith('data:')) dataLines.push(line.slice(5).trim())
      }
      dispatch(event, dataLines.join('\n'))
    }
  }
}
