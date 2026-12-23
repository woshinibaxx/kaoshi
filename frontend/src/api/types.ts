export interface Conversation {
  id: number
  title: string
  created_at: string
  updated_at: string
}

export interface ChatMessage {
  id: number | string
  role: 'user' | 'assistant'
  content: string
  reasoning: string
  model: string
  thinking: number
  web_search: number
  created_at: string
  /** 前端本地态 */
  streaming?: boolean
  sources?: Source[]
  searchNote?: string
  error?: string
}

export interface ModelInfo {
  id: string
  name: string
  desc: string
  supports_thinking: boolean
}

export interface Source {
  title: string
  url: string
  snippet: string
}

export interface StreamHandlers {
  onMeta?: (data: { conversation_id: number; title: string }) => void
  onReasoning?: (text: string) => void
  onDelta?: (text: string) => void
  onSearch?: (data: { items: Source[]; message: string }) => void
  onDone?: (data: { message_id: number; conversation_id: number; error?: string }) => void
  onError?: (message: string) => void
}
