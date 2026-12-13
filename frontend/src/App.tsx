import { useEffect, useRef, useState, type FormEvent, type ReactNode } from 'react'
import { api, type AskResponse, type Citation, type Contract } from './api'
import './App.css'

type Turn = { id: number; question: string; response?: AskResponse; error?: string }

const SUGGESTIONS = [
  'What is the liability cap in each contract?',
  'How much notice is required to terminate for convenience?',
  'Which contracts are governed by Delaware law?',
  'What happens if the supplier delivers late?',
  'What is the parental leave policy?',
]

function renderAnswer(text: string, citations: Citation[], onCite: (c: Citation) => void): ReactNode[] {
  const byRef = new Map(citations.map((c) => [c.ref, c]))
  return text.split(/(\[C\d+\])/g).map((part, i) => {
    const m = part.match(/^\[(C\d+)\]$/)
    const cite = m && byRef.get(m[1])
    if (cite) {
      return (
        <button key={i} className="cite" onClick={() => onCite(cite)} title={`${cite.contract_title} §${cite.clause_num}`}>
          {cite.ref}
        </button>
      )
    }
    // Minimal markdown: "- " bullets and **bold**.
    const text = part.replace(/^\s*[-*]\s+/gm, '• ')
    return (
      <span key={i}>
        {text.split(/(\*\*[^*]+\*\*)/g).map((seg, j) =>
          seg.startsWith('**') && seg.endsWith('**') ? <strong key={j}>{seg.slice(2, -2)}</strong> : seg,
        )}
      </span>
    )
  })
}

function Timing({ t }: { t: Record<string, number> }) {
  const lookup = t.lookup_ms ?? 0
  return (
    <span className={`badge ${lookup <= 3000 ? 'ok' : 'warn'}`} title={JSON.stringify(t, null, 1)}>
      lookup {lookup} ms{t.llm_ms !== undefined ? ` · LLM ${t.llm_ms} ms` : ''} · total {t.total_ms} ms
    </span>
  )
}

export default function App() {
  const [contracts, setContracts] = useState<Contract[]>([])
  const [selected, setSelected] = useState<string[]>([])
  const [turns, setTurns] = useState<Turn[]>([])
  const [question, setQuestion] = useState('')
  const [busy, setBusy] = useState(false)
  const [uploading, setUploading] = useState(false)
  const [active, setActive] = useState<Citation | null>(null)
  const [health, setHealth] = useState<Record<string, string | boolean> | null>(null)
  const [notice, setNotice] = useState<string | null>(null)
  const endRef = useRef<HTMLDivElement>(null)
  const fileRef = useRef<HTMLInputElement>(null)

  const loadContracts = () => api.contracts().then(setContracts).catch((e) => setNotice(String(e.message ?? e)))

  useEffect(() => {
    loadContracts()
    api.health().then(setHealth).catch(() => setNotice('Backend not reachable on :8000'))
  }, [])
  useEffect(() => {
    endRef.current?.scrollIntoView({ behavior: 'smooth' })
  }, [turns])

  async function submit(q: string, e?: FormEvent) {
    e?.preventDefault()
    const text = q.trim()
    if (!text || busy) return
    const id = Date.now()
    setTurns((t) => [...t, { id, question: text }])
    setQuestion('')
    setBusy(true)
    try {
      const response = await api.ask(text, selected)
      setTurns((t) => t.map((x) => (x.id === id ? { ...x, response } : x)))
      if (response.citations[0]) setActive(response.citations[0])
    } catch (err) {
      setTurns((t) => t.map((x) => (x.id === id ? { ...x, error: (err as Error).message } : x)))
    } finally {
      setBusy(false)
    }
  }

  async function onUpload(file: File) {
    setUploading(true)
    setNotice(null)
    try {
      const r = await api.upload(file)
      setNotice(`Ingested “${r.title}” — ${r.clauses} clauses indexed.`)
      await loadContracts()
    } catch (err) {
      setNotice(`Upload failed: ${(err as Error).message}`)
    } finally {
      setUploading(false)
      if (fileRef.current) fileRef.current.value = ''
    }
  }

  const toggle = (id: string) => setSelected((s) => (s.includes(id) ? s.filter((x) => x !== id) : [...s, id]))

  return (
    <div className="layout">
      <aside className="sidebar">
        <h1>Clause Intelligence</h1>
        <p className="muted small">Hybrid RAG over your contract portfolio</p>
        <div className="section-head">
          <span>Contracts ({contracts.length})</span>
          {selected.length > 0 && (
            <button className="link" onClick={() => setSelected([])}>
              clear filter
            </button>
          )}
        </div>
        <p className="muted small">{selected.length ? `Searching ${selected.length} selected` : 'Searching all contracts'}</p>
        <ul className="contracts">
          {contracts.map((c) => (
            <li key={c.id} className={selected.includes(c.id) ? 'on' : ''}>
              <label>
                <input type="checkbox" checked={selected.includes(c.id)} onChange={() => toggle(c.id)} />
                <span>
                  <strong>{c.title}</strong>
                  <span className="muted small block">{c.parties || c.filename}</span>
                  <span className="muted small block">
                    {c.effective_date} · {c.clauses} clauses
                  </span>
                </span>
              </label>
            </li>
          ))}
        </ul>
        <input ref={fileRef} type="file" accept="application/pdf" hidden onChange={(e) => e.target.files?.[0] && onUpload(e.target.files[0])} />
        <button className="secondary" disabled={uploading} onClick={() => fileRef.current?.click()}>
          {uploading ? 'Ingesting…' : 'Upload contract PDF'}
        </button>
        {notice && <p className="notice small">{notice}</p>}
        {health && (
          <p className="muted tiny stack">
            LLM: {String(health.llm_model)}
            <br />
            Embeddings: {String(health.embedding_model)} ({String(health.embedding_backend)})
            <br />
            Reranker: {String(health.reranker_model)}
          </p>
        )}
      </aside>

      <main className="chat">
        <div className="messages">
          {turns.length === 0 && (
            <div className="empty">
              <h2>Ask about terms or clauses</h2>
              <p className="muted">Answers come only from contract text, with clause-level citations.</p>
              <div className="suggestions">
                {SUGGESTIONS.map((s) => (
                  <button key={s} onClick={() => submit(s)}>
                    {s}
                  </button>
                ))}
              </div>
            </div>
          )}
          {turns.map((t) => (
            <div key={t.id} className="turn">
              <div className="q">{t.question}</div>
              {!t.response && !t.error && <div className="a pending">Retrieving clauses…</div>}
              {t.error && <div className="a error">Error: {t.error}</div>}
              {t.response && (
                <div className={`a ${t.response.status}`}>
                  {t.response.status === 'answered' ? (
                    <div className="answer">{renderAnswer(t.response.answer!, t.response.citations, setActive)}</div>
                  ) : (
                    <div className="answer">
                      <strong>Insufficient context.</strong> {t.response.reason}
                    </div>
                  )}
                  <div className="meta">
                    <span className={`badge conf-${t.response.confidence.level}`}>
                      confidence: {t.response.confidence.level}
                      {t.response.confidence.level !== 'none' && ` (${t.response.confidence.score})`}
                    </span>
                    <Timing t={t.response.timings} />
                  </div>
                  {t.response.citations.length > 0 && (
                    <div className="sources">
                      {t.response.citations.map((c) => (
                        <button key={c.ref} className={`source ${active?.clause_id === c.clause_id ? 'on' : ''}`} onClick={() => setActive(c)}>
                          <b>{c.ref}</b> {c.contract_title} · §{c.clause_num} {c.heading.split(' - ').pop()}
                        </button>
                      ))}
                    </div>
                  )}
                  <details className="retrieved">
                    <summary>Retrieval trace ({t.response.retrieved.length} candidates)</summary>
                    <table>
                      <thead>
                        <tr>
                          <th>Contract</th>
                          <th>Clause</th>
                          <th>Dense</th>
                          <th>BM25</th>
                          <th>Rerank</th>
                        </tr>
                      </thead>
                      <tbody>
                        {t.response.retrieved.map((r) => (
                          <tr key={r.clause_id}>
                            <td>{r.contract_id}</td>
                            <td>
                              §{r.clause_num} {r.heading}
                            </td>
                            <td>{r.dense_rank ?? '–'}</td>
                            <td>{r.sparse_rank ?? '–'}</td>
                            <td>{r.rerank_score.toFixed(2)}</td>
                          </tr>
                        ))}
                      </tbody>
                    </table>
                  </details>
                </div>
              )}
            </div>
          ))}
          <div ref={endRef} />
        </div>
        <form className="composer" onSubmit={(e) => submit(question, e)}>
          <input value={question} onChange={(e) => setQuestion(e.target.value)} placeholder="e.g. Compare the governing law across all contracts" disabled={busy} />
          <button type="submit" disabled={busy || !question.trim()}>
            {busy ? '…' : 'Ask'}
          </button>
        </form>
      </main>

      <aside className="evidence">
        <h3>Evidence</h3>
        {active ? (
          <div className="clause">
            <div className="muted small">{active.contract_title}</div>
            <h4>
              §{active.clause_num} {active.heading}
            </h4>
            <blockquote>{active.text}</blockquote>
            <div className="muted small">
              Page {active.page} · relevance {Math.round(active.relevance * 100)}%
            </div>
            <a className="secondary btn" href={api.pdfUrl(active.contract_id, active.page)} target="_blank" rel="noreferrer">
              Open PDF at page {active.page}
            </a>
          </div>
        ) : (
          <p className="muted small">Click a citation to see the exact clause text.</p>
        )}
      </aside>
    </div>
  )
}
