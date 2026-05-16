import { useEffect, useState } from 'react'
import client from '../api/client'

export default function Stocks() {
  const [data, setData] = useState({})
  const [fg, setFg] = useState(null)

  useEffect(() => {
    const load = async () => {
      try {
        const [idxRes, fgRes] = await Promise.all([
          client.get('/market/indices'),
          client.get('/market/fear-greed'),
        ])
        setData(idxRes.data)
        setFg(fgRes.data)
      } catch {}
    }
    load()
    const id = setInterval(load, 60000)
    return () => clearInterval(id)
  }, [])

  const fgColor = fg
    ? fg.value >= 60 ? 'text-accent-green' : fg.value >= 40 ? 'text-accent-yellow' : 'text-accent-red'
    : 'text-gray-400'

  return (
    <div className="card">
      <h3 className="font-bold mb-3 text-gray-100">Indices & Macro</h3>
      <div className="space-y-2">
        {Object.entries(data).map(([key, val]) => (
          <div key={key} className="flex items-center justify-between text-sm">
            <span className="text-gray-400">{val.name}</span>
            <div className="text-right">
              <div className="font-mono text-gray-100">{val.price.toLocaleString()}</div>
              <div className={val.change >= 0 ? 'positive text-xs' : 'negative text-xs'}>{val.change >= 0 ? '+' : ''}{val.change.toFixed(2)}%</div>
            </div>
          </div>
        ))}
        {fg && (
          <div className="border-t border-dark-600 pt-2 mt-2 flex items-center justify-between text-sm">
            <span className="text-gray-400">Fear & Greed</span>
            <div className="text-right">
              <div className={`font-bold ${fgColor}`}>{fg.value}/100</div>
              <div className="text-xs text-gray-500">{fg.classification}</div>
            </div>
          </div>
        )}
      </div>
    </div>
  )
}
