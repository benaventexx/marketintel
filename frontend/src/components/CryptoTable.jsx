import { useEffect, useState } from 'react'
import client from '../api/client'
import { RefreshCw } from 'lucide-react'

function fmt(n, decimals = 2) {
  if (!n) return '$0'
  if (n >= 1e9) return `$${(n / 1e9).toFixed(1)}B`
  if (n >= 1e6) return `$${(n / 1e6).toFixed(1)}M`
  return `$${n.toLocaleString('en-US', { maximumFractionDigits: decimals })}`
}

function Change({ val }) {
  if (val == null) return <span className="text-gray-500">—</span>
  return <span className={val >= 0 ? 'positive' : 'negative'}>{val >= 0 ? '+' : ''}{val.toFixed(2)}%</span>
}

export default function CryptoTable() {
  const [coins, setCoins] = useState([])
  const [loading, setLoading] = useState(true)

  const load = async () => {
    try {
      const { data } = await client.get('/market/top')
      setCoins(data)
    } catch {}
    setLoading(false)
  }

  useEffect(() => { load(); const id = setInterval(load, 60000); return () => clearInterval(id) }, [])

  return (
    <div className="card">
      <div className="flex items-center justify-between mb-4">
        <h2 className="font-bold text-gray-100">Top Crypto</h2>
        <button onClick={load} className="text-gray-400 hover:text-accent-green transition-colors">
          <RefreshCw className={`w-4 h-4 ${loading ? 'animate-spin' : ''}`} />
        </button>
      </div>
      <div className="overflow-x-auto">
        <table className="w-full text-sm">
          <thead>
            <tr className="text-gray-500 text-left border-b border-dark-600">
              <th className="pb-2 font-medium">#</th>
              <th className="pb-2 font-medium">Name</th>
              <th className="pb-2 font-medium text-right">Price</th>
              <th className="pb-2 font-medium text-right">24h</th>
              <th className="pb-2 font-medium text-right">7d</th>
              <th className="pb-2 font-medium text-right">Market Cap</th>
            </tr>
          </thead>
          <tbody>
            {coins.map((coin) => (
              <tr key={coin.id} className="border-b border-dark-700 hover:bg-dark-700/50 transition-colors">
                <td className="py-2 text-gray-500">{coin.rank}</td>
                <td className="py-2">
                  <div className="flex items-center gap-2">
                    {coin.image && <img src={coin.image} alt={coin.symbol} className="w-5 h-5 rounded-full" />}
                    <div>
                      <div className="font-medium text-gray-100">{coin.name}</div>
                      <div className="text-xs text-gray-500">{coin.symbol}</div>
                    </div>
                  </div>
                </td>
                <td className="py-2 text-right font-mono">{fmt(coin.price, coin.price < 1 ? 4 : 2)}</td>
                <td className="py-2 text-right"><Change val={coin.change_24h} /></td>
                <td className="py-2 text-right"><Change val={coin.change_7d} /></td>
                <td className="py-2 text-right text-gray-400">{fmt(coin.market_cap)}</td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </div>
  )
}
