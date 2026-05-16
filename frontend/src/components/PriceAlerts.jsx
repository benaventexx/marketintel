import { useEffect, useState } from 'react'
import client from '../api/client'
import { Bell, BellOff, Plus, Trash2 } from 'lucide-react'

export default function PriceAlerts() {
  const [alerts, setAlerts] = useState([])
  const [form, setForm] = useState({ symbol: '', direction: 'above', target_price: '' })
  const [loading, setLoading] = useState(true)

  const load = async () => {
    try {
      const { data } = await client.get('/alerts')
      setAlerts(data)
    } catch {}
    setLoading(false)
  }

  useEffect(() => { load() }, [])

  const handleAdd = async (e) => {
    e.preventDefault()
    try {
      await client.post('/alerts', {
        symbol: form.symbol.toUpperCase(),
        direction: form.direction,
        target_price: parseFloat(form.target_price),
      })
      setForm({ symbol: '', direction: 'above', target_price: '' })
      load()
    } catch (err) {
      alert(err.response?.data?.detail || 'Error creating alert')
    }
  }

  const handleDelete = async (id) => {
    await client.delete(`/alerts/${id}`)
    load()
  }

  const active = alerts.filter((a) => !a.triggered)
  const triggered = alerts.filter((a) => a.triggered)

  return (
    <div className="space-y-6">
      <div className="card">
        <div className="flex items-center gap-2 mb-4">
          <Bell className="w-5 h-5 text-accent-green" />
          <h2 className="font-bold text-gray-100">Price Alerts</h2>
        </div>

        <form onSubmit={handleAdd} className="grid grid-cols-4 gap-3 mb-6">
          <input className="input" placeholder="Symbol (BTC)" value={form.symbol} onChange={(e) => setForm({ ...form, symbol: e.target.value })} required />
          <select className="input" value={form.direction} onChange={(e) => setForm({ ...form, direction: e.target.value })}>
            <option value="above">Above</option>
            <option value="below">Below</option>
          </select>
          <input className="input" type="number" step="any" placeholder="Target Price ($)" value={form.target_price} onChange={(e) => setForm({ ...form, target_price: e.target.value })} required />
          <button type="submit" className="btn-primary flex items-center gap-1 justify-center">
            <Plus className="w-4 h-4" /> Add Alert
          </button>
        </form>

        <h3 className="text-sm font-medium text-gray-400 mb-3">Active Alerts ({active.length})</h3>
        {!active.length ? (
          <p className="text-gray-600 text-sm">No active alerts. Create one above.</p>
        ) : (
          <div className="space-y-2">
            {active.map((a) => (
              <div key={a.id} className="flex items-center justify-between bg-dark-700 rounded-lg px-4 py-3">
                <div className="flex items-center gap-3">
                  <Bell className="w-4 h-4 text-accent-green" />
                  <div>
                    <span className="font-bold text-gray-100">{a.symbol}</span>
                    <span className="text-gray-400 ml-2 text-sm">{a.direction} ${a.target_price.toLocaleString()}</span>
                  </div>
                </div>
                <button onClick={() => handleDelete(a.id)} className="text-gray-600 hover:text-accent-red transition-colors">
                  <Trash2 className="w-4 h-4" />
                </button>
              </div>
            ))}
          </div>
        )}

        {triggered.length > 0 && (
          <div className="mt-6">
            <h3 className="text-sm font-medium text-gray-500 mb-3 flex items-center gap-2">
              <BellOff className="w-4 h-4" /> Triggered ({triggered.length})
            </h3>
            <div className="space-y-2">
              {triggered.map((a) => (
                <div key={a.id} className="flex items-center justify-between bg-dark-800 rounded-lg px-4 py-3 opacity-50">
                  <div>
                    <span className="font-medium text-gray-300">{a.symbol}</span>
                    <span className="text-gray-500 ml-2 text-sm">{a.direction} ${a.target_price.toLocaleString()}</span>
                    <span className="text-xs text-accent-green ml-2">✓ Triggered</span>
                  </div>
                  <button onClick={() => handleDelete(a.id)} className="text-gray-700 hover:text-accent-red transition-colors">
                    <Trash2 className="w-4 h-4" />
                  </button>
                </div>
              ))}
            </div>
          </div>
        )}
      </div>

      <div className="card bg-dark-700/50 border-dark-500">
        <p className="text-xs text-gray-500 leading-relaxed">
          Alerts are checked every minute. When triggered, you receive a Telegram notification (if connected) and the alert is marked as triggered.
          Connect your Telegram in Settings for instant notifications.
        </p>
      </div>
    </div>
  )
}
