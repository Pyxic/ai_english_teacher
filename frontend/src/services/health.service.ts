import { apiClient } from '@/services/api/client';

export async function getHealthStatus() {
  const response = await apiClient.get('/health');
  return response.status === 200;
}
