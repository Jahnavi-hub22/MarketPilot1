import React, { createContext, useContext, useEffect, useState } from 'react'
import { api, setStoredToken } from '../api/client'
import type { UserProfile } from '../types'

interface AuthContextValue {
  user: UserProfile | null
  loading: boolean
  authModalOpen: boolean
  setAuthModalOpen: (open: boolean) => void
  login: (email: string, password: string) => Promise<void>
  register: (email: string, password: string, fullName: string, role: string) => Promise<void>
  logout: () => void
}

const AuthContext = createContext<AuthContextValue | null>(null)

export function AuthProvider({ children }: { children: React.ReactNode }) {
  const [user, setUser] = useState<UserProfile | null>(null)
  const [loading, setLoading] = useState(true)
  const [authModalOpen, setAuthModalOpen] = useState(false)

  const refreshMe = async () => {
    try {
      const profile = await api.me()
      setUser(profile)
    } catch {
      setUser(null)
    } finally {
      setLoading(false)
    }
  }

  useEffect(() => {
    refreshMe()
  }, [])

  const login = async (email: string, password: string) => {
    const res = await api.login(email, password)
    setStoredToken(res.access_token)
    setUser(res.user)
    setAuthModalOpen(false)
  }

  const register = async (email: string, password: string, fullName: string, role: string) => {
    const res = await api.register({ email, password, full_name: fullName, role })
    setStoredToken(res.access_token)
    setUser(res.user)
    setAuthModalOpen(false)
  }

  const logout = () => {
    setStoredToken(null)
    refreshMe()
  }

  return (
    <AuthContext.Provider
      value={{ user, loading, authModalOpen, setAuthModalOpen, login, register, logout }}
    >
      {children}
    </AuthContext.Provider>
  )
}

export function useAuth() {
  const ctx = useContext(AuthContext)
  if (!ctx) throw new Error('useAuth must be used inside AuthProvider')
  return ctx
}
