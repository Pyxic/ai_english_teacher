export type VocabularyStatus = 'new' | 'learning' | 'known' | 'forgotten';

export type VocabularyStatusFilter = VocabularyStatus | 'all';

export interface VocabularyBankItemDto {
  id: number;
  vocabulary_id: number;
  word: string;
  lemma?: string | null;
  translation: string;
  status: VocabularyStatus;
  cefr_level?: string | null;
  topic_tags?: string[] | null;
  examples?: string[] | null;
  created_at: string;
  updated_at: string;
}

export interface VocabularyBankListDto {
  items: VocabularyBankItemDto[];
  total: number;
  limit: number;
  offset: number;
}

export interface VocabularyBankStatsDto {
  total: number;
  by_status: Record<VocabularyStatus, number>;
}

export interface VocabularyBankListParams {
  status?: VocabularyStatus;
  search?: string;
  limit?: number;
  offset?: number;
}
