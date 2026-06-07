import { describe, expect, it } from 'vitest';

import { isProfileFormDirty, toProfileFormState } from '@/pages/profile/profileForm';
import type { ProfileDto } from '@/types/profile';

const profile: ProfileDto = {
  id: 1,
  goal: 'career',
  study_frequency: '3x_week',
  lesson_duration: '30min',
  native_language: 'uk',
  level: 'b1',
  level_confidence: 'approx',
  interests: ['tech'],
  weak_areas: ['grammar_tenses'],
  known_grammar: ['present_simple'],
  notes: 'Practice meetings',
};

describe('profile form dirty state', () => {
  it('treats an unchanged form as clean', () => {
    const initial = toProfileFormState(profile);

    expect(isProfileFormDirty(initial, initial)).toBe(false);
  });

  it('ignores whitespace-only differences in notes', () => {
    const initial = toProfileFormState(profile);

    expect(isProfileFormDirty({ ...initial, notes: '  Practice meetings  ' }, initial)).toBe(false);
  });

  it('detects changed learning preferences', () => {
    const initial = toProfileFormState(profile);

    expect(isProfileFormDirty({ ...initial, lesson_duration: '45min' }, initial)).toBe(true);
  });

  it('treats reordered multi-select values as unchanged', () => {
    const initial = toProfileFormState({
      ...profile,
      interests: ['tech', 'travel'],
      weak_areas: ['grammar_tenses', 'fluency'],
    });

    expect(
      isProfileFormDirty(
        {
          ...initial,
          interests: ['travel', 'tech'],
          weak_areas: ['fluency', 'grammar_tenses'],
        },
        initial,
      ),
    ).toBe(false);
  });
});
