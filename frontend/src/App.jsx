import { useState, useRef, useEffect } from 'react'
import axios from 'axios'
import './App.css'

const API_URL = 'http://localhost:8000'

function App() {
  const [query, setQuery] = useState('')
  const [messages, setMessages] = useState([])
  const [loading, setLoading] = useState(false)
  const [stats, setStats] = useState(null)
  const messagesEndRef = useRef(null)

  const scrollToBottom = () => {
    messagesEndRef.current?.scrollIntoView({ behavior: "smooth" })
  }

  useEffect(() => {
    scrollToBottom()
  }, [messages])

  useEffect(() => {
    // Load stats on mount
    axios.get(`${API_URL}/stats`)
      .then(res => setStats(res.data))
      .catch(err => console.error('Failed to load stats:', err))
  }, [])

  const handleSubmit = async (e) => {
    e.preventDefault()
    if (!query.trim() || loading) return

    const userMessage = { type: 'user', content: query }
    setMessages(prev => [...prev, userMessage])
    setQuery('')
    setLoading(true)

    try {
      const response = await axios.post(`${API_URL}/query`, {
        query: query,
        n_results: 15,
        model: 'gpt-4o-mini'
      })

      const assistantMessage = {
        type: 'assistant',
        content: response.data.answer,
        sources: response.data.sources
      }

      setMessages(prev => [...prev, assistantMessage])
    } catch (error) {
      const errorMessage = {
        type: 'error',
        content: error.response?.data?.detail || 'Failed to get response. Is the API server running?'
      }
      setMessages(prev => [...prev, errorMessage])
    } finally {
      setLoading(false)
    }
  }

  const exampleQuestions = [
    "How does Bluetooth pairing work?",
    "What are the security features in Bluetooth?",
    "Explain the Audio/Video Remote Control Profile",
    "What is the maximum data rate for Bluetooth?"
  ]

  return (
    <div className="app">
      <header className="header">
        <h1>🔵 Bluetooth Specification RAG</h1>
        {stats && (
          <div className="stats">
            <span>{stats.total_chunks?.toLocaleString()} chunks indexed</span>
          </div>
        )}
      </header>

      <main className="main">
        <div className="chat-container">
          <div className="messages">
            {messages.length === 0 && (
              <div className="welcome">
                <h2>Ask about Bluetooth specifications</h2>
                <p>Try one of these questions:</p>
                <div className="examples">
                  {exampleQuestions.map((q, i) => (
                    <button
                      key={i}
                      className="example-btn"
                      onClick={() => setQuery(q)}
                    >
                      {q}
                    </button>
                  ))}
                </div>
              </div>
            )}

            {messages.map((msg, idx) => (
              <div key={idx} className={`message ${msg.type}`}>
                <div className="message-content">
                  {msg.content}
                </div>
                {msg.sources && (
                  <details className="sources">
                    <summary>📚 Sources ({msg.sources.length})</summary>
                    <div className="sources-list">
                      {msg.sources.map((source, i) => (
                        <div key={i} className="source-item">
                          <div className="source-header">
                            <strong>{source.spec_name}</strong>
                            <span className="source-page">Page {source.page_number}</span>
                          </div>
                          {source.section && (
                            <div className="source-section">{source.section}</div>
                          )}
                          <div className="source-preview">{source.content}</div>
                          <div className="source-distance">
                            Relevance: {(1 - source.distance).toFixed(3)}
                          </div>
                        </div>
                      ))}
                    </div>
                  </details>
                )}
              </div>
            ))}

            {loading && (
              <div className="message assistant loading">
                <div className="message-content">
                  <div className="typing-indicator">
                    <span></span>
                    <span></span>
                    <span></span>
                  </div>
                </div>
              </div>
            )}

            <div ref={messagesEndRef} />
          </div>

          <form onSubmit={handleSubmit} className="input-form">
            <input
              type="text"
              value={query}
              onChange={(e) => setQuery(e.target.value)}
              placeholder="Ask a question about Bluetooth specifications..."
              disabled={loading}
              className="input"
            />
            <button type="submit" disabled={loading || !query.trim()} className="submit-btn">
              {loading ? '⏳' : '📤'}
            </button>
          </form>
        </div>
      </main>
    </div>
  )
}

export default App
