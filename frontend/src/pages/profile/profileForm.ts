import type {
  GoalValue,
  InterestValue,
  KnownGrammarValue,
  LessonDurationValue,
  LevelConfidenceValue,
  LevelValue,
  NativeLanguageValue,
  StudyFrequencyValue,
  WeakAreaValue,
} from '@/types/onboarding';
import type { ProfileDto, ProfileUpdatePayload } from '@/types/profile';

export interface ProfileFormState {
  goal: GoalValue;
  study_frequency: StudyFrequencyValue;
  lesson_duration: LessonDurationValue;
  native_language: NativeLanguageValue;
  level: LevelValue;
  level_confidence: LevelConfidenceValue;
  interests: InterestValue[];
  weak_areas: WeakAreaValue[];
  known_grammar: KnownGrammarValue[];
  notes: string;
}

export function toProfileFormState(profile: ProfileDto): ProfileFormState {
  return {
    goal: profile.goal,
    study_frequency: profile.study_frequency,
    lesson_duration: profile.lesson_duration,
    native_language: profile.native_language,
    level: profile.level,
    level_confidence: profile.level_confidence,
    interests: profile.interests,
    weak_areas: profile.weak_areas,
    known_grammar: profile.known_grammar,
    notes: profile.notes ?? '',
  };
}

export function toProfileUpdatePayload(form: ProfileFormState): ProfileUpdatePayload {
  return {
    goal: form.goal,
    study_frequency: form.study_frequency,
    lesson_duration: form.lesson_duration,
    native_language: form.native_language,
    level: form.level,
    level_confidence: form.level_confidence,
    interests: form.interests,
    weak_areas: form.weak_areas,
    known_grammar: form.known_grammar,
    notes: form.notes.trim() ? form.notes.trim() : null,
  };
}

function normalizeProfileForm(form: ProfileFormState) {
  return {
    ...form,
    interests: [...form.interests].sort(),
    weak_areas: [...form.weak_areas].sort(),
    known_grammar: [...form.known_grammar].sort(),
    notes: form.notes.trim(),
  };
}

export function isProfileFormDirty(current: ProfileFormState, saved: ProfileFormState) {
  return JSON.stringify(normalizeProfileForm(current)) !== JSON.stringify(normalizeProfileForm(saved));
}
