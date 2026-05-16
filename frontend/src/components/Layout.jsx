import { TrendingUp, LogOut, User } from 'lucide-react'
import useAuthStore from '../store/auth'
import { useNavigate } from 'react-router-dom'

export default function Layout({ children }) {
  const { user, logout } = useAuthStore()
  const navigate = useNavigate()

  const handleLogout = () => {
    logout()
    navigate('/login')
  }

  return (
    <div className="min-h-screen bg-dark-900">
      <header className="bg-dark-800 border-b border-dark-600 px-6 py-3 flex items-center justify-between sticky top-0 z-50">
        <div className="flex items-center gap-2">
          <TrendingUp className="w-5 h-5 text-accent-green" />
          <span className="font-bold text-accent-green tracking-wider">MARKETINTEL</span>
          <span className="w-2 h-2 rounded-full bg-accent-green live-dot ml-1" title="Live" />
        </div>
        <div className="flex items-center gap-4">
          <div className="flex items-center gap-2 text-sm text-gray-400">
            <User className="w-4 h-4" />
            <span>{user?.username}</span>
          </div>
          <button onClick={handleLogout} className="flex items-center gap-1 text-gray-400 hover:text-accent-red text-sm transition-colors">
            <LogOut className="w-4 h-4" />
          </button>
        </div>
      </header>
      <main className="max-w-7xl mx-auto p-6">
        {children}
      </main>
    </div>
  )
}
