import { useState, useRef, useEffect } from 'react';
import ReactMarkdown from 'react-markdown';
import { 
  Send, Database, Trash2, 
  Settings, CheckCircle2, Copy, Link as LinkIcon
} from 'lucide-react';
import './index.css';

function App() {
  const [messages, setMessages] = useState([
    { id: 1, role: 'bot', content: 'Hello! I am the UOG Documentation Assistant. How can I help you today?', sources: null }
  ]);
  const [input, setInput] = useState('');
  const [isTyping, setIsTyping] = useState(false);
  
  // Settings state
  const [chunkSize, setChunkSize] = useState(1000);
  const [overlap, setOverlap] = useState(200);
  const [topK, setTopK] = useState(3);
  const [selectedFiles, setSelectedFiles] = useState(null);
  
  // Status state
  const [connStatus, setConnStatus] = useState({ backend: 'checking', voyage: 'checking', qdrant: 'checking' });
  
  // Indexing summary state
  const [summary, setSummary] = useState(null);
  const [errorMsg, setErrorMsg] = useState(null);
  const [isIndexing, setIsIndexing] = useState(false);
  
  const messagesEndRef = useRef(null);
  const textareaRef = useRef(null);

  const scrollToBottom = () => {
    messagesEndRef.current?.scrollIntoView({ behavior: 'smooth' });
  };

  useEffect(() => {
    scrollToBottom();
  }, [messages, isTyping]);

  useEffect(() => {
    checkStatus();
  }, []);

  const checkStatus = () => {
    fetch('/api/status')
      .then(res => res.json())
      .then(data => {
        setConnStatus({
          backend: data.backend || 'error',
          voyage: data.voyage || 'error',
          qdrant: data.qdrant || 'error'
        });
        if (data.qdrant === 'connected' && data.total_chunks > 0) {
          setSummary(prev => ({
            ...prev,
            total_chunks: data.total_chunks,
            collection: data.collection
          }));
        }
      })
      .catch(err => {
        console.error("Could not fetch status:", err);
        setConnStatus({ backend: 'error', voyage: 'error', qdrant: 'error' });
      });
  };

  const handleInput = (e) => {
    setInput(e.target.value);
    e.target.style.height = 'auto';
    e.target.style.height = `${Math.min(e.target.scrollHeight, 200)}px`;
  };

  const handleFileChange = (e) => {
    setSelectedFiles(e.target.files);
  };

  const handleIndex = async () => {
    setIsIndexing(true);
    setErrorMsg(null);
    setSummary(null);
    
    const formData = new FormData();
    formData.append('chunk_size', chunkSize);
    formData.append('overlap', overlap);
    
    if (selectedFiles) {
      for (let i = 0; i < selectedFiles.length; i++) {
        formData.append('files', selectedFiles[i]);
      }
    }

    try {
      const res = await fetch('/api/index', {
        method: 'POST',
        body: formData,
      });
      const data = await res.json();
      
      if (data.status === 'success') {
        setSummary({
          total_docs: data.total_documents,
          total_chunks: data.total_chunks,
          indexing_time: data.indexing_time,
          chunk_size: data.chunk_size,
          overlap: data.overlap,
          model: data.model,
          collection: "uog_rag_docs"
        });
        setSelectedFiles(null);
        checkStatus(); // Refresh status
      } else {
        setErrorMsg(data.message || 'Unknown error occurred during indexing.');
      }
    } catch (err) {
      console.error(err);
      setErrorMsg('Failed to reach backend server. Ensure it is running.');
    } finally {
      setIsIndexing(false);
    }
  };

  const handleClear = async () => {
    try {
      const res = await fetch('/api/clear', { method: 'POST' });
      const data = await res.json();
      if (data.status === 'success') {
        setSummary(null);
        setMessages([{ id: Date.now(), role: 'bot', content: 'Knowledge base cleared.', sources: null }]);
        checkStatus();
      } else {
        setErrorMsg(data.message);
      }
    } catch (err) {
      console.error(err);
      setErrorMsg('Failed to clear knowledge base.');
    }
  };

  const copyToClipboard = (text) => {
    navigator.clipboard.writeText(text);
  };

  const handleSend = async () => {
    if (!input.trim()) return;

    const userMsg = input.trim();
    setInput('');
    if (textareaRef.current) {
      textareaRef.current.style.height = 'auto';
    }

    const newMessageId = Date.now();
    setMessages(prev => [...prev, { id: newMessageId, role: 'user', content: userMsg }]);
    setIsTyping(true);

    const botMessageId = Date.now() + 1;
    setMessages(prev => [...prev, { id: botMessageId, role: 'bot', content: '', sources: null }]);

    try {
      const res = await fetch('/api/chat/stream', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ question: userMsg, k: topK })
      });

      if (!res.ok) throw new Error('Network response was not ok');

      const reader = res.body.getReader();
      const decoder = new TextDecoder('utf-8');

      while (true) {
        const { value, done } = await reader.read();
        if (done) break;
        
        const chunk = decoder.decode(value, { stream: true });
        const lines = chunk.split('\n').filter(line => line.trim() !== '');
        
        for (const line of lines) {
          try {
            const data = JSON.parse(line);
            if (data.type === 'token') {
              setMessages(prev => prev.map(msg => 
                msg.id === botMessageId ? { ...msg, content: msg.content + data.content } : msg
              ));
            } else if (data.type === 'sources') {
              setMessages(prev => prev.map(msg => 
                msg.id === botMessageId ? { ...msg, sources: data.sources } : msg
              ));
            }
          } catch (e) {
            console.error('Error parsing JSON chunk', e, line);
          }
        }
      }
    } catch (err) {
      console.error(err);
      setMessages(prev => prev.map(msg => 
        msg.id === botMessageId ? { ...msg, content: 'Sorry, an error occurred while processing your request.' } : msg
      ));
    } finally {
      setIsTyping(false);
    }
  };

  const handleKeyDown = (e) => {
    if (e.key === 'Enter' && !e.shiftKey) {
      e.preventDefault();
      handleSend();
    }
  };

  return (
    <div className="app-container">
      {/* Sidebar / Configuration Panel */}
      <aside className="sidebar glass-panel">
        <h2><Settings size={20} style={{ display: 'inline', marginRight: '8px', verticalAlign: 'text-bottom' }}/> Configuration</h2>
        
        <div className="config-group">
          <label>Upload Documents (.md, .txt, .pdf)</label>
          <input type="file" multiple accept=".md,.txt,.pdf" onChange={handleFileChange} />
        </div>

        <div className="config-group">
          <label>Chunk Size</label>
          <input type="number" value={chunkSize} onChange={(e) => setChunkSize(Number(e.target.value))} />
        </div>

        <div className="config-group">
          <label>Chunk Overlap</label>
          <input type="number" value={overlap} onChange={(e) => setOverlap(Number(e.target.value))} />
        </div>

        <div className="config-group">
          <label>Top-k Retrieval</label>
          <input type="number" value={topK} onChange={(e) => setTopK(Number(e.target.value))} />
        </div>

        <div style={{ display: 'flex', gap: '10px', marginTop: '10px' }}>
          <button className="btn btn-primary" style={{ flex: 1 }} onClick={handleIndex} disabled={isIndexing}>
            {isIndexing ? 'Indexing...' : <><Database size={18} /> Index Docs</>}
          </button>
          <button className="btn btn-danger" onClick={handleClear} title="Clear Knowledge Base">
            <Trash2 size={18} />
          </button>
        </div>

        {errorMsg && (
          <div className="error-msg">
            <strong>❌ Error:</strong> {errorMsg}
          </div>
        )}

        {summary && summary.total_docs !== undefined && (
          <div className="summary-panel">
            <div><span>Docs Indexed:</span> <span className="val">{summary.total_docs}</span></div>
            <div><span>Chunks:</span> <span className="val">{summary.total_chunks}</span></div>
            <div><span>Model:</span> <span className="val">{summary.model}</span></div>
            <div><span>Top-K:</span> <span className="val">{topK}</span></div>
            <div><span>Chunk Size:</span> <span className="val">{summary.chunk_size}</span></div>
            <div><span>Overlap:</span> <span className="val">{summary.overlap}</span></div>
            <div><span>Collection:</span> <span className="val">{summary.collection}</span></div>
            <div><span>Time:</span> <span className="val">{summary.indexing_time}s</span></div>
          </div>
        )}

        <div className="connection-status">
          <div className="connection-item">
            <span>Backend Status</span>
            <div className="status-indicator">
              {connStatus.backend === 'connected' ? '🟢 Online' : '🔴 Disconnected'}
            </div>
          </div>
          <div className="connection-item">
            <span>Voyage AI</span>
            <div className="status-indicator">
              {connStatus.voyage === 'connected' ? '🟢 Connected' : '🔴 Disconnected'}
            </div>
          </div>
          <div className="connection-item">
            <span>Qdrant</span>
            <div className="status-indicator">
              {connStatus.qdrant === 'connected' ? '🟢 Connected' : '🔴 Disconnected'}
            </div>
          </div>
        </div>
      </aside>

      {/* Main Chat Area */}
      <main className="chat-container">
        <header className="app-header glass-panel">
          <h1 className="app-title">UOG AI Chatbot</h1>
          <span className="app-subtitle">AI Documentation Assistant powered by RAG</span>
        </header>

        <div className="messages-area">
          {messages.map((msg) => (
            <div key={msg.id} className={`message-wrapper ${msg.role}`}>
              <div className="message">
                {msg.role === 'bot' && msg.content === '' && isTyping ? (
                  <div className="typing-indicator">
                    <div className="typing-dot"></div>
                    <div className="typing-dot"></div>
                    <div className="typing-dot"></div>
                  </div>
                ) : (
                  <ReactMarkdown>{msg.content}</ReactMarkdown>
                )}
                
                {/* Sources Display */}
                {msg.role === 'bot' && msg.sources && msg.sources.length > 0 && (
                  <div className="sources-list">
                    {msg.sources.map((src, i) => (
                      <div key={i} className="source-badge">
                        <CheckCircle2 size={12} color="#4ade80" style={{ flexShrink: 0 }} />
                        <span>
                          {src.filename} (Chunk {src.chunk_number})
                          {src.url && (
                            <>
                              {' • '}
                              <a href={src.url} target="_blank" rel="noopener noreferrer" className="source-url">
                                <LinkIcon size={10} style={{ display: 'inline', marginRight: '2px' }}/>
                                {src.url}
                              </a>
                            </>
                          )}
                        </span>
                      </div>
                    ))}
                  </div>
                )}
              </div>
              
              {msg.role === 'bot' && msg.content && (
                <div className="message-actions">
                  <button className="action-btn" onClick={() => copyToClipboard(msg.content)} title="Copy Response">
                    <Copy size={16} />
                  </button>
                </div>
              )}
            </div>
          ))}
          <div ref={messagesEndRef} />
        </div>

        <div className="input-area">
          <div className="input-box">
            <textarea
              ref={textareaRef}
              value={input}
              onChange={handleInput}
              onKeyDown={handleKeyDown}
              placeholder="Ask a question about the documents..."
              rows={1}
            />
            <button 
              className="send-btn" 
              onClick={handleSend}
              disabled={!input.trim() || isTyping}
            >
              <Send size={18} />
            </button>
          </div>
        </div>
      </main>
    </div>
  );
}

export default App;
