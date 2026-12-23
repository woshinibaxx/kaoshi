import { useState } from 'react'
import Markdown from './Markdown'
import type { ChatMessage } from '../api/types'

export default function MessageItem({ msg }: { msg: ChatMessage }) {
  const [openReasoning, setOpenReasoning] = useState(false)

  if (msg.role === 'user') {
    return (
      <div className="msg-row user">
        <div className="bubble user-bubble">{msg.content}</div>
      </div>
    )
  }

  const hasReasoning = !!msg.reasoning
  return (
    <div className="msg-row assistant">
      <div className="avatar">DS</div>
      <div className="assistant-body">
        {hasReasoning && (
          <div className={`reasoning ${openReasoning ? 'open' : ''}`}>
            <button type="button" className="reasoning-head" onClick={() => setOpenReasoning((v) => !v)}>
              <span className="dot" />
              已深度思考{msg.streaming ? '中…' : ''}
              <span className="chev">{openReasoning ? '收起' : '展开'}</span>
            </button>
            {openReasoning && <div className="reasoning-body">{msg.reasoning}</div>}
          </div>
        )}

        {!!msg.sources?.length && (
          <div className="sources">
            <div className="sources-title">联网搜索 · {msg.sources.length} 条来源</div>
            <div className="source-list">
              {msg.sources.map((s, i) => (
                <a key={i} className="source" href={s.url} target="_blank" rel="noreferrer noopener">
                  <span className="source-index">{i + 1}</span>
                  <span className="source-text">
                    <b>{s.title || s.url}</b>
                    {s.snippet && <em>{s.snippet.slice(0, 80)}</em>}
                  </span>
                </a>
              ))}
            </div>
          </div>
        )}

        {msg.searchNote && <div className="search-note">{msg.searchNote}</div>}

        {msg.content ? (
          <Markdown text={msg.content} />
        ) : (
          <div className="typing">
            <span />
            <span />
            <span />
          </div>
        )}

        {msg.streaming && <span className="caret" />}
        {msg.error && <div className="error-note">{msg.error}</div>}
        {!msg.streaming && msg.model && <div className="msg-meta">{msg.model}</div>}
      </div>
    </div>
  )
}
