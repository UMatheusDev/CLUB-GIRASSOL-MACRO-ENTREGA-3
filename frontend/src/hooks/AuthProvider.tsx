import { useCallback, useMemo, useState, type ReactNode } from 'react'

import {
  clearSession,
  getStoredUser,
  getToken,
  saveSession,
  type AuthUser,
} from '../services/session'
import { AuthContext, type AuthContextValue } from './auth-context'

export function AuthProvider({ children }: { children: ReactNode }) {
  const [token, setToken] = useState<string | null>(() => getToken())
  const [user, setUser] = useState<AuthUser | null>(() => getStoredUser())

  const signIn = useCallback((novoToken: string, novoUsuario: AuthUser) => {
    saveSession(novoToken, novoUsuario)
    setToken(novoToken)
    setUser(novoUsuario)
  }, [])

  const signOut = useCallback(() => {
    clearSession()
    setToken(null)
    setUser(null)
  }, [])

  const value = useMemo<AuthContextValue>(
    () => ({
      token,
      user,
      isAuthenticated: Boolean(token),
      signIn,
      signOut,
    }),
    [token, user, signIn, signOut],
  )

  return <AuthContext.Provider value={value}>{children}</AuthContext.Provider>
}
