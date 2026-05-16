import { useEffect, useState } from 'react'
import client from '../api/client'
import { Plus, Trash2, Bot, TrendingUp, TrendingDown } from 'lucide-react'

export default function Portfolio() {
  const [positions, setPositions] = useState([])
  const [summary, setSummary] = useState(null)
  const [analysis, setAnalysis] = useState('')
  const [analysing, setAnalysing] = useState(false)
  const [showAdd, setShowAdd] = useState(false)
  const [form, setForm] = useState({ symbol: '', quantity: '', avg_price: '' })
  const [loading, setLoading] = useState(true)

  const load = async () => {
    try {
      const [posRes, sumRes] = await Promise.all([
        client.get('/portfolio'),
        client.get('/portfolio/summary'),
      ])
      setPositions(posRes.data)
      setSummary(sumRes.data)
    } catch {}
    setLoading(false)
  }

  useEffect(() => { load() }, [])

  const handleAdd = async (e) => {
    e.preventDefault()
    try {
      await client.post('/portfolio', {
        symbol: form.symbol.toUpperCase(),
        quantity: parseFloat(form.quantity),
        avg_price: parseFloat(form.avg_price),
      })
      setForm({ symbol: '', quantity: '', avg_price: '' })
      setShowAdd(false)
      load()
    } catch (err) {
      alert(err.response?.data?.detail || 'Error adding position')
    }
  }

  const handleDelete = async (id) => {
    if (!confirm('Remove this position?')) return
    await client.delete(`/portfolio/${id}`)
    load()
  }

  const handleAnalyse = async () => {
    setAnalysing(true)
    setAnalysis('')
    try {
      const { data } = await client.get('/portfolio/analyse')
      setAnalysis(data.analysis)
    } catch {}
    setAnalysing(false)
  }

  if (loading) return <div className="text-gray-400">Loading portfolio...</div>

  return (
    <div className="space-y-6">
      {summary && summary.total_value > 0 && (
        <div className="grid grid-cols-2 md:grid-cols-4 gap-4">
          <StatCard label="Total Value" value={`$${summary.total_value.toLocaleString('en-US', { maximumFractionDigits: 2 })}`} />
          <StatCard
            label="Total P&L"
            value={`${summary.total_pnl >= 0 ? '+' : ''}$${summary.total_pnl.toFixed(2)}`}
            sub={`${summary.total_pnl_pct >= 0 ? '+' : ''}${summary.total_pnl_pct.toFixed(2)}%`}
            positive={summary.total_pnl >= 0}
          />
          {summary.best && <StatCard label="Best" value={summary.best.symbol} sub={`+${summary.best.pnl_pct.toFixed(1)}%`} positive={true} />}
          {summary.worst && <StatCard label="Worst" value={summary.worst.symbol} sub={`${summary.worst.pnl_pct.toFixed(1)}%`} positive={summary.worst.pnl_pct >= 0} />}
        </div>
      )}

      <div className="card">
        <div className="flex items-center justify-between mb-4">
          <h2 className="font-bold text-gray-100">Positions</h2>
          <div className="flex gap-2">
            <button onClick={handleAnalyse} disabled={analysing || !positions.length} className="btn-secondary flex items-center gap-1 text-sm">
              <Bot className="w-4 h-4" /> {analysing ? 'Analysing...' : 'AI Analyse'}
            </button>
            <button onClick={() => setShowAdd(!showAdd)} className="btn-primary flex items-center gap-1 text-sm">
              <Plus className="w-4 h-4" /> Add
            </button>
          </div>
        </div>

        {showAdd && (
          <form onSubmit={handleAdd} className="bg-dark-700 rounded-lg p-4 mb-4 grid grid-cols-3 gap-3">
            <input className="input" placeholder="Symbol (BTC)" value={form.symbol} onChange={(e) => setForm({ ...form, symbol: e.target.value })} required />
            <input className="input" placeholder="Quantity" type="number" step="any" value={form.quantity} onChange={(e) => setForm({ ...form, quantity: e.target.value })} required />
            <input className="input" placeholder="Avg Price ($)" type="number" step="any" value={form.avg_price} onChange={(e) => setForm({ ...form, avg_price: e.target.value })} required />
            <button type="submit" className="btn-primary col-span-2">Add Position</button>
            <button type="button" onClick={() => setShowAdd(false)} className="btn-secondary">Cancel</button>
          </form>
        )}

        {!positions.length ? (
          <p className="text-gray-500 text-sm text-center py-8">No positions yet. Add your first holding.</p>
        ) : (
          <div className="overflow-x-auto">
            <table className="w-full text-sm">
              <thead>
                <tr className="text-gray-500 border-b border-dark-600 text-left">
                  <th className="pb-2">Asset</th>
                  <th className="pb-2 text-right">Qty</th>
                  <th className="pb-2 text-right">Avg Price</th>
                  <th className="pb-2 text-right">Current</th>
                  <th className="pb-2 text-right">Value</th>
                  <th className="pb-2 text-right">P&L</th>
                  <th className="pb-2"></th>
                </tr>
              </thead>
              <tbody>
                {positions.map((p) => (
                  <tr key={p.id} className="border-b border-dark-700">
                    <td className="py-3 font-bold text-gray-100">{p.symbol}</td>
                    <td className="py-3 text-right text-gray-300">{p.quantity}</td>
                    <td className="py-3 text-right text-gray-400">${p.avg_price.toLocaleString()}</td>
                    <td className="py-3 text-right">${p.current_price.toLocaleString('en-US', { maximumFractionDigits: 2 })}</td>
                    <td className="py-3 text-right">${p.value.toFixed(2)}</td>
                    <td className={`py-3 text-right font-medium ${p.pnl_pct >= 0 ? 'positive' : 'negative'}`}>
                      {p.pnl_pct >= 0 ? <TrendingUp className="w-3 h-3 inline mr-1" /> : <TrendingDown className="w-3 h-3 inline mr-1" />}
                      {p.pnl_pct >= 0 ? '+' : ''}{p.pnl_pct.toFixed(2)}%
                    </td>
                    <td className="py-3 text-right">
                      <button onClick={() => handleDelete(p.id)} className="text-gray-600 hover:text-accent-red transition-colors">
                        <Trash2 className="w-4 h-4" />
                      </button>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </div>

      {analysis && (
        <div className="card border-accent-green/30">
          <h3 className="font-bold text-accent-green mb-3 flex items-center gap-2">
            <Bot className="w-4 h-4" /> AI Portfolio Analysis
          </h3>
          <div className="text-gray-300 text-sm whitespace-pre-wrap leading-relaxed">{analysis}</div>
        </div>
      )}
    </div>
  )
}

function StatCard({ label, value, sub, positive }) {
  return (
    <div className="card text-center">
      <div className="text-xs text-gray-500 mb-1">{label}</div>
      <div className={`font-bold text-lg ${positive !== undefined ? (positive ? 'positive' : 'negative') : 'text-gray-100'}`}>{value}</div>
      {sub && <div className={`text-xs ${positive ? 'positive' : 'negative'}`}>{sub}</div>}
    </div>
  )
}
