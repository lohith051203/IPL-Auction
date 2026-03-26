import React, { useMemo, useState } from 'react';

const API_BASE_URL = import.meta.env.VITE_API_BASE_URL || 'http://localhost:8000';
const GITHUB_URL = 'https://github.com/lohith';
const LINKEDIN_URL = 'https://www.linkedin.com/in/lohith';
const EMAIL_URL = 'mailto:lohith@example.com';

function formatCrores(value) {
  const crores = Number(value) / 10000000;
  if (!Number.isFinite(crores)) return '0 Crores';

  const normalized = Number.isInteger(crores) ? crores.toString() : crores.toFixed(2).replace(/\.0+$/, '').replace(/(\.\d*[1-9])0+$/, '$1');
  return `${normalized} Crores`;
}

export default function App() {
  const [question, setQuestion] = useState('');
  const [messages, setMessages] = useState([
    {
      role: 'assistant',
      text: 'Ask me anything about IPL auction purchases, teams, players, years, and amounts.',
      records: [],
    },
  ]);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState('');

  const canSend = useMemo(() => question.trim().length > 1 && !loading, [question, loading]);

  async function askQuestion(event) {
    event.preventDefault();
    if (!canSend) return;

    const text = question.trim();
    setQuestion('');
    setError('');
    setMessages((prev) => [...prev, { role: 'user', text, records: [] }]);
    setLoading(true);

    try {
      const response = await fetch(`${API_BASE_URL}/api/chat`, {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json',
        },
        body: JSON.stringify({ question: text }),
      });

      if (!response.ok) {
        const body = await response.json().catch(() => ({}));
        throw new Error(body.detail || 'Request failed');
      }

      const data = await response.json();
      setMessages((prev) => [
        ...prev,
        {
          role: 'assistant',
          text: data.answer,
          records: data.retrieved_records || [],
        },
      ]);
    } catch (err) {
      setError(err.message || 'Something went wrong while contacting the server.');
    } finally {
      setLoading(false);
    }
  }

  return (
    <div className="page-shell">
      <div className="ambient ambient-one" />
      <div className="ambient ambient-two" />

      <main className="app-card">
        <header className="app-header glass-panel">
          <p className="eyebrow">IPL AUCTION INTELLIGENCE</p>
          <h1>RAG Chat Assistant</h1>
          <p className="subtext">
            Retrieval-augmented answers from historical IPL auction records using FAISS + OpenRouter.
          </p>
        </header>

        <section className="chat-window glass-panel">
          {messages.map((msg, index) => (
            <article key={index} className={`message ${msg.role}`}>
              <p className="bubble">{msg.text}</p>

              {msg.role === 'assistant' && msg.records?.length > 0 ? (
                <div className="records-panel">
                  <p className="records-title">Retrieved Auction Records</p>
                  <div className="records-grid">
                    {msg.records.map((record, ridx) => (
                      <div key={ridx} className="record-card">
                        <p className="record-player">{record.player}</p>
                        <p>{record.team} ({record.year})</p>
                        <p>{record.role} | {record.player_origin}</p>
                        <p>{formatCrores(record.amount)}</p>
                        <p className="score">Similarity: {record.score.toFixed(3)}</p>
                      </div>
                    ))}
                  </div>
                </div>
              ) : null}
            </article>
          ))}

          {loading ? <p className="loading">Analyzing auction data...</p> : null}
        </section>

        <form className="composer glass-panel" onSubmit={askQuestion}>
          <input
            type="text"
            value={question}
            onChange={(event) => setQuestion(event.target.value)}
            placeholder="Example: Which team bought Aaron Finch in 2018 and for how much?"
          />
          <button type="submit" disabled={!canSend}>
            Ask
          </button>
        </form>

        {error ? <p className="error-banner">{error}</p> : null}

        <footer className="app-footer glass-panel">
          <p>Coded by Lohith</p>
          <div className="social-links">
            <a href={GITHUB_URL} target="_blank" rel="noreferrer" aria-label="GitHub">
              <svg viewBox="0 0 24 24" role="img" aria-hidden="true">
                <path d="M12 2C6.48 2 2 6.58 2 12.23c0 4.52 2.87 8.35 6.84 9.71.5.1.68-.22.68-.49 0-.24-.01-1.04-.01-1.88-2.78.62-3.37-1.21-3.37-1.21-.46-1.2-1.11-1.52-1.11-1.52-.91-.64.07-.63.07-.63 1 .07 1.53 1.05 1.53 1.05.89 1.57 2.33 1.12 2.9.85.09-.66.35-1.12.63-1.37-2.22-.26-4.56-1.14-4.56-5.06 0-1.12.39-2.03 1.03-2.75-.1-.26-.45-1.3.1-2.71 0 0 .84-.28 2.75 1.05A9.3 9.3 0 0 1 12 6.9c.85 0 1.7.12 2.5.35 1.9-1.33 2.75-1.05 2.75-1.05.54 1.41.2 2.45.1 2.71.64.72 1.03 1.63 1.03 2.75 0 3.93-2.34 4.8-4.57 5.06.36.32.68.94.68 1.9 0 1.37-.01 2.47-.01 2.8 0 .27.18.59.69.49A10.25 10.25 0 0 0 22 12.23C22 6.58 17.52 2 12 2Z" />
              </svg>
            </a>
            <a href={LINKEDIN_URL} target="_blank" rel="noreferrer" aria-label="LinkedIn">
              <svg viewBox="0 0 24 24" role="img" aria-hidden="true">
                <path d="M6.94 8.5a2.12 2.12 0 1 1 0-4.24 2.12 2.12 0 0 1 0 4.24ZM5.12 9.94h3.65V20.5H5.12V9.94Zm5.73 0h3.5v1.44h.05c.49-.93 1.68-1.9 3.46-1.9 3.7 0 4.38 2.5 4.38 5.75v5.27h-3.65v-4.67c0-1.12-.02-2.56-1.52-2.56-1.52 0-1.76 1.22-1.76 2.48v4.75h-3.65V9.94Z" />
              </svg>
            </a>
            <a href={EMAIL_URL} aria-label="Email">
              <svg viewBox="0 0 24 24" role="img" aria-hidden="true">
                <path d="M3 6.5A2.5 2.5 0 0 1 5.5 4h13A2.5 2.5 0 0 1 21 6.5v11a2.5 2.5 0 0 1-2.5 2.5h-13A2.5 2.5 0 0 1 3 17.5v-11Zm2.1.5L12 12.1 18.9 7H5.1Zm13.4 11a.5.5 0 0 0 .5-.5V8l-6.7 4.95a.5.5 0 0 1-.6 0L5 8v9.5c0 .28.22.5.5.5h13Z" />
              </svg>
            </a>
          </div>
        </footer>
      </main>
    </div>
  );
}
