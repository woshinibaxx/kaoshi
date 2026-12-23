import { useState } from 'react'
import type { Conversation } from '../api/types'

interface Props {
  conversations: Conversation[]
  activeId: number | null
  username: string
  onNew: () => void
  onSelect: (id: number) => void
  onRename: (id: number, title: string) => void
  onDelete: (id: number) => void
  onLogout: () => void
  onClose?: () => void
}

export default function Sidebar(props: Props) {
  const { conversations, activeId, username, onNew, onSelect, onRename, onDelete, onLogout } = props
  const [editingId, setEditingId] = useState<number | null>(null)
  const [draft, setDraft] = useState('')

  const startRename = (c: Conversation) => {
    setEditingId(c.id)
    setDraft(c.title)
  }

  const commitRename = () => {
    if (editingId != null && draft.trim()) onRename(editingId, draft.trim())
    setEditingId(null)
  }

  return (
    <aside className="sidebar">
      <div className="brand">
        <span className="logo">🐳</span>
        <span>DeepSeek</span>
      </div>

      <button type="button" className="new-chat" onClick={onNew}>
        <span>＋</span> 新建对话
      </button>

      <div className="conv-scroll">
        <div className="conv-group">对话</div>
        {conversations.length === 0 && <div className="empty-tip">还没有对话，点上方新建</div>}
        {conversations.map((c) => (
          <div
            key={c.id}
            className={`conv-item ${activeId === c.id ? 'active' : ''}`}
            onClick={() => onSelect(c.id)}
          >
            {editingId === c.id ? (
              <input
                autoFocus
                className="rename-input"
                value={draft}
                onChange={(e) => setDraft(e.target.value)}
                onClick={(e) => e.stopPropagation()}
                onBlur={commitRename}
                onKeyDown={(e) => {
                  if (e.key === 'Enter') commitRename()
                  if (e.key === 'Escape') setEditingId(null)
                }}
              />
            ) : (
              <>
                <span className="conv-title" title={c.title}>
                  {c.title}
                </span>
                <span className="conv-actions" onClick={(e) => e.stopPropagation()}>
                  <button type="button" title="重命名" onClick={() => startRename(c)}>
                    ✎
                  </button>
                  <button
                    type="button"
                    title="删除"
                    onClick={() => {
                      if (window.confirm(`删除会话「${c.title}」？`)) onDelete(c.id)
                    }}
                  >
                    🗑
                  </button>
                </span>
              </>
            )}
          </div>
        ))}
      </div>

      <div className="user-box">
        <div className="user-info">
          <div className="user-avatar">{username.slice(0, 1).toUpperCase()}</div>
          <span>{username}</span>
        </div>
        <button type="button" className="logout" onClick={onLogout}>
          退出
        </button>
      </div>
    </aside>
  )
}
