import type { AccessTokenDto, AuthUser, LoginPayload, RegisterPayload, RegistrationResponseDto } from '@/types/auth';

import { apiClient } from '@/services/api/client';

export async function registerUser(payload: RegisterPayload) {
  const response = await apiClient.post<RegistrationResponseDto>('/auth/registration/', payload);
  return response.data;
}

export async function loginUser(payload: LoginPayload) {
  const response = await apiClient.post<AccessTokenDto>('/auth/login/', payload);
  return response.data;
}

export async function refreshAccessToken() {
  const response = await apiClient.post<AccessTokenDto>('/auth/refresh/');
  return response.data;
}

export async function getCurrentUser() {
  const response = await apiClient.get<AuthUser>('/auth/me/');
  return response.data;
}

export async function logoutUser() {
  await apiClient.post('/auth/logout/');
}
