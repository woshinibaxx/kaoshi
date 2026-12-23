import { useCallback, useEffect, useRef, useState } from 'react'
import Composer from '../components/Composer'
import MessageList from '../components/MessageList'
import Sidebar from '../components/Sidebar'
import { api, streamChat, tokenStore } from '../api/client'
import type { ChatMessage, Conversation, ModelInfo, Source } from '../api/types'

const SUGGESTIONS = [
  { t: '用 React 写一个防抖 hook', d: '并给出使用示例与注意事项' },
  { t: '对比 MySQL 与 PostgreSQL', d: '用表格列出关键差异' },
  { t: '帮我规划 7 天云南旅行', d: '包含交通、住宿与预算' },
  { t: '解释 SSE 与 WebSocket 区别', d: '结合聊天场景说明取舍' },
]

export default function ChatPage({ username, onLogout }: { username: string; onLogout: () => void }) {
  const [conversations, setConversations] = useState<Conversation[]>([])
  const [activeId, setActiveId] = useState<number | null>(null)
  const [messages, setMessages] = useState<ChatMessage[]>([])
  const [models, setModels] = useState<ModelInfo[]>([])
  const [model, setModel] = useState('flash')
  const [thinking, setThinking] = useState(false)
  const [webSearch, setWebSearch] = useState(false)
  const [streaming, setStreaming] = useState(false)
  const [loadingConv, setLoadingConv] = useState(false)
  const [sidebarOpen, setSidebarOpen] = useState(false)
  const abortRef = useRef<AbortController | null>(null)
  const activeIdRef = useRef<number | null>(null)
  activeIdRef.current = activeId

  const loadConversations = useCallback(async () => {
    const list = await api.conversations()
    setConversations(list)
    return list
  }, [])

  useEffect(() => {
    api.models().then((list) => {
      setModels(list)
      if (list.length) setModel(list[0].id)
    }).catch(() => {})
    loadConversations().catch(() => {})
  }, [loadConversations])

  const selectConversation = async (id: number) => {
    if (streaming) return
    setSidebarOpen(false)
    setActiveId(id)
    setMessages([])
    setLoadingConv(true)
    try {
      const rows = await api.messages(id)
      setMessages(rows.map((m) => ({ ...m, streaming: false })))
    } catch {
      setMessages([])
    } finally {
      setLoadingConv(false)
    }
  }

  const newChat = async () => {
    if (streaming) return
    setSidebarOpen(false)
    try {
      const conv = await api.createConversation('新对话')
      setConversations((prev) => [conv, ...prev])
      setActiveId(conv.id)
      setMessages([])
    } catch {
      setActiveId(null)
      setMessages([])
    }
  }

  const rename = async (id: number, title: string) => {
    try {
      const updated = await api.renameConversation(id, title)
      setConversations((prev) => prev.map((c) => (c.id === id ? updated : c)))
    } catch (e: any) {
      alert(e?.message ?? '重命名失败')
    }
  }

  const remove = async (id: number) => {
    try {
      await api.deleteConversation(id)
      setConversations((prev) => prev.filter((c) => c.id !== id))
      if (activeId === id) {
        setActiveId(null)
        setMessages([])
      }
    } catch (e: any) {
      alert(e?.message ?? '删除失败')
    }
  }

  const stop = () => {
    abortRef.current?.abort()
    abortRef.current = null
    setStreaming(false)
    setMessages((prev) =>
      prev.map((m) => (m.streaming ? { ...m, streaming: false, error: '已停止生成' } : m)),
    )
  }

  const send = async (content: string) => {
    if (streaming) return

    let convId = activeId
    if (!convId) {
      const conv = await api.createConversation('新对话')
      setConversations((prev) => [conv, ...prev])
      setActiveId(conv.id)
      convId = conv.id
    }

    const userMsg: ChatMessage = {
      id: `u-${Date.now()}`,
      role: 'user',
      content,
      reasoning: '',
      model: '',
      thinking: 0,
      web_search: 0,
      created_at: new Date().toISOString(),
    }
    const assistantId = `a-${Date.now()}`
    const assistantMsg: ChatMessage = {
      id: assistantId,
      role: 'assistant',
      content: '',
      reasoning: '',
      model: '',
      thinking: Number(thinking),
      web_search: Number(webSearch),
      created_at: new Date().toISOString(),
      streaming: true,
      sources: undefined,
    }
    setMessages((prev) => [...prev, userMsg, assistantMsg])
    setStreaming(true)

    const patch = (fn: (m: ChatMessage) => ChatMessage) =>
      setMessages((prev) => prev.map((m) => (m.id === assistantId ? fn(m) : m)))

    const controller = new AbortController()
    abortRef.current = controller

    try {
      await streamChat(
        {
          conversation_id: convId,
          content,
          model,
          thinking,
          web_search: webSearch,
        },
        {
          onMeta: (data) => {
            setActiveId(data.conversation_id)
            setConversations((prev) =>
              prev.map((c) => (c.id === data.conversation_id ? { ...c, title: data.title } : c)),
            )
          },
          onReasoning: (text) => patch((m) => ({ ...m, reasoning: m.reasoning + text })),
          onDelta: (text) => patch((m) => ({ ...m, content: m.content + text })),
          onSearch: (data) =>
            patch((m) => ({
              ...m,
              sources: data.items as Source[],
              searchNote: data.message,
            })),
          onDone: (data) => {
            patch((m) => ({
              ...m,
              streaming: false,
              model: models.find((x) => x.id === model)?.name ?? model,
              error: data.error || undefined,
            }))
            setStreaming(false)
            abortRef.current = null
            loadConversations().catch(() => {})
          },
          onError: (message) => {
            patch((m) => ({ ...m, streaming: false, error: message }))
            setStreaming(false)
            abortRef.current = null
          },
        },
        controller.signal,
      )
    } catch (e: any) {
      if (e?.name !== 'AbortError') {
        patch((m) => ({ ...m, streaming: false, error: e?.message ?? '网络异常' }))
      }
      setStreaming(false)
      abortRef.current = null
    }
  }

  const activeTitle = conversations.find((c) => c.id === activeId)?.title ?? '新对话'

  return (
    <div className="app-shell">
      <div className={`sidebar-wrap ${sidebarOpen ? 'open' : ''}`}>
        <Sidebar
          conversations={conversations}
          activeId={activeId}
          username={username}
          onNew={newChat}
          onSelect={selectConversation}
          onRename={rename}
          onDelete={remove}
          onLogout={() => {
            tokenStore.clear()
            onLogout()
          }}
        />
      </div>

      <main className="main">
        <header className="topbar">
          <button type="button" className="menu-btn" onClick={() => setSidebarOpen((v) => !v)}>
            ☰
          </button>
          <div className="topbar-title">{activeTitle}</div>
          <div className="topbar-right">
            <span className="badge">{models.find((m) => m.id === model)?.name ?? model}</span>
          </div>
        </header>

        <div className="chat-area">
          {loadingConv ? (
            <div className="center-tip">加载中…</div>
          ) : messages.length === 0 ? (
            <div className="welcome">
              <div className="welcome-logo">🐳</div>
              <h2>我是 DeepSeek，很高兴见到你！</h2>
              <p>可以问我任何问题，试试下面的开始：</p>
              <div className="suggest-grid">
                {SUGGESTIONS.map((s) => (
                  <button key={s.t} type="button" className="suggest" onClick={() => send(s.t)}>
                    <b>{s.t}</b>
                    <span>{s.d}</span>
                  </button>
                ))}
              </div>
            </div>
          ) : (
            <MessageList messages={messages} />
          )}
        </div>

        <Composer
          models={models}
          model={model}
          thinking={thinking}
          webSearch={webSearch}
          disabled={loadingConv}
          streaming={streaming}
          onModelChange={setModel}
          onThinkingChange={setThinking}
          onWebSearchChange={setWebSearch}
          onSend={send}
          onStop={stop}
        />
      </main>
    </div>
  )
}
