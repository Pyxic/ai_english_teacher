import { apiClient } from '@/services/api/client';
import type { OnboardingPayload, OnboardingProfileDto } from '@/types/onboarding';
import type { ProfileDto, ProfileUpdatePayload } from '@/types/profile';

export async function completeOnboarding(payload: OnboardingPayload) {
  const response = await apiClient.post<OnboardingProfileDto>('/users/onboarding/complete', payload);
  return response.data;
}

export async function getProfile() {
  const response = await apiClient.get<ProfileDto>('/users/profile');
  return response.data;
}

export async function updateProfile(payload: ProfileUpdatePayload) {
  const response = await apiClient.patch<ProfileDto>('/users/profile', payload);
  return response.data;
}
