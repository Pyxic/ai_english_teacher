import { apiClient } from '@/services/api/client';
import type { VocabularyBankListDto, VocabularyBankListParams, VocabularyBankStatsDto } from '@/types/vocabulary';

function cleanVocabularyParams(params: VocabularyBankListParams) {
  return Object.fromEntries(
    Object.entries(params).filter(([, value]) => value !== undefined && value !== null && value !== ''),
  );
}

export async function getVocabularyBank(params: VocabularyBankListParams = {}) {
  const response = await apiClient.get<VocabularyBankListDto>('/vocabulary', {
    params: cleanVocabularyParams(params),
  });
  return response.data;
}

export async function getVocabularyBankStats() {
  const response = await apiClient.get<VocabularyBankStatsDto>('/vocabulary/stats');
  return response.data;
}
