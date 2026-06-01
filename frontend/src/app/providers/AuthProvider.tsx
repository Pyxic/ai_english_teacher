import type { ReactNode } from 'react';
import { useCallback, useEffect, useMemo, useState } from 'react';

import { useQueryClient } from '@tanstack/react-query';

import { AuthContext, type AuthContextValue } from '@/app/providers/auth-context';
import { getCurrentUser, loginUser, logoutUser, refreshAccessToken, registerUser } from '@/services/auth.service';
import { clearAccessToken, setAccessToken } from '@/services/authSession';
import type { AuthUser, LoginPayload, RegisterPayload } from '@/types/auth';

async function resolveUser(accessToken: string) {
  setAccessToken(accessToken);
  return getCurrentUser();
}

export function AuthProvider({ children }: { children: ReactNode }) {
  const queryClient = useQueryClient();
  const [user, setUser] = useState<AuthUser | null>(null);
  const [isReady, setIsReady] = useState(false);

  const refreshUser = useCallback(async () => {
    const currentUser = await getCurrentUser();
    setUser(currentUser);
  }, []);

  const bootstrapSession = useCallback(async () => {
    try {
      const tokens = await refreshAccessToken();
      const currentUser = await resolveUser(tokens.access);
      setUser(currentUser);
    } catch {
      clearAccessToken();
      setUser(null);
    } finally {
      setIsReady(true);
    }
  }, []);

  useEffect(() => {
    void bootstrapSession();
  }, [bootstrapSession]);

  const login = useCallback(async (payload: LoginPayload) => {
    const tokens = await loginUser(payload);
    const currentUser = await resolveUser(tokens.access);
    setUser(currentUser);
  }, []);

  const register = useCallback(
    async (payload: RegisterPayload) => {
      await registerUser(payload);
      await login({
        email: payload.email,
        password: payload.password,
      });
    },
    [login],
  );

  const logout = useCallback(async () => {
    try {
      await logoutUser();
    } finally {
      clearAccessToken();
      setUser(null);
      queryClient.clear();
    }
  }, [queryClient]);

  const value = useMemo<AuthContextValue>(
    () => ({
      user,
      isAuthenticated: Boolean(user),
      isReady,
      login,
      register,
      logout,
      refreshUser,
    }),
    [isReady, login, logout, refreshUser, register, user],
  );

  return <AuthContext.Provider value={value}>{children}</AuthContext.Provider>;
}
