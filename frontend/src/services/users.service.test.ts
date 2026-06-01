import { beforeEach, describe, expect, it, vi } from 'vitest';

import { apiClient } from '@/services/api/client';
import { completeOnboarding, getProfile, updateProfile } from '@/services/users.service';
import type { OnboardingProfileDto } from '@/types/onboarding';
import type { ProfileDto } from '@/types/profile';

vi.mock('@/services/api/client', () => ({
  apiClient: {
    get: vi.fn(),
    patch: vi.fn(),
    post: vi.fn(),
  },
}));

describe('users service', () => {
  beforeEach(() => {
    vi.mocked(apiClient.get).mockReset();
    vi.mocked(apiClient.patch).mockReset();
    vi.mocked(apiClient.post).mockReset();
  });

  it('completes onboarding through the authenticated API client', async () => {
    const profile: OnboardingProfileDto = {
      id: 1,
      goal: 'conversation',
      level: 'b1',
      level_confidence: 'approx',
      interests: ['tech'],
      weak_areas: ['vocabulary'],
      known_grammar: ['present_simple'],
      lesson_duration: '30min',
      study_frequency: '3x_week',
      native_language: 'uk',
      notes: null,
    };
    vi.mocked(apiClient.post).mockResolvedValueOnce({ data: profile });

    await expect(
      completeOnboarding({
        goal: 'conversation',
        level: 'b1',
        level_confidence: 'approx',
        interests: ['tech'],
        weak_areas: ['vocabulary'],
        known_grammar: ['present_simple'],
        lesson_duration: '30min',
        study_frequency: '3x_week',
        native_language: 'uk',
        notes: null,
      }),
    ).resolves.toEqual(profile);

    expect(apiClient.post).toHaveBeenCalledWith('/users/onboarding/complete', {
      goal: 'conversation',
      level: 'b1',
      level_confidence: 'approx',
      interests: ['tech'],
      weak_areas: ['vocabulary'],
      known_grammar: ['present_simple'],
      lesson_duration: '30min',
      study_frequency: '3x_week',
      native_language: 'uk',
      notes: null,
    });
  });

  it('fetches the current user profile', async () => {
    const profile: ProfileDto = {
      id: 2,
      goal: 'career',
      level: 'b2',
      level_confidence: 'sure',
      interests: ['business'],
      weak_areas: ['fluency'],
      known_grammar: ['future'],
      lesson_duration: '45min',
      study_frequency: 'daily',
      native_language: 'uk',
      notes: 'Focus on meetings.',
    };
    vi.mocked(apiClient.get).mockResolvedValueOnce({ data: profile });

    await expect(getProfile()).resolves.toEqual(profile);
    expect(apiClient.get).toHaveBeenCalledWith('/users/profile');
  });

  it('updates the current user profile', async () => {
    const profile: ProfileDto = {
      id: 2,
      goal: 'career',
      level: 'b2',
      level_confidence: 'sure',
      interests: ['business'],
      weak_areas: ['fluency'],
      known_grammar: ['future'],
      lesson_duration: '45min',
      study_frequency: 'daily',
      native_language: 'uk',
      notes: 'Focus on meetings.',
    };
    vi.mocked(apiClient.patch).mockResolvedValueOnce({ data: profile });

    await expect(updateProfile({ goal: 'career', notes: 'Focus on meetings.' })).resolves.toEqual(profile);
    expect(apiClient.patch).toHaveBeenCalledWith('/users/profile', {
      goal: 'career',
      notes: 'Focus on meetings.',
    });
  });
});
