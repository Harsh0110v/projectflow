import { useEffect, useState } from "react";
import type { ReactNode } from "react";

import { AuthContext } from "./AuthContext";
import { loginUser, getCurrentUser } from "../services/authService";
import type { LoginData, User } from "../types/auth";

interface AuthProviderProps {
  children: ReactNode;
}

function getTokenExpiration(token: string): number {
  const payload = token.split(".")[1];

  if (!payload) {
    throw new Error("Invalid authentication token.");
  }

  const base64 = payload
    .replace(/-/g, "+")
    .replace(/_/g, "/");

  const decodedPayload = JSON.parse(atob(base64));

  if (
    typeof decodedPayload.exp !== "number" ||
    !Number.isFinite(decodedPayload.exp)
  ) {
    throw new Error("Invalid token expiration.");
  }

  return decodedPayload.exp * 1000;
}

function AuthProvider({ children }: AuthProviderProps) {
  const [user, setUser] = useState<User | null>(null);
  const [token, setToken] = useState<string | null>(null);
  const [expiresAt, setExpiresAt] = useState<number | null>(null);

  async function login(loginData: LoginData): Promise<void> {
    const response = await loginUser(loginData);

    const expiration = getTokenExpiration(
      response.access_token
    );

    const currentUser = await getCurrentUser(
      response.access_token
    );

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
    if (expiresAt === null) {
      return;
    }

    const remainingTime = Math.max(
      expiresAt - Date.now(),
      0
    );

    const timeout = window.setTimeout(() => {
      setToken(null);
      setUser(null);
      setExpiresAt(null);
    }, remainingTime);

    return () => {
      window.clearTimeout(timeout);
    };
  }, [expiresAt]);

  const isAuthenticated =
    user !== null &&
    token !== null &&
    expiresAt !== null;

  return (
    <AuthContext.Provider
      value={{
        user,
        token,
        isAuthenticated,
        login,
        logout
      }}
    >
      {children}
    </AuthContext.Provider>
  );
}

export default AuthProvider;