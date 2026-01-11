import { useState, useRef, useEffect } from 'react'
import axios from 'axios'
import './App.css'

const API_BASE = (import.meta.env.VITE_API_URL?.replace(/\/$/, '')) || ''
const apiUrl = (path) => `${API_BASE}${path}`

function App() {
  const [query, setQuery] = useState('')
  const [messages, setMessages] = useState([])
  const [loading, setLoading] = useState(false)
  const [stats, setStats] = useState(null)
  const [activeTab, setActiveTab] = useState('chat')
  const messagesEndRef = useRef(null)
  const inputRef = useRef(null)

  const scrollToBottom = () => {
    messagesEndRef.current?.scrollIntoView({ behavior: "smooth" })
  }

  useEffect(() => {
    scrollToBottom()
  }, [messages])

  useEffect(() => {
    // Load stats on mount with staggered animation
    setTimeout(() => {
      axios.get(apiUrl('/stats'))
        .then(res => setStats(res.data))
        .catch(err => console.error('Failed to load stats:', err))
    }, 300)
  }, [])

  const handleSubmit = async (e) => {
    e.preventDefault()
    if (!query.trim() || loading) return

    const userMessage = { type: 'user', content: query, timestamp: new Date() }
    setMessages(prev => [...prev, userMessage])
    setQuery('')
    setLoading(true)

    try {
      const response = await axios.post(apiUrl('/query'), {
        query: query,
        n_results: 15,
        model: 'gpt-4o-mini'
      })

      const assistantMessage = {
        type: 'assistant',
        content: response.data.answer,
        sources: response.data.sources,
        images: response.data.images || [],
        timestamp: new Date()
      }

      setMessages(prev => [...prev, assistantMessage])
    } catch (error) {
      const errorMessage = {
        type: 'error',
        content: error.response?.data?.detail || 'Failed to get response. Is the API server running?',
        timestamp: new Date()
      }
      setMessages(prev => [...prev, errorMessage])
    } finally {
      setLoading(false)
      inputRef.current?.focus()
    }
  }

  const handleExampleClick = (question) => {
    setQuery(question)
    inputRef.current?.focus()
  }

  const clearChat = () => {
    setMessages([])
  }

  const exampleQuestions = [
    { q: "How does the Heart Rate Service measure heart rate?", icon: "❤️" },
    { q: "What is GATT in the Core Specification?", icon: "📖" },
    { q: "Explain the Battery Service characteristics", icon: "🔋" },
    { q: "How does Bluetooth Mesh networking work?", icon: "🕸️" },
    { q: "What security features are in the Core Specification?", icon: "🔒" },
    { q: "Describe the Advanced Audio Distribution Profile", icon: "🎵" }
  ]

  return (
    <div className="app">
      <div className="scan-line"></div>
      <div className="grid-overlay"></div>
      
      <header className="header">
        <div className="header-content">
          <div className="brand">
            <div className="brand-icon">
              <svg viewBox="0 0 24 24" fill="currentColor">
                <path d="M12 2L17 7H14V17H17L12 22L7 17H10V7H7L12 2Z"/>
              </svg>
            </div>
            <div className="brand-text">
              <h1>BLUETOOTH/SPEC</h1>
              <span className="tagline">RAG QUERY SYSTEM v1.0</span>
            </div>
          </div>
          
          <div className="header-controls">
            {stats && (
              <div className="stats-panel">
                <div className="stat-item">
                  <span className="stat-label">INDEXED</span>
                  <span className="stat-value">{stats.total_chunks?.toLocaleString()}</span>
                </div>
                <div className="stat-item">
                  <span className="stat-label">STATUS</span>
                  <span className="stat-value online">ONLINE</span>
                </div>
              </div>
            )}
            {messages.length > 0 && (
              <button onClick={clearChat} className="clear-btn" title="Clear conversation">
                <span>⟲</span> RESET
              </button>
            )}
          </div>
        </div>
      </header>

      <main className="main">
        <div className="chat-container">
          <div className="messages">
            {messages.length === 0 ? (
              <div className="welcome">
                <div className="welcome-header">
                  <h2>QUERY INTERFACE</h2>
                  <p className="welcome-subtitle">
                    Access official Bluetooth SIG specifications through natural language processing.
                    Powered by GPT-4 + ChromaDB vector search.
                  </p>
                </div>
                
                <div className="examples-grid">
                  <div className="examples-label">QUICK START QUERIES:</div>
                  {exampleQuestions.map((item, i) => (
                    <button
                      key={i}
                      className="example-card"
                      onClick={() => handleExampleClick(item.q)}
                      style={{ animationDelay: `${i * 0.05}s` }}
                    >
                      <span className="example-icon">{item.icon}</span>
                      <span className="example-text">{item.q}</span>
                      <span className="example-arrow">→</span>
                    </button>
                  ))}
                </div>

                <div className="welcome-footer">
                  <div className="tech-specs">
                    <span>◆ 119 specifications indexed</span>
                    <span>◆ Vector embedding search</span>
                    <span>◆ Source attribution</span>
                  </div>
                </div>
              </div>
            ) : (
              <>
                {messages.map((msg, idx) => (
                  <div 
                    key={idx} 
                    className={`message ${msg.type}`}
                    style={{ animationDelay: `${idx * 0.02}s` }}
                  >
                    <div className="message-meta">
                      <span className="message-label">
                        {msg.type === 'user' ? 'QUERY' : msg.type === 'error' ? 'ERROR' : 'RESPONSE'}
                      </span>
                      <span className="message-time">
                        {msg.timestamp?.toLocaleTimeString('en-US', { 
                          hour: '2-digit', 
                          minute: '2-digit',
                          second: '2-digit',
                          hour12: false 
                        })}
                      </span>
                    </div>
                    <div className="message-content">
                      {msg.content}
                    </div>
                    {msg.sources && msg.sources.length > 0 && (
                      <details className="sources">
                        <summary>
                          <span className="sources-icon">◆</span>
                          SOURCE CITATIONS ({msg.sources.length})
                        </summary>
                        <div className="sources-list">
                          {msg.sources.map((source, i) => (
                            <div key={i} className="source-item">
                              <div className="source-header">
                                <div className="source-title">
                                  <span className="source-number">#{i + 1}</span>
                                  {source.html_url ? (
                                    <a 
                                      href={source.html_url} 
                                      target="_blank" 
                                      rel="noopener noreferrer"
                                      className="source-link"
                                    >
                                      <strong>{source.spec_name}</strong>
                                      <span className="external-icon">↗</span>
                                    </a>
                                  ) : (
                                    <strong>{source.spec_name}</strong>
                                  )}
                                </div>
                                <div className="source-meta">
                                  <span className="source-relevance">
                                    {((1 - source.distance) * 100).toFixed(0)}%
                                  </span>
                                </div>
                              </div>
                              {source.section && (
                                <div className="source-section">§ {source.section}</div>
                              )}
                              <div className="source-preview">{source.content}</div>
                            </div>
                          ))}
                        </div>
                      </details>
                    )}
                    {msg.images && msg.images.length > 0 && (
                      <details className="images">
                        <summary>
                          <span className="images-icon">🖼️</span>
                          DIAGRAMS & FIGURES ({msg.images.length})
                        </summary>
                        <div className="images-grid">
                          {msg.images.map((image, i) => (
                            <div key={i} className="image-item">
                              <div className="image-wrapper">
                                <img 
                                  src={image.url} 
                                  alt={image.alt || image.caption || 'Specification diagram'} 
                                  loading="lazy"
                                />
                              </div>
                              {(image.caption || image.alt) && (
                                <div className="image-caption">
                                  {image.figure_number && (
                                    <span className="figure-number">Figure {image.figure_number}: </span>
                                  )}
                                  {image.caption || image.alt}
                                </div>
                              )}
                              {image.spec_name && (
                                <div className="image-source">
                                  From: {image.spec_name}
                                  {image.section && ` - ${image.section}`}
                                </div>
                              )}
                            </div>
                          ))}
                        </div>
                      </details>
                    )}
                  </div>
                ))}
              </>
            )}

            {loading && (
              <div className="message assistant loading">
                <div className="message-meta">
                  <span className="message-label">PROCESSING</span>
                </div>
                <div className="message-content">
                  <div className="loading-indicator">
                    <div className="loading-bars">
                      <span></span>
                      <span></span>
                      <span></span>
                      <span></span>
                      <span></span>
                    </div>
                    <span className="loading-text">Searching vector database...</span>
                  </div>
                </div>
              </div>
            )}

            <div ref={messagesEndRef} />
          </div>

          <form onSubmit={handleSubmit} className="input-form">
            <div className="input-wrapper">
              <input
                ref={inputRef}
                type="text"
                value={query}
                onChange={(e) => setQuery(e.target.value)}
                placeholder="Enter query..."
                disabled={loading}
                className="input"
                autoFocus
              />
              <button 
                type="submit" 
                disabled={loading || !query.trim()} 
                className="submit-btn"
                title="Submit query"
              >
                <span className="submit-icon">▶</span>
              </button>
            </div>
            <div className="input-hint">
              Press <kbd>Enter</kbd> to submit · <kbd>Esc</kbd> to clear
            </div>
          </form>
        </div>
      </main>

      <footer className="footer">
        <span>BLUETOOTH RAG SYSTEM</span>
        <span>◆</span>
        <span>POWERED BY CHROMADB + OPENAI GPT-4</span>
        <span>◆</span>
        <span>2026</span>
      </footer>
    </div>
  )
}

export default App
