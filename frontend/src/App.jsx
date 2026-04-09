import { useState, useRef, useEffect, useCallback } from 'react'
import './App.css'

// Agent backend URL — override via VITE_API_URL env var for production
const API_BASE = import.meta.env.VITE_API_URL || 'http://localhost:8000'

// Unique session ID per browser tab
const SESSION_ID = `session_${crypto.randomUUID().slice(0, 8)}`

// ── Suggestion chips shown in the welcome message ──────────────────────────
const SUGGESTIONS = [
  "What's the weather in Tokyo right now?",
  "Give me a 7-day forecast for London",
  "Is it raining in New York?",
  "What should I wear in Paris today?",
]

// ── Single chat message bubble ──────────────────────────────────────────────
function Message({ role, content, timestamp }) {
  return (
    <div className={`message ${role}`}>
      <div className="avatar">{role === 'user' ? '🧑' : '🌤'}</div>
      <div className="bubble-wrap">
        <div className="bubble">
          <p className="content">{content}</p>
        </div>
        <span className="ts">{timestamp}</span>
      </div>
    </div>
  )
}

// ── Animated "assistant is thinking" indicator ──────────────────────────────
function TypingIndicator() {
  return (
    <div className="message assistant">
      <div className="avatar">🌤</div>
      <div className="bubble-wrap">
        <div className="bubble typing">
          <span /><span /><span />
        </div>
      </div>
    </div>
  )
}

// ── Main application ────────────────────────────────────────────────────────
export default function App() {
  const [messages, setMessages] = useState([
    {
      role: 'assistant',
      content:
        'Hi! I\'m your AI weather assistant powered by real-time data.\n' +
        'Ask me about current conditions or a multi-day forecast for any city in the world.',
      timestamp: now(),
    },
  ])
  const [input, setInput]     = useState('')
  const [loading, setLoading] = useState(false)
  const [status, setStatus]   = useState('idle') // 'idle' | 'ok' | 'error'
  const bottomRef             = useRef(null)
  const textareaRef           = useRef(null)

  // Auto-scroll to latest message
  useEffect(() => {
    bottomRef.current?.scrollIntoView({ behavior: 'smooth' })
  }, [messages, loading])

  // Auto-grow textarea
  useEffect(() => {
    const el = textareaRef.current
    if (!el) return
    el.style.height = 'auto'
    el.style.height = `${Math.min(el.scrollHeight, 150)}px`
  }, [input])

  // Ping the backend on mount so we can show a status indicator
  useEffect(() => {
    fetch(`${API_BASE}/health`)
      .then(r => r.ok ? setStatus('ok') : setStatus('error'))
      .catch(() => setStatus('error'))
  }, [])

  const sendMessage = useCallback(async (text) => {
    text = text?.trim() || input.trim()
    if (!text || loading) return

    setMessages(prev => [
      ...prev,
      { role: 'user', content: text, timestamp: now() },
    ])
    setInput('')
    setLoading(true)

    try {
      const res = await fetch(`${API_BASE}/chat`, {
        method:  'POST',
        headers: { 'Content-Type': 'application/json' },
        body:    JSON.stringify({ message: text, session_id: SESSION_ID }),
      })

      if (!res.ok) {
        const err = await res.json().catch(() => ({ detail: res.statusText }))
        throw new Error(err.detail || 'Server error')
      }

      const data = await res.json()
      setMessages(prev => [
        ...prev,
        { role: 'assistant', content: data.response, timestamp: now() },
      ])
      setStatus('ok')
    } catch (err) {
      setStatus('error')
      setMessages(prev => [
        ...prev,
        {
          role:      'assistant',
          content:   `Sorry, I ran into an error: ${err.message}\n\nMake sure the agent backend is running on ${API_BASE}.`,
          timestamp: now(),
        },
      ])
    } finally {
      setLoading(false)
    }
  }, [input, loading])

  const handleKeyDown = (e) => {
    if (e.key === 'Enter' && !e.shiftKey) {
      e.preventDefault()
      sendMessage()
    }
  }

  const clearChat = async () => {
    await fetch(`${API_BASE}/chat/${SESSION_ID}`, { method: 'DELETE' }).catch(() => {})
    setMessages([
      {
        role:      'assistant',
        content:   'Conversation cleared. Ask me anything about the weather!',
        timestamp: now(),
      },
    ])
  }

  return (
    <div className="app">
      {/* ── Header ─────────────────────────────────────────────────────── */}
      <header className="header">
        <div className="header-left">
          <span className="logo">🌤</span>
          <div>
            <h1>Weather AI</h1>
            <p className="subtitle">LangChain · MCP · Open-Meteo</p>
          </div>
        </div>
        <div className="header-right">
          <span className={`status-dot ${status}`} title={`Backend: ${status}`} />
          <button className="btn-ghost" onClick={clearChat} disabled={loading}>
            Clear
          </button>
        </div>
      </header>

      {/* ── Messages ───────────────────────────────────────────────────── */}
      <main className="chat-area">
        <div className="messages">
          {messages.map((m, i) => (
            <Message key={i} {...m} />
          ))}

          {/* Suggestion chips — only shown before user sends anything */}
          {messages.length === 1 && !loading && (
            <div className="suggestions">
              {SUGGESTIONS.map(s => (
                <button
                  key={s}
                  className="chip"
                  onClick={() => sendMessage(s)}
                >
                  {s}
                </button>
              ))}
            </div>
          )}

          {loading && <TypingIndicator />}
          <div ref={bottomRef} />
        </div>
      </main>

      {/* ── Input ──────────────────────────────────────────────────────── */}
      <footer className="input-area">
        <div className="input-row">
          <textarea
            ref={textareaRef}
            className="input-box"
            value={input}
            onChange={e => setInput(e.target.value)}
            onKeyDown={handleKeyDown}
            placeholder="Ask about weather anywhere in the world…"
            rows={1}
            disabled={loading}
          />
          <button
            className="send-btn"
            onClick={() => sendMessage()}
            disabled={loading || !input.trim()}
            title="Send message (Enter)"
          >
            {loading ? '⏳' : '➤'}
          </button>
        </div>
        <p className="hint">Enter to send &nbsp;·&nbsp; Shift+Enter for new line</p>
      </footer>
    </div>
  )
}

function now() {
  return new Date().toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' })
}
