import { useEffect, useState } from 'react'
import client from '../api/client'
import { RefreshCw } from 'lucide-react'

const SENTIMENT_CONFIG = {
  bullish: { label: 'Bullish', cls: 'text-accent-green bg-accent-green/10' },
  bearish: { label: 'Bearish', cls: 'text-accent-red bg-accent-red/10' },
  neutral: { label: 'Neutral', cls: 'text-accent-yellow bg-accent-yellow/10' },
}

export default function News() {
  const [news, setNews] = useState([])
  const [loading, setLoading] = useState(false)

  const load = async () => {
    setLoading(true)
    try {
      const { data } = await client.get('/market/news')
      setNews(data.news || [])
    } catch {}
    setLoading(false)
  }

  useEffect(() => { load() }, [])

  return (
    <div className="card">
      <div className="flex items-center justify-between mb-4">
        <h2 className="font-bold text-gray-100">Market News</h2>
        <button onClick={load} className="text-gray-400 hover:text-accent-green transition-colors">
          <RefreshCw className={`w-4 h-4 ${loading ? 'animate-spin' : ''}`} />
        </button>
      </div>
      {loading && !news.length ? (
        <p className="text-gray-500 text-sm text-center py-4">Generating news...</p>
      ) : (
        <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-4">
          {news.map((item, i) => {
            const s = SENTIMENT_CONFIG[item.sentiment] || SENTIMENT_CONFIG.neutral
            return (
              <div key={i} className="bg-dark-700 rounded-lg p-4">
                <div className="flex items-start justify-between gap-2 mb-2">
                  <h4 className="font-medium text-gray-100 text-sm leading-snug">{item.title}</h4>
                  <span className={`text-xs px-2 py-0.5 rounded font-medium whitespace-nowrap ${s.cls}`}>{s.label}</span>
                </div>
                <p className="text-gray-400 text-xs leading-relaxed mb-2">{item.summary}</p>
                <div className="flex items-center justify-between text-xs text-gray-600">
                  <span>{item.source}</span>
                  <span>{item.time}</span>
                </div>
              </div>
            )
          })}
        </div>
      )}
    </div>
  )
}
