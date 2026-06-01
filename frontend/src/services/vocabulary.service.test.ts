import { beforeEach, describe, expect, it, vi } from 'vitest';

import { apiClient } from '@/services/api/client';
import { getVocabularyBank, getVocabularyBankStats } from '@/services/vocabulary.service';
import type { VocabularyBankListDto, VocabularyBankStatsDto } from '@/types/vocabulary';

vi.mock('@/services/api/client', () => ({
  apiClient: {
    get: vi.fn(),
  },
}));

describe('vocabulary service', () => {
  beforeEach(() => {
    vi.mocked(apiClient.get).mockReset();
  });

  it('fetches vocabulary with clean query parameters', async () => {
    const response: VocabularyBankListDto = {
      items: [],
      total: 0,
      limit: 20,
      offset: 0,
    };
    vi.mocked(apiClient.get).mockResolvedValueOnce({ data: response });

    await expect(
      getVocabularyBank({
        status: 'known',
        search: 'travel',
        limit: 20,
        offset: 0,
      }),
    ).resolves.toEqual(response);

    expect(apiClient.get).toHaveBeenCalledWith('/vocabulary', {
      params: {
        status: 'known',
        search: 'travel',
        limit: 20,
        offset: 0,
      },
    });
  });

  it('omits empty optional vocabulary query parameters', async () => {
    const response: VocabularyBankListDto = {
      items: [],
      total: 0,
      limit: 50,
      offset: 0,
    };
    vi.mocked(apiClient.get).mockResolvedValueOnce({ data: response });

    await getVocabularyBank({ search: '', limit: 50, offset: 0 });

    expect(apiClient.get).toHaveBeenCalledWith('/vocabulary', {
      params: {
        limit: 50,
        offset: 0,
      },
    });
  });

  it('fetches vocabulary stats', async () => {
    const response: VocabularyBankStatsDto = {
      total: 1,
      by_status: {
        new: 0,
        learning: 0,
        known: 1,
        forgotten: 0,
      },
    };
    vi.mocked(apiClient.get).mockResolvedValueOnce({ data: response });

    await expect(getVocabularyBankStats()).resolves.toEqual(response);
    expect(apiClient.get).toHaveBeenCalledWith('/vocabulary/stats');
  });
});
