import { useState } from 'react'
import ChatPage from './pages/ChatPage'
import LoginPage from './pages/LoginPage'
import { tokenStore } from './api/client'

export default function App() {
  const [user, setUser] = useState<string | null>(() =>
    tokenStore.get() ? tokenStore.user() || '用户' : null,
  )

  if (!user) return <LoginPage onSuccess={(u) => setUser(u)} />
  return <ChatPage username={user} onLogout={() => setUser(null)} />
}
