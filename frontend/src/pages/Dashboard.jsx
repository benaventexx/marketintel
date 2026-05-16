import { useState } from 'react'
import Layout from '../components/Layout'
import Ticker from '../components/Ticker'
import Portfolio from '../components/Portfolio'
import Watchlist from '../components/Watchlist'
import CryptoTable from '../components/CryptoTable'
import Stocks from '../components/Stocks'
import News from '../components/News'
import Signals from '../components/Signals'
import AIAdvisor from '../components/AIAdvisor'
import TelegramConnect from '../components/TelegramConnect'
import PriceAlerts from '../components/PriceAlerts'

const TABS = [
  { id: 'market', label: 'Market' },
  { id: 'portfolio', label: 'Portfolio' },
  { id: 'watchlist', label: 'Watchlist' },
  { id: 'alerts', label: 'Alerts' },
  { id: 'ai', label: 'AI Advisor' },
  { id: 'settings', label: 'Settings' },
]

export default function Dashboard() {
  const [tab, setTab] = useState('market')

  return (
    <Layout>
      <Ticker />

      <nav className="flex gap-1 mb-6 border-b border-dark-600 pb-0">
        {TABS.map((t) => (
          <button
            key={t.id}
            onClick={() => setTab(t.id)}
            className={`px-4 py-2 text-sm font-medium transition-colors border-b-2 -mb-px ${
              tab === t.id
                ? 'border-accent-green text-accent-green'
                : 'border-transparent text-gray-400 hover:text-gray-200'
            }`}
          >
            {t.label}
          </button>
        ))}
      </nav>

      {tab === 'market' && (
        <div className="space-y-6">
          <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
            <div className="lg:col-span-2">
              <CryptoTable />
            </div>
            <div className="space-y-6">
              <Stocks />
              <Signals />
            </div>
          </div>
          <News />
        </div>
      )}

      {tab === 'portfolio' && <Portfolio />}
      {tab === 'watchlist' && <Watchlist />}
      {tab === 'alerts' && <PriceAlerts />}
      {tab === 'ai' && <AIAdvisor />}
      {tab === 'settings' && (
        <div className="max-w-lg">
          <TelegramConnect />
        </div>
      )}
    </Layout>
  )
}
