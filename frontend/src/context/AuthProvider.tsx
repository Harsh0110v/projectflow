import { useEffect, useState } from "react";
import type { ReactNode } from "react";

import { AuthContext } from "./AuthContext";
import { loginUser, getCurrentUser } from "../services/authService";
import type { LoginData, User } from "../types/auth";

function getTokenExpiration(token: string): number {
  const payload = token.split(".")[1];

  if (!payload) {
    throw new Error("Invalid authentication token.");
  }

  const decoded = JSON.parse(
    atob(payload.replace(/-/g, "+").replace(/_/g, "/"))
  );

  if (typeof decoded.exp !== "number" || !Number.isFinite(decoded.exp)) {
    throw new Error("Invalid token expiration.");
  }

  return decoded.exp * 1000;
}

export default function AuthProvider({ children }: { children: ReactNode }) {
  const [user, setUser] = useState<User | null>(null);
  const [token, setToken] = useState<string | null>(null);
  const [expiresAt, setExpiresAt] = useState<number | null>(null);

  async function login(loginData: LoginData): Promise<void> {
    const response = await loginUser(loginData);
    const expiration = getTokenExpiration(response.access_token);
    const currentUser = await getCurrentUser(response.access_token);

    if (expiration <= Date.now()) {
      throw new Error("Authentication token has expired.");
    }

    setToken(response.access_token);
    setUser(currentUser);
    setExpiresAt(expiration);
  }

  function logout() {
    setToken(null);
    setUser(null);
    setExpiresAt(null);
  }

  useEffect(() => {
    window.addEventListener("auth:expired", logout);
    return () => window.removeEventListener("auth:expired", logout);
  }, []);

  useEffect(() => {
    if (expiresAt === null) return;

    const timeout = window.setTimeout(
      logout, Math.max(expiresAt - Date.now(), 0)
    );

    return () => window.clearTimeout(timeout);
  }, [expiresAt]);

  const isAuthenticated =
    user !== null && token !== null && expiresAt !== null;

  return (
    <AuthContext.Provider value={{
      user, token, isAuthenticated, login, logout,
    }}>
      {children}
    </AuthContext.Provider>
  );
}