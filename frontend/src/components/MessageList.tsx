import { useEffect, useRef } from 'react'
import MessageItem from './MessageItem'
import type { ChatMessage } from '../api/types'

export default function MessageList({ messages }: { messages: ChatMessage[] }) {
  const endRef = useRef<HTMLDivElement>(null)
  const lastText = messages[messages.length - 1]?.content?.length ?? 0
  const lastReasoning = messages[messages.length - 1]?.reasoning?.length ?? 0

  useEffect(() => {
    endRef.current?.scrollIntoView({ behavior: 'smooth', block: 'end' })
  }, [messages.length, lastText, lastReasoning])

  return (
    <div className="msg-list">
      {messages.map((m) => (
        <MessageItem key={m.id} msg={m} />
      ))}
      <div ref={endRef} />
    </div>
  )
}
