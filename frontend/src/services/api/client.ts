import axios from 'axios';

import { clearAccessToken, getAccessToken, setAccessToken } from '@/services/authSession';
import type { AccessTokenDto, ApiErrorResponse } from '@/types/auth';
import { API_BASE_URL } from '@/utils/env';

import { ApiClientError } from './error';

export const apiClient = axios.create({
  baseURL: API_BASE_URL,
  timeout: 10_000,
  withCredentials: true,
  headers: {
    'Content-Type': 'application/json',
  },
});

let refreshRequest: Promise<string | null> | null = null;

apiClient.interceptors.request.use((config) => {
  const token = getAccessToken();

  if (token) {
    config.headers.Authorization = `Bearer ${token}`;
  }

  return config;
});

apiClient.interceptors.response.use(
  (response) => response,
  async (error: unknown) => {
    if (axios.isAxiosError(error)) {
      const originalRequest = error.config;
      const payload = error.response?.data as ApiErrorResponse | undefined;
      const message = payload?.error?.message || error.message || 'Request failed';
      const status = error.response?.status;
      const requestUrl = originalRequest?.url ?? '';
      const isRefreshRequest = requestUrl.includes('/auth/refresh/');
      const isLoginRequest = requestUrl.includes('/auth/login/');

      if (status === 401 && originalRequest && !isRefreshRequest && !isLoginRequest && !(originalRequest as { _retry?: boolean })._retry) {
        (originalRequest as { _retry?: boolean })._retry = true;

        refreshRequest ??= apiClient
          .post<AccessTokenDto>('/auth/refresh/')
          .then((response) => {
            setAccessToken(response.data.access);
            return response.data.access;
          })
          .catch(() => {
            clearAccessToken();
            return null;
          })
          .finally(() => {
            refreshRequest = null;
          });

        const nextToken = await refreshRequest;

        if (nextToken) {
          originalRequest.headers = originalRequest.headers ?? {};
          originalRequest.headers.Authorization = `Bearer ${nextToken}`;
          return apiClient(originalRequest);
        }
      }

      if (isRefreshRequest) {
        clearAccessToken();
      }

      return Promise.reject(new ApiClientError(message, status));
    }

    return Promise.reject(new ApiClientError('Unexpected error'));
  },
);
