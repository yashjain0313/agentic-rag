import { useEffect, useRef, useState } from 'react'
import Markdown from 'react-markdown'
import remarkGfm from 'remark-gfm'
import {
  ArrowUp, ArrowUpRight, BookOpen, Check, CircleAlert, CircleHelp, Copy,
  GitFork, History, Layers, LoaderCircle, Moon, Plus, RotateCcw, Square,
  Sun, Workflow, X,
} from 'lucide-react'
import './App.css'

const suggestions = [
  { icon: BookOpen, question: 'What is LangGraph and how does it work?' },
  { icon: Workflow, question: 'How do I build a multi-agent workflow?' },
  { icon: Layers, question: 'Explain checkpointing in LangGraph.' },
]

const historyKey = 'agentic-rag:history'
const endpoint = import.meta.env.VITE_API_URL || import.meta.env.VITE_ASK_URL || '/ask'

function readHistory() {
  try {
    const items = JSON.parse(sessionStorage.getItem(historyKey))
    return Array.isArray(items) ? items : []
  } catch {
    return []
  }
}

function Answer({ result, retry }) {
  const [copyStatus, setCopyStatus] = useState('Copy answer')

  async function copy() {
    try {
      await navigator.clipboard.writeText(result.answer)
      setCopyStatus('Copied')
    } catch {
      setCopyStatus('Copy unavailable. Select the text manually.')
    }
  }

  useEffect(() => {
    if (copyStatus === 'Copy answer') return
    const timer = setTimeout(() => setCopyStatus('Copy answer'), 2400)
    return () => clearTimeout(timer)
  }, [copyStatus])

  return (
    <article>
      <h1>{result.question}</h1>
      {result.error ? (
        <div className="error" role="alert">
          <CircleAlert /> {result.error}
          <button onClick={retry}><RotateCcw /> Try again</button>
        </div>
      ) : result.answer ? (
        <>
          <div className="answer-label"><img src="/rag.svg" alt="" /> Agentic RAG</div>
          <div className="markdown">
            <Markdown remarkPlugins={[remarkGfm]} skipHtml components={{
              img: () => null,
              a: props => <a href={props.href} target="_blank" rel="noopener noreferrer">{props.children}</a>,
            }}>{result.answer}</Markdown>
          </div>
          <button className="copy" onClick={copy}>
            {copyStatus === 'Copied' ? <Check /> : <Copy />} {copyStatus}
          </button>
        </>
      ) : (
        <div className="loading" role="status"><LoaderCircle /> Finding an answer…</div>
      )}
    </article>
  )
}

function App() {
  const [draft, setDraft] = useState('')
  const [result, setResult] = useState(null)
  const [history, setHistory] = useState(readHistory)
  const [dark, setDark] = useState(false)
  const historyDialog = useRef(null)
  const infoDialog = useRef(null)
  const input = useRef(null)
  const request = useRef(null)
  const pending = result && !result.answer && !result.error

  useEffect(() => {
    try {
      sessionStorage.setItem(historyKey, JSON.stringify(history))
    } catch {
      // Keep in-memory history available when browser storage is disabled.
    }
  }, [history])

  function show(item = null) {
    request.current?.abort()
    request.current = null
    historyDialog.current.close()
    setResult(item)
    setDraft('')
    window.scrollTo(0, 0)
    if (!item) input.current.focus()
  }

  async function ask(text) {
    const question = text.trim()
    if (!question || request.current) return
    const controller = new AbortController()
    request.current = controller
    setResult({ question })
    setDraft('')
    window.scrollTo(0, 0)
    try {
      const response = await fetch(endpoint, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ question }),
        signal: controller.signal,
      })
      if (!response.ok) throw new Error()
      const { answer } = await response.json()
      if (typeof answer !== 'string' || !answer.trim()) throw new Error()
      if (controller.signal.aborted) return
      const item = { question, answer }
      setResult(item)
      setHistory(previous => [item, ...previous.filter(entry => entry.question !== question)].slice(0, 20))
    } catch {
      if (!controller.signal.aborted) {
        setResult({ question, error: 'Couldn’t get an answer. Check that the API is running.' })
        setDraft(question)
      }
    } finally {
      if (request.current === controller) request.current = null
    }
  }

  return (
    <div className={dark ? 'app dark' : 'app'}>
      <header>
        <div className="brand"><img src="/rag.svg" alt="" /> Agentic RAG</div>
        <nav aria-label="Question tools">
          <button aria-label="History" onClick={() => historyDialog.current.showModal()}>
            <History /><span>History</span>
          </button>
          <button title={dark ? 'Use light mode' : 'Use dark mode'} onClick={() => setDark(!dark)}>
            {dark ? <Sun /> : <Moon />}
          </button>
          <button className="new" aria-label="New question" onClick={() => show()}>
            <Plus /><span>New question</span>
          </button>
        </nav>
      </header>

      <main className={result ? 'reading' : 'welcome'}>
        {result ? (
          <Answer key={result.question} result={result} retry={() => ask(result.question)} />
        ) : (
          <>
            <img className="landscape" src="/landscape.png" alt="" />
            <h1>What would you like to know?</h1>
            <p className="subtitle">Ask a question and explore answers from the knowledge base and the web.</p>
          </>
        )}

        <form onSubmit={event => { event.preventDefault(); ask(draft) }}>
          <textarea ref={input} rows="2" aria-label="Your question"
            placeholder={result ? 'Ask another question…' : 'Ask anything…'}
            value={draft} readOnly={!!pending}
            onChange={event => setDraft(event.target.value)}
            onKeyDown={event => {
              if (event.key === 'Enter' && !event.shiftKey && !event.nativeEvent.isComposing) {
                event.preventDefault()
                if (!pending) ask(draft)
              }
            }}
          />
          <div className="tools">
            <button type="button" className="routing" onClick={() => infoDialog.current.showModal()}>
              <GitFork /> Auto routing <CircleHelp />
            </button>
            {pending ? (
              <button className="send" type="button" aria-label="Stop waiting" onClick={event => {
                event.preventDefault()
                show()
                setDraft(result.question)
              }}><Square fill="currentColor" /></button>
            ) : (
              <button className="send" aria-label="Send question" disabled={!draft.trim()}><ArrowUp /></button>
            )}
          </div>
        </form>

        {!result && (
          <section aria-label="Suggested questions">
            {suggestions.map(({ icon: Icon, question }) => (
              <button key={question} onClick={() => ask(question)}>
                <span><Icon /><ArrowUpRight /></span>{question}
              </button>
            ))}
          </section>
        )}
      </main>

      <dialog ref={historyDialog} aria-labelledby="history-title">
        <div className="dialog-heading">
          <h2 id="history-title">Question history</h2>
          <button aria-label="Close history" onClick={() => historyDialog.current.close()}><X /></button>
        </div>
        <p>{history.length ? 'Your last 20 questions in this tab.' : 'Answered questions will appear here for this tab.'}</p>
        {history.map(item => (
          <button className="entry" key={item.question} onClick={() => show(item)}>
            {item.question}<ArrowUpRight />
          </button>
        ))}
        {history.length > 0 && <button className="clear" onClick={() => setHistory([])}>Clear history</button>}
      </dialog>
      <dialog ref={infoDialog} aria-labelledby="info-title">
        <div className="dialog-heading">
          <h2 id="info-title">Auto routing</h2>
          <button aria-label="Close explanation" onClick={() => infoDialog.current.close()}><X /></button>
        </div>
        <p>Simple greetings get a direct reply. For factual questions, the assistant searches indexed LangGraph documentation first.</p>
        <p>If the documents don’t answer your question, the assistant sends the query to Tavily for web search. It can rewrite the query once and try both sources again.</p>
        <p>Each question is independent. Include any context you want the assistant to use.</p>
      </dialog>
    </div>
  )
}

export default App
