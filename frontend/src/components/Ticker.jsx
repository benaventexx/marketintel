import { useEffect, useState } from 'react'
import client from '../api/client'

export default function Ticker() {
  const [coins, setCoins] = useState([])

  useEffect(() => {
    const load = async () => {
      try {
        const { data } = await client.get('/market/top')
        setCoins(data.slice(0, 10))
      } catch {}
    }
    load()
    const id = setInterval(load, 60000)
    return () => clearInterval(id)
  }, [])

  if (!coins.length) return null

  const items = [...coins, ...coins]

  return (
    <div className="bg-dark-800 border border-dark-600 rounded-xl mb-6 overflow-hidden">
      <div className="flex animate-[scroll_40s_linear_infinite] w-max">
        {items.map((coin, i) => {
          const up = coin.change_24h >= 0
          return (
            <div key={i} className="flex items-center gap-2 px-5 py-2 border-r border-dark-600 whitespace-nowrap text-sm">
              <span className="font-bold text-gray-200">{coin.symbol}</span>
              <span className="text-gray-300">${coin.price?.toLocaleString('en-US', { maximumFractionDigits: 2 })}</span>
              <span className={up ? 'positive' : 'negative'}>{up ? '▲' : '▼'} {Math.abs(coin.change_24h).toFixed(2)}%</span>
            </div>
          )
        })}
      </div>
      <style>{`
        @keyframes scroll {
          0% { transform: translateX(0); }
          100% { transform: translateX(-50%); }
        }
      `}</style>
    </div>
  )
}
