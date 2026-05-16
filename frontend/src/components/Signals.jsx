import { useEffect, useState } from 'react'
import client from '../api/client'

const ASSETS = ['BTC', 'ETH', 'SOL', 'BNB', 'AVAX']

export default function Signals() {
  const [signals, setSignals] = useState([])
  const [loading, setLoading] = useState(true)

  useEffect(() => {
    const load = async () => {
      try {
        const ids = ASSETS.map((s) => s.toLowerCase()).join(',')
        const { data } = await client.get(`/market/prices?ids=${ids}`)
        const results = []
        for (const asset of ASSETS) {
          const md = data[asset.toLowerCase()] || {}
          results.push({
            symbol: asset,
            price: md.price || 0,
            change24h: md.change_24h || 0,
            signal: md.change_24h > 2 ? 'buy' : md.change_24h < -2 ? 'sell' : 'hold',
          })
        }
        setSignals(results)
      } catch {}
      setLoading(false)
    }
    load()
    const id = setInterval(load, 120000)
    return () => clearInterval(id)
  }, [])

  const COLORS = { buy: 'text-accent-green', hold: 'text-accent-yellow', sell: 'text-accent-red' }
  const BG = { buy: 'bg-accent-green/10', hold: 'bg-accent-yellow/10', sell: 'bg-accent-red/10' }

  return (
    <div className="card">
      <h3 className="font-bold mb-3 text-gray-100">Quick Signals</h3>
      <div className="space-y-2">
        {signals.map((s) => (
          <div key={s.symbol} className="flex items-center justify-between text-sm">
            <div>
              <span className="font-bold text-gray-100">{s.symbol}</span>
              <span className="text-gray-500 ml-2">${s.price.toLocaleString('en-US', { maximumFractionDigits: 2 })}</span>
            </div>
            <div className="flex items-center gap-2">
              <span className={s.change24h >= 0 ? 'positive text-xs' : 'negative text-xs'}>{s.change24h >= 0 ? '+' : ''}{s.change24h.toFixed(1)}%</span>
              <span className={`text-xs font-bold px-2 py-0.5 rounded ${COLORS[s.signal]} ${BG[s.signal]}`}>
                {s.signal.toUpperCase()}
              </span>
            </div>
          </div>
        ))}
      </div>
    </div>
  )
}
