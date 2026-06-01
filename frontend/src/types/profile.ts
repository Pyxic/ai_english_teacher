import type { OnboardingPayload } from '@/types/onboarding';

export interface ProfileDto extends OnboardingPayload {
  id: number;
}

export type ProfileUpdatePayload = Partial<OnboardingPayload>;
