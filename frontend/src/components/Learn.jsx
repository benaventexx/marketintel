export default function Learn() {
  const topics = [
    {
      title: 'Fear & Greed Index',
      content: 'Ranges 0–100. Extreme Fear (<25) often signals buying opportunities. Extreme Greed (>75) suggests the market may be overextended.',
    },
    {
      title: 'Dollar-Cost Averaging (DCA)',
      content: 'Investing fixed amounts at regular intervals regardless of price. Reduces impact of volatility and removes emotion from investing decisions.',
    },
    {
      title: 'Portfolio Diversification',
      content: 'Spreading investments across different assets reduces risk. Don\'t put all eggs in one basket — mix large caps, mid caps, and sectors.',
    },
    {
      title: 'Market Cap',
      content: 'Price × Circulating Supply. Large cap (>$10B) = established. Mid cap ($1B–$10B) = growth potential. Small cap (<$1B) = higher risk/reward.',
    },
    {
      title: 'Support & Resistance',
      content: 'Support: price level where buying is strong enough to prevent further decline. Resistance: where selling pressure prevents price from rising.',
    },
  ]

  return (
    <div className="space-y-4">
      <h2 className="font-bold text-gray-100">Learn</h2>
      {topics.map((t, i) => (
        <div key={i} className="card">
          <h3 className="font-medium text-accent-green mb-2">{t.title}</h3>
          <p className="text-gray-400 text-sm leading-relaxed">{t.content}</p>
        </div>
      ))}
    </div>
  )
}
