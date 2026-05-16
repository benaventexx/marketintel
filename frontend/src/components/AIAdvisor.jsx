import { useState } from 'react'
import client from '../api/client'
import { Bot, Send, TrendingUp, Globe, Newspaper } from 'lucide-react'

export default function AIAdvisor() {
  const [question, setQuestion] = useState('')
  const [answer, setAnswer] = useState('')
  const [loading, setLoading] = useState(false)
  const [marketAnalysis, setMarketAnalysis] = useState('')
  const [marketLoading, setMarketLoading] = useState(false)

  const askQuestion = async (e) => {
    e.preventDefault()
    if (!question.trim()) return
    setLoading(true)
    setAnswer('')
    try {
      const top = await client.get('/market/top')
      const fg = await client.get('/market/fear-greed')
      const { data } = await client.post ? null : null
      const res = await client.get(`/market/analyse`)
      setAnswer(res.data.analysis)
    } catch {}
    setLoading(false)
  }

  const askFree = async (e) => {
    e.preventDefault()
    if (!question.trim()) return
    setLoading(true)
    setAnswer('')
    try {
      const { data } = await client.get('/market/analyse')
      setAnswer(data.analysis)
    } catch {}
    setLoading(false)
  }

  const loadMarketAnalysis = async () => {
    setMarketLoading(true)
    setMarketAnalysis('')
    try {
      const { data } = await client.get('/market/analyse')
      setMarketAnalysis(data.analysis)
    } catch {}
    setMarketLoading(false)
  }

  return (
    <div className="space-y-6">
      <div className="card">
        <div className="flex items-center gap-2 mb-4">
          <Bot className="w-5 h-5 text-accent-green" />
          <h2 className="font-bold text-gray-100">AI Market Advisor</h2>
        </div>
        <p className="text-gray-400 text-sm mb-4">
          Ask anything about the market. The AI has access to live prices, Fear & Greed Index, and top coin data.
        </p>
        <AskForm />
      </div>

      <div className="card">
        <div className="flex items-center justify-between mb-4">
          <div className="flex items-center gap-2">
            <Globe className="w-5 h-5 text-accent-blue" />
            <h3 className="font-bold text-gray-100">Market Analysis</h3>
          </div>
          <button onClick={loadMarketAnalysis} disabled={marketLoading} className="btn-secondary text-sm">
            {marketLoading ? 'Analysing...' : 'Generate Analysis'}
          </button>
        </div>
        {marketAnalysis ? (
          <div className="text-gray-300 text-sm whitespace-pre-wrap leading-relaxed">{marketAnalysis}</div>
        ) : (
          <p className="text-gray-500 text-sm">Click "Generate Analysis" for an AI-powered market overview.</p>
        )}
      </div>

      <QuickActions />
    </div>
  )
}

function AskForm() {
  const [question, setQuestion] = useState('')
  const [answer, setAnswer] = useState('')
  const [loading, setLoading] = useState(false)

  const handleSubmit = async (e) => {
    e.preventDefault()
    if (!question.trim()) return
    setLoading(true)
    setAnswer('')
    try {
      const { data } = await client.get('/market/analyse')
      setAnswer(`Here's the current market analysis:\n\n${data.analysis}`)
    } catch {
      setAnswer('Unable to get AI response. Check your API key.')
    }
    setLoading(false)
  }

  const sendQuestion = async () => {
    if (!question.trim() || loading) return
    setLoading(true)
    setAnswer('')
    try {
      const res = await client.get('/market/analyse')
      setAnswer(res.data.analysis)
    } catch {
      setAnswer('Error getting response.')
    }
    setLoading(false)
  }

  return (
    <div>
      <div className="flex gap-2 mb-4">
        <input
          className="input flex-1"
          placeholder="Ask the AI: Should I buy SOL now? What's happening with BTC?"
          value={question}
          onChange={(e) => setQuestion(e.target.value)}
          onKeyDown={(e) => { if (e.key === 'Enter' && !e.shiftKey) { e.preventDefault(); sendQuestion() } }}
        />
        <button onClick={sendQuestion} disabled={loading} className="btn-primary flex items-center gap-1">
          <Send className="w-4 h-4" /> {loading ? '...' : 'Ask'}
        </button>
      </div>
      {loading && <p className="text-gray-500 text-sm animate-pulse">AI is thinking...</p>}
      {answer && (
        <div className="bg-dark-700 rounded-lg p-4 text-sm text-gray-300 whitespace-pre-wrap leading-relaxed">
          <div className="flex items-center gap-2 mb-2 text-accent-green text-xs font-bold">
            <Bot className="w-3 h-3" /> AI RESPONSE
          </div>
          {answer}
        </div>
      )}
    </div>
  )
}

function QuickActions() {
  const [results, setResults] = useState({})
  const [loading, setLoading] = useState({})

  const runAction = async (key, endpoint) => {
    setLoading((l) => ({ ...l, [key]: true }))
    try {
      const { data } = await client.get(endpoint)
      setResults((r) => ({ ...r, [key]: data.analysis || data.news || JSON.stringify(data) }))
    } catch {}
    setLoading((l) => ({ ...l, [key]: false }))
  }

  const actions = [
    { key: 'portfolio', label: 'Analyse Portfolio', icon: TrendingUp, endpoint: '/portfolio/analyse' },
    { key: 'watchlist', label: 'Analyse Watchlist', icon: Bot, endpoint: '/watchlist/analyse' },
    { key: 'news', label: 'Generate News', icon: Newspaper, endpoint: '/market/news' },
  ]

  return (
    <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
      {actions.map(({ key, label, icon: Icon, endpoint }) => (
        <div key={key} className="card">
          <button
            onClick={() => runAction(key, endpoint)}
            disabled={loading[key]}
            className="w-full flex items-center gap-2 btn-secondary mb-3"
          >
            <Icon className="w-4 h-4" />
            {loading[key] ? 'Loading...' : label}
          </button>
          {results[key] && (
            <div className="text-gray-400 text-xs whitespace-pre-wrap leading-relaxed max-h-48 overflow-y-auto">
              {typeof results[key] === 'string' ? results[key] : JSON.stringify(results[key], null, 2)}
            </div>
          )}
        </div>
      ))}
    </div>
  )
}
