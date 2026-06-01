import { useQuery } from '@tanstack/react-query';

import { getVocabularyBank, getVocabularyBankStats } from '@/services/vocabulary.service';
import type { VocabularyBankListDto, VocabularyBankListParams, VocabularyBankStatsDto } from '@/types/vocabulary';

export const vocabularyStatsQueryKey = ['vocabulary', 'stats'] as const;

export function vocabularyListQueryKey(params: VocabularyBankListParams) {
  return ['vocabulary', 'list', params] as const;
}

export function useVocabularyBankQuery(params: VocabularyBankListParams) {
  return useQuery<VocabularyBankListDto>({
    queryKey: vocabularyListQueryKey(params),
    queryFn: () => getVocabularyBank(params),
  });
}

export function useVocabularyBankStatsQuery() {
  return useQuery<VocabularyBankStatsDto>({
    queryKey: vocabularyStatsQueryKey,
    queryFn: getVocabularyBankStats,
  });
}
