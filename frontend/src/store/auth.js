import { create } from 'zustand'
import client from '../api/client'

const useAuthStore = create((set, get) => ({
  user: null,
  loading: true,

  init: async () => {
    const token = localStorage.getItem('access_token')
    if (!token) { set({ loading: false }); return }
    try {
      const { data } = await client.get('/auth/me')
      set({ user: data, loading: false })
    } catch {
      localStorage.clear()
      set({ user: null, loading: false })
    }
  },

  login: async (email, password) => {
    const { data } = await client.post('/auth/login', { email, password })
    localStorage.setItem('access_token', data.access_token)
    localStorage.setItem('refresh_token', data.refresh_token)
    const { data: me } = await client.get('/auth/me')
    set({ user: me })
  },

  register: async (email, username, password) => {
    await client.post('/auth/register', { email, username, password })
    await get().login(email, password)
  },

  logout: () => {
    localStorage.clear()
    set({ user: null })
  },

  refreshUser: async () => {
    const { data } = await client.get('/auth/me')
    set({ user: data })
  },
}))

export default useAuthStore
