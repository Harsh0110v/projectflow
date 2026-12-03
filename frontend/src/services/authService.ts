import { apiRequest } from "./api";

import type {
  LoginData,
  RegisterData,
  TokenResponse,
  User
} from "../types/auth";


export function registerUser(
  userData: RegisterData
): Promise<User> {
  return apiRequest<User>("/auth/register", {
    method: "POST",
    body: JSON.stringify(userData)
  });
}


export function loginUser(
  loginData: LoginData
): Promise<TokenResponse> {
  return apiRequest<TokenResponse>("/auth/login", {
    method: "POST",
    body: JSON.stringify(loginData)
  });
}


export function getCurrentUser(
  token: string
): Promise<User> {
  return apiRequest<User>("/auth/me", {
    method: "GET",
    headers: {
      Authorization: `Bearer ${token}`
    }
  });
}