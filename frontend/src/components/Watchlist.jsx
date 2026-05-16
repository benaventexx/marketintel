import { useEffect, useState } from 'react'
import client from '../api/client'
import { Plus, Trash2, Bot } from 'lucide-react'

const SIGNAL_COLORS = { buy: 'positive', hold: 'text-accent-yellow', sell: 'negative' }

export default function Watchlist() {
  const [items, setItems] = useState([])
  const [symbol, setSymbol] = useState('')
  const [analysis, setAnalysis] = useState('')
  const [analysing, setAnalysing] = useState(false)
  const [loading, setLoading] = useState(true)

  const load = async () => {
    try {
      const { data } = await client.get('/watchlist')
      setItems(data)
    } catch {}
    setLoading(false)
  }

  useEffect(() => { load() }, [])

  const handleAdd = async (e) => {
    e.preventDefault()
    try {
      await client.post('/watchlist', { symbol: symbol.toUpperCase() })
      setSymbol('')
      load()
    } catch (err) {
      alert(err.response?.data?.detail || 'Error')
    }
  }

  const handleRemove = async (sym) => {
    await client.delete(`/watchlist/${sym}`)
    load()
  }

  const handleAnalyse = async () => {
    setAnalysing(true)
    setAnalysis('')
    try {
      const { data } = await client.get('/watchlist/analyse')
      setAnalysis(data.analysis)
    } catch {}
    setAnalysing(false)
  }

  if (loading) return <div className="text-gray-400">Loading...</div>

  return (
    <div className="space-y-6">
      <div className="card">
        <div className="flex items-center justify-between mb-4">
          <h2 className="font-bold text-gray-100">Watchlist</h2>
          <button onClick={handleAnalyse} disabled={analysing || !items.length} className="btn-secondary flex items-center gap-1 text-sm">
            <Bot className="w-4 h-4" /> {analysing ? 'Analysing...' : 'AI Analyse All'}
          </button>
        </div>

        <form onSubmit={handleAdd} className="flex gap-2 mb-4">
          <input className="input flex-1" placeholder="Add symbol (e.g. SOL)" value={symbol} onChange={(e) => setSymbol(e.target.value)} required />
          <button type="submit" className="btn-primary flex items-center gap-1">
            <Plus className="w-4 h-4" /> Add
          </button>
        </form>

        {!items.length ? (
          <p className="text-gray-500 text-sm text-center py-8">Watchlist is empty. Add a symbol to track it.</p>
        ) : (
          <div className="grid grid-cols-1 md:grid-cols-2 gap-3">
            {items.map((item) => (
              <div key={item.id} className="bg-dark-700 rounded-lg p-4 flex items-start justify-between">
                <div>
                  <div className="font-bold text-gray-100 mb-1">{item.symbol}</div>
                  <div className="text-lg font-mono">${item.price?.toLocaleString('en-US', { maximumFractionDigits: 4 })}</div>
                  <div className={`text-sm ${item.change_24h >= 0 ? 'positive' : 'negative'}`}>
                    {item.change_24h >= 0 ? '+' : ''}{item.change_24h?.toFixed(2)}% 24h
                  </div>
                  <div className="mt-2">
                    <span className={`text-xs font-bold uppercase ${SIGNAL_COLORS[item.signal] || 'text-gray-400'}`}>
                      ● {item.signal || 'hold'}
                    </span>
                    {item.reason && <p className="text-xs text-gray-500 mt-1">{item.reason}</p>}
                  </div>
                </div>
                <button onClick={() => handleRemove(item.symbol)} className="text-gray-600 hover:text-accent-red transition-colors">
                  <Trash2 className="w-4 h-4" />
                </button>
              </div>
            ))}
          </div>
        )}
      </div>

      {analysis && (
        <div className="card border-accent-green/30">
          <h3 className="font-bold text-accent-green mb-3 flex items-center gap-2">
            <Bot className="w-4 h-4" /> AI Watchlist Analysis
          </h3>
          <div className="text-gray-300 text-sm whitespace-pre-wrap leading-relaxed">{analysis}</div>
        </div>
      )}
    </div>
  )
}
