import { renderToString } from 'react-dom/server';

import { describe, expect, it, vi } from 'vitest';

import { VocabularyBankView } from '@/pages/vocabulary-bank/VocabularyBankPage';
import type { VocabularyBankListDto, VocabularyBankStatsDto } from '@/types/vocabulary';

const stats: VocabularyBankStatsDto = {
  total: 1,
  by_status: {
    new: 0,
    learning: 1,
    known: 0,
    forgotten: 0,
  },
};

const list: VocabularyBankListDto = {
  items: [
    {
      id: 1,
      vocabulary_id: 10,
      word: 'itinerary',
      lemma: 'itinerary',
      translation: 'маршрут',
      status: 'learning',
      cefr_level: 'a2',
      topic_tags: ['travel'],
      examples: ['Our itinerary is flexible.'],
      created_at: '2026-05-26T10:00:00',
      updated_at: '2026-05-26T10:00:00',
    },
  ],
  total: 1,
  limit: 20,
  offset: 0,
};

function renderView(overrides: Partial<Parameters<typeof VocabularyBankView>[0]> = {}) {
  const props: Parameters<typeof VocabularyBankView>[0] = {
    stats,
    list,
    selectedStatus: 'all',
    search: '',
    offset: 0,
    isLoading: false,
    isError: false,
    onStatusChange: vi.fn(),
    onSearchChange: vi.fn(),
    onPreviousPage: vi.fn(),
    onNextPage: vi.fn(),
    onRetry: vi.fn(),
    ...overrides,
  };

  return renderToString(<VocabularyBankView {...props} />);
}

describe('VocabularyBankView', () => {
  it('renders populated vocabulary entries with status and metadata', () => {
    const html = renderView();

    expect(html).toContain('My Vocabulary');
    expect(html).toContain('itinerary');
    expect(html).toContain('маршрут');
    expect(html).toContain('Learning');
    expect(html).toContain('Our itinerary is flexible.');
    expect(html).toContain('travel');
  });

  it('renders a loading state', () => {
    const html = renderView({ isLoading: true, list: undefined });

    expect(html).toContain('My Vocabulary');
    expect(html).toContain('animate-pulse');
  });

  it('renders an error state with retry action', () => {
    const html = renderView({
      isError: true,
      list: undefined,
      error: new Error('Request failed'),
    });

    expect(html).toContain('Vocabulary unavailable');
    expect(html).toContain('Request failed');
    expect(html).toContain('Retry');
  });

  it('renders an empty state without filters', () => {
    const html = renderView({
      list: {
        items: [],
        total: 0,
        limit: 20,
        offset: 0,
      },
      stats: {
        total: 0,
        by_status: {
          new: 0,
          learning: 0,
          known: 0,
          forgotten: 0,
        },
      },
    });

    expect(html).toContain('No vocabulary saved yet');
  });

  it('renders a no-match state when filters are active', () => {
    const html = renderView({
      selectedStatus: 'known',
      search: 'hotel',
      list: {
        items: [],
        total: 0,
        limit: 20,
        offset: 0,
      },
    });

    expect(html).toContain('No matching words');
  });
});
