export type GoalValue = 'business' | 'travel' | 'exam' | 'conversation' | 'relocation' | 'career';

export type LevelValue = 'a1' | 'a2' | 'b1' | 'b2' | 'c1';

export type LevelConfidenceValue = 'sure' | 'approx' | 'no_idea';

export type LessonDurationValue = '15min' | '30min' | '45min';

export type StudyFrequencyValue = 'daily' | '3x_week' | '1x_week' | 'whenever';

export type InterestValue =
  | 'tech'
  | 'travel'
  | 'sport'
  | 'film'
  | 'music'
  | 'business'
  | 'science'
  | 'food'
  | 'art'
  | 'news';

export type WeakAreaValue =
  | 'grammar_tenses'
  | 'grammar_articles'
  | 'grammar_prepositions'
  | 'grammar_conditionals'
  | 'vocabulary'
  | 'pronunciation'
  | 'fluency'
  | 'listening'
  | 'writing';

export type KnownGrammarValue =
  | 'present_simple'
  | 'present_continuous'
  | 'past_simple'
  | 'present_perfect'
  | 'future'
  | 'conditionals_1'
  | 'conditionals_2'
  | 'passive'
  | 'reported'
  | 'modal_verbs';

export type NativeLanguageValue =
  | 'uk'
  | 'de'
  | 'fr'
  | 'es'
  | 'it'
  | 'pt'
  | 'pl'
  | 'tr'
  | 'nl'
  | 'ar'
  | 'zh'
  | 'ja'
  | 'ko'
  | 'hi'
  | 'vi'
  | 'other';

export interface OnboardingPayload {
  goal: GoalValue;
  level: LevelValue;
  level_confidence: LevelConfidenceValue;
  interests: InterestValue[];
  weak_areas: WeakAreaValue[];
  known_grammar: KnownGrammarValue[];
  lesson_duration: LessonDurationValue;
  study_frequency: StudyFrequencyValue;
  native_language: NativeLanguageValue;
  notes?: string | null;
}

export interface OnboardingProfileDto extends OnboardingPayload {
  id: number;
}
