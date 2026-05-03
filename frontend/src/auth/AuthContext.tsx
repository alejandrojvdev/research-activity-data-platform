import { createContext, useContext, useEffect, useMemo, useState, type ReactNode } from "react";

import {
  fetchCurrentUser,
  getStoredAuthToken,
  loginUser,
  registerUser,
  setStoredAuthToken,
  type AuthUser,
  type LoginPayload,
  type RegisterPayload,
} from "../api/client";

type AuthContextValue = {
  user: AuthUser | null;
  token: string | null;
  isLoading: boolean;
  login: (payload: LoginPayload) => Promise<AuthUser>;
  register: (payload: RegisterPayload) => Promise<AuthUser>;
  logout: () => void;
};

const AuthContext = createContext<AuthContextValue | undefined>(undefined);

export function AuthProvider({ children }: { children: ReactNode }) {
  const [token, setToken] = useState<string | null>(() => getStoredAuthToken());
  const [user, setUser] = useState<AuthUser | null>(null);
  const [isLoading, setIsLoading] = useState<boolean>(() => Boolean(getStoredAuthToken()));

  useEffect(() => {
    let cancelled = false;

    async function loadUser() {
      if (!token) {
        setUser(null);
        setIsLoading(false);
        return;
      }

      setIsLoading(true);
      try {
        const currentUser = await fetchCurrentUser();
        if (!cancelled) {
          setUser(currentUser);
        }
      } catch {
        if (!cancelled) {
          setStoredAuthToken(null);
          setToken(null);
          setUser(null);
        }
      } finally {
        if (!cancelled) {
          setIsLoading(false);
        }
      }
    }

    void loadUser();
    return () => {
      cancelled = true;
    };
  }, [token]);

  const value = useMemo<AuthContextValue>(
    () => ({
      user,
      token,
      isLoading,
      async login(payload) {
        const response = await loginUser(payload);
        setStoredAuthToken(response.access_token);
        setToken(response.access_token);
        setUser(response.user);
        return response.user;
      },
      async register(payload) {
        await registerUser(payload);
        const response = await loginUser({ email: payload.email, password: payload.password });
        setStoredAuthToken(response.access_token);
        setToken(response.access_token);
        setUser(response.user);
        return response.user;
      },
      logout() {
        setStoredAuthToken(null);
        setToken(null);
        setUser(null);
      },
    }),
    [isLoading, token, user],
  );

  return <AuthContext.Provider value={value}>{children}</AuthContext.Provider>;
}

export function useAuth() {
  const context = useContext(AuthContext);
  if (!context) {
    throw new Error("useAuth debe usarse dentro de AuthProvider");
  }
  return context;
}
