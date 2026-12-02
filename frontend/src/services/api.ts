import axios from 'axios';
import type { AxiosError, InternalAxiosRequestConfig } from 'axios';
import type { User } from '../types';

const API_BASE_URL = (import.meta.env.VITE_API_URL as string | undefined) ?? 'http://localhost:8000/api';

// Keep short-lived JWT access token strictly in memory (refresh token stays in HttpOnly cookie).
let inMemoryAccessToken: string | null = null;

// Purge any legacy localStorage auth keys from older builds.
try {
  localStorage.removeItem('cbir_token');
  localStorage.removeItem('cbir_user');
} catch {
  // Ignore storage restriction errors.
}

export function setAccessToken(token: string | null): void {
  inMemoryAccessToken = token;
}

export function getAccessToken(): string | null {
  return inMemoryAccessToken;
}

const apiClient = axios.create({
  baseURL: API_BASE_URL,
  withCredentials: true,
  headers: {
    'Content-Type': 'application/json',
  },
  timeout: 30000,
});

// Request interceptor: attach in-memory Bearer access token
apiClient.interceptors.request.use(
  (config: InternalAxiosRequestConfig) => {
    if (inMemoryAccessToken) {
      config.headers.Authorization = `Bearer ${inMemoryAccessToken}`;
    }
    return config;
  },
  (error: unknown) => Promise.reject(error),
);

export interface RefreshSessionResult {
  user: User;
  token: string;
}

let refreshPromise: Promise<RefreshSessionResult | null> | null = null;

export async function refreshSessionSingleFlight(): Promise<RefreshSessionResult | null> {
  if (!refreshPromise) {
    refreshPromise = axios
      .post<{ user: User; access: string }>(
        `${API_BASE_URL}/auth/refresh/`,
        {},
        { withCredentials: true, timeout: 15000 },
      )
      .then((res) => {
        const access = res.data?.access;
        const user = res.data?.user;
        if (access && user) {
          setAccessToken(access);
          return { user, token: access };
        }
        setAccessToken(null);
        return null;
      })
      .catch(() => {
        setAccessToken(null);
        return null;
      })
      .finally(() => {
        refreshPromise = null;
      });
  }
  return refreshPromise;
}

// Response interceptor: transparent single-flight refresh on 401
apiClient.interceptors.response.use(
  (response) => response,
  async (error: unknown) => {
    if (!axios.isAxiosError(error)) {
      return Promise.reject(error);
    }

    const axiosErr = error as AxiosError;
    const originalRequest = axiosErr.config as (InternalAxiosRequestConfig & { _retry?: boolean }) | undefined;
    const status = axiosErr.response?.status;
    const reqUrl = originalRequest?.url ?? '';

    const isAuthEndpoint =
      reqUrl.includes('/auth/login') ||
      reqUrl.includes('/auth/register') ||
      reqUrl.includes('/auth/refresh') ||
      reqUrl.includes('/auth/logout');

    if (status === 401 && originalRequest && !originalRequest._retry && !isAuthEndpoint) {
      originalRequest._retry = true;
      const refreshed = await refreshSessionSingleFlight();
      if (refreshed?.token) {
        originalRequest.headers.Authorization = `Bearer ${refreshed.token}`;
        return apiClient(originalRequest);
      }
    }

    return Promise.reject(error);
  },
);

export default apiClient;
