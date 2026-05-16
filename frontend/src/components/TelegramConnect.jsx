import { useState } from 'react'
import client from '../api/client'
import useAuthStore from '../store/auth'
import { MessageCircle, Copy, Check, Unlink } from 'lucide-react'

export default function TelegramConnect() {
  const { user, refreshUser } = useAuthStore()
  const [token, setToken] = useState('')
  const [copied, setCopied] = useState(false)
  const [loading, setLoading] = useState(false)
  const botUsername = import.meta.env.VITE_BOT_USERNAME || 'YourMarketIntelBot'

  const generateToken = async () => {
    setLoading(true)
    try {
      const { data } = await client.post('/auth/telegram-token')
      setToken(data.token)
    } catch {}
    setLoading(false)
  }

  const copyCommand = async () => {
    await navigator.clipboard.writeText(`/connect ${token}`)
    setCopied(true)
    setTimeout(() => setCopied(false), 2000)
  }

  const disconnect = async () => {
    if (!confirm('Disconnect Telegram?')) return
    await client.delete('/auth/telegram')
    setToken('')
    await refreshUser()
  }

  return (
    <div className="card">
      <div className="flex items-center gap-2 mb-4">
        <MessageCircle className="w-5 h-5 text-accent-blue" />
        <h2 className="font-bold text-gray-100">Telegram Bot</h2>
      </div>

      {user?.telegram_chat_id ? (
        <div>
          <div className="flex items-center gap-3 bg-accent-green/10 border border-accent-green/30 rounded-lg px-4 py-3 mb-4">
            <div className="w-2 h-2 rounded-full bg-accent-green" />
            <div>
              <div className="text-sm font-medium text-accent-green">Connected</div>
              {user.telegram_username && (
                <div className="text-xs text-gray-400">@{user.telegram_username}</div>
              )}
            </div>
          </div>
          <p className="text-gray-400 text-sm mb-4">
            Your account is linked. You'll receive price alerts and can control everything via the bot.
          </p>
          <button onClick={disconnect} className="btn-danger flex items-center gap-2 text-sm">
            <Unlink className="w-4 h-4" /> Disconnect Telegram
          </button>
        </div>
      ) : (
        <div>
          <p className="text-gray-400 text-sm mb-4">
            Link your Telegram account to receive price alerts and control your portfolio from anywhere.
          </p>
          <div className="space-y-4">
            <div className="bg-dark-700 rounded-lg p-4 text-sm">
              <div className="font-medium text-gray-200 mb-2">How to connect:</div>
              <ol className="text-gray-400 space-y-1 list-decimal list-inside">
                <li>Open Telegram and search for <span className="text-accent-green">@{botUsername}</span></li>
                <li>Click "Generate Token" below</li>
                <li>Copy and send the /connect command to the bot</li>
              </ol>
            </div>

            <button onClick={generateToken} disabled={loading} className="btn-primary w-full">
              {loading ? 'Generating...' : 'Generate Token'}
            </button>

            {token && (
              <div className="bg-dark-700 rounded-lg p-4">
                <div className="text-xs text-gray-500 mb-2">Send this command to the bot:</div>
                <div className="flex items-center gap-2">
                  <code className="flex-1 bg-dark-900 rounded px-3 py-2 text-accent-green font-mono text-sm">
                    /connect {token}
                  </code>
                  <button onClick={copyCommand} className="text-gray-400 hover:text-accent-green transition-colors">
                    {copied ? <Check className="w-4 h-4 text-accent-green" /> : <Copy className="w-4 h-4" />}
                  </button>
                </div>
                <p className="text-xs text-gray-600 mt-2">Token expires after use. Generate a new one if needed.</p>
              </div>
            )}
          </div>
        </div>
      )}
    </div>
  )
}
