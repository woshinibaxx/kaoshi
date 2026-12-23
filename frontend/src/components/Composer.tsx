import { useEffect, useRef, useState } from 'react'
import type { ModelInfo } from '../api/types'

interface Props {
  models: ModelInfo[]
  model: string
  thinking: boolean
  webSearch: boolean
  disabled: boolean
  streaming: boolean
  onModelChange: (id: string) => void
  onThinkingChange: (v: boolean) => void
  onWebSearchChange: (v: boolean) => void
  onSend: (text: string) => void
  onStop: () => void
}

export default function Composer(props: Props) {
  const { models, model, thinking, webSearch, disabled, streaming } = props
  const [text, setText] = useState('')
  const areaRef = useRef<HTMLTextAreaElement>(null)

  useEffect(() => {
    const el = areaRef.current
    if (!el) return
    el.style.height = 'auto'
    el.style.height = `${Math.min(el.scrollHeight, 200)}px`
  }, [text])

  const submit = () => {
    const value = text.trim()
    if (!value || disabled || streaming) return
    props.onSend(value)
    setText('')
  }

  return (
    <div className="composer">
      <div className="composer-box">
        <textarea
          ref={areaRef}
          rows={1}
          placeholder="给 DeepSeek 发送消息"
          value={text}
          onChange={(e) => setText(e.target.value)}
          onKeyDown={(e) => {
            if (e.key === 'Enter' && !e.shiftKey) {
              e.preventDefault()
              submit()
            }
          }}
        />

        <div className="composer-bar">
          <div className="toggles">
            <button
              type="button"
              className={`toggle ${thinking ? 'on' : ''}`}
              onClick={() => props.onThinkingChange(!thinking)}
            >
              <span className="ico">🧠</span> 深度思考
            </button>
            <button
              type="button"
              className={`toggle ${webSearch ? 'on' : ''}`}
              onClick={() => props.onWebSearchChange(!webSearch)}
            >
              <span className="ico">🌐</span> 联网搜索
            </button>
          </div>

          <div className="composer-right">
            <select
              className="model-select"
              value={model}
              onChange={(e) => props.onModelChange(e.target.value)}
            >
              {models.map((m) => (
                <option key={m.id} value={m.id}>
                  {m.name}
                </option>
              ))}
            </select>

            {streaming ? (
              <button type="button" className="send stop" onClick={props.onStop} title="停止生成">
                ■
              </button>
            ) : (
              <button
                type="button"
                className="send"
                onClick={submit}
                disabled={!text.trim() || disabled}
                title="发送"
              >
                ↑
              </button>
            )}
          </div>
        </div>
      </div>
      <div className="composer-tip">内容由 AI 生成，请仔细甄别</div>
    </div>
  )
}
