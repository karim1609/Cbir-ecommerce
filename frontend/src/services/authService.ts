import axios from 'axios';
import apiClient, { refreshSessionSingleFlight, setAccessToken } from './api';
import type { User, LoginCredentials, RegisterData, UserSession } from '../types';

interface AuthApiResponse {
  user: User;
  access: string;
}

function extractApiError(err: unknown, fallback: string): Error {
  if (axios.isAxiosError(err)) {
    const data = err.response?.data as Record<string, unknown> | undefined;
    if (data) {
      if (typeof data.detail === 'string') return new Error(data.detail);
      const firstKey = Object.keys(data)[0];
      const firstVal = firstKey ? data[firstKey] : undefined;
      if (Array.isArray(firstVal) && firstVal.length > 0) {
        return new Error(String(firstVal[0]));
      }
      if (typeof firstVal === 'string') {
        return new Error(firstVal);
      }
    }
    return new Error(err.message || fallback);
  }
  return err instanceof Error ? err : new Error(fallback);
}

export async function login(credentials: LoginCredentials): Promise<{ user: User; token: string }> {
  try {
    const response = await apiClient.post<AuthApiResponse>('/auth/login/', credentials);
    const { user, access } = response.data;
    setAccessToken(access);
    return { user, token: access };
  } catch (err) {
    throw extractApiError(err, 'Invalid email or password.');
  }
}

export async function register(data: RegisterData): Promise<{ user: User; token: string }> {
  try {
    const response = await apiClient.post<AuthApiResponse>('/auth/register/', data);
    const { user, access } = response.data;
    setAccessToken(access);
    return { user, token: access };
  } catch (err) {
    throw extractApiError(err, 'Registration failed. Please try again.');
  }
}

export async function refreshSession(): Promise<{ user: User; token: string } | null> {
  return refreshSessionSingleFlight();
}

export async function logout(): Promise<void> {
  try {
    await apiClient.post('/auth/logout/', {});
  } finally {
    setAccessToken(null);
  }
}

export async function getCurrentUser(): Promise<User> {
  const response = await apiClient.get<User>('/auth/me/');
  return response.data;
}

export async function updateProfile(data: Partial<User>): Promise<User> {
  try {
    const response = await apiClient.patch<User>('/auth/profile/', data);
    return response.data;
  } catch (err) {
    throw extractApiError(err, 'Failed to update profile.');
  }
}

export async function changePassword(payload: {
  oldPassword: string;
  newPassword: string;
  confirmPassword: string;
}): Promise<void> {
  try {
    await apiClient.post('/auth/change-password/', payload);
  } catch (err) {
    throw extractApiError(err, 'Failed to update password.');
  }
}

export async function getSessions(): Promise<UserSession[]> {
  const response = await apiClient.get<{ results: UserSession[] }>('/auth/sessions/');
  return response.data.results;
}

export async function revokeSession(sessionId: string): Promise<void> {
  await apiClient.delete(`/auth/sessions/${sessionId}/`);
}

export async function revokeOtherSessions(): Promise<number> {
  const response = await apiClient.post<{ revoked: number }>('/auth/sessions/revoke-others/', {});
  return response.data.revoked;
}

export async function deleteAccount(): Promise<void> {
  try {
    await apiClient.delete('/auth/me/');
  } finally {
    setAccessToken(null);
  }
}
