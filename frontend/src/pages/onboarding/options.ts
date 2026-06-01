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

export interface Option<TValue extends string> {
  value: TValue;
  label: string;
  description?: string;
  emoji?: string;
}

export const goalOptions: Option<GoalValue>[] = [
  { value: 'business', label: 'Business English', description: 'Negotiations, email, presentations', emoji: '💼' },
  { value: 'travel', label: 'Travel & Lifestyle', description: 'Hotels, airports, small talk', emoji: '✈️' },
  { value: 'exam', label: 'Exam Preparation', description: 'IELTS, TOEFL, Cambridge', emoji: '🎓' },
  { value: 'conversation', label: 'General Conversation', description: 'Everyday small talk', emoji: '💬' },
  { value: 'relocation', label: 'Relocation / Expat life', description: 'Renting, banking, paperwork', emoji: '🏠' },
  { value: 'career', label: 'Career & Interview', description: 'Job interviews, LinkedIn, networking', emoji: '🚀' },
];

export const studyFrequencyOptions: Option<StudyFrequencyValue>[] = [
  { value: 'daily', label: 'Every day' },
  { value: '3x_week', label: '3 times a week' },
  { value: '1x_week', label: 'Once a week' },
  { value: 'whenever', label: 'Whenever I can' },
];

export const lessonDurationOptions: Option<LessonDurationValue>[] = [
  { value: '15min', label: '15 min — quick lesson', description: '2 tasks per plan' },
  { value: '30min', label: '30 min — standard', description: '4 tasks per plan' },
  { value: '45min', label: '45 min — deep dive', description: '5–6 tasks per plan' },
];

export const nativeLanguageOptions: Option<NativeLanguageValue>[] = [
  { value: 'uk', label: 'Ukrainian', emoji: '🇺🇦' },
  { value: 'de', label: 'German', emoji: '🇩🇪' },
  { value: 'fr', label: 'French', emoji: '🇫🇷' },
  { value: 'es', label: 'Spanish', emoji: '🇪🇸' },
  { value: 'it', label: 'Italian', emoji: '🇮🇹' },
  { value: 'pt', label: 'Portuguese', emoji: '🇵🇹' },
  { value: 'pl', label: 'Polish', emoji: '🇵🇱' },
  { value: 'tr', label: 'Turkish', emoji: '🇹🇷' },
  { value: 'nl', label: 'Dutch', emoji: '🇳🇱' },
  { value: 'ar', label: 'Arabic', emoji: '🇸🇦' },
  { value: 'zh', label: 'Chinese', emoji: '🇨🇳' },
  { value: 'ja', label: 'Japanese', emoji: '🇯🇵' },
  { value: 'ko', label: 'Korean', emoji: '🇰🇷' },
  { value: 'hi', label: 'Hindi', emoji: '🇮🇳' },
  { value: 'vi', label: 'Vietnamese', emoji: '🇻🇳' },
  { value: 'other', label: 'Other', emoji: '🌍' },
];

export const levelOptions: Option<LevelValue>[] = [
  { value: 'a1', label: 'A1 — Beginner', description: 'I know basic words and barely speak.' },
  { value: 'a2', label: 'A2 — Elementary', description: 'I understand simple phrases, speak with pauses.' },
  { value: 'b1', label: 'B1 — Intermediate', description: 'I can explain most situations, but make mistakes.' },
  { value: 'b2', label: 'B2 — Upper-Intermediate', description: 'I speak fluently, sometimes hesitate on complex topics.' },
  { value: 'c1', label: 'C1 — Advanced', description: 'I speak almost effortlessly, want to polish accent and errors.' },
];

export const levelConfidenceOptions: Option<LevelConfidenceValue>[] = [
  { value: 'sure', label: 'I know my level for sure' },
  { value: 'approx', label: 'Approximately, I might be off' },
  { value: 'no_idea', label: 'No idea — please calibrate me' },
];

export const interestOptions: Option<InterestValue>[] = [
  { value: 'tech', label: 'Technology & Startups', emoji: '💻' },
  { value: 'travel', label: 'Travel', emoji: '✈️' },
  { value: 'sport', label: 'Sports', emoji: '⚽' },
  { value: 'film', label: 'Movies & Series', emoji: '🎬' },
  { value: 'music', label: 'Music', emoji: '🎵' },
  { value: 'business', label: 'Business & Finance', emoji: '📈' },
  { value: 'science', label: 'Science', emoji: '🔬' },
  { value: 'food', label: 'Food & Cooking', emoji: '🍜' },
  { value: 'art', label: 'Art & Culture', emoji: '🎨' },
  { value: 'news', label: 'Current Events', emoji: '📰' },
];

export const weakAreaOptions: Option<WeakAreaValue>[] = [
  { value: 'grammar_tenses', label: 'Verb tenses', description: 'Present Perfect, Past Simple, etc.' },
  { value: 'grammar_articles', label: 'Articles a/the/-', description: 'Monitoring and corrections' },
  { value: 'grammar_prepositions', label: 'Prepositions', description: 'Targeted exercises' },
  { value: 'grammar_conditionals', label: 'Conditionals', description: 'If-clauses in conversation' },
  { value: 'vocabulary', label: 'Small vocabulary', description: 'Active introduction of new words' },
  { value: 'pronunciation', label: 'Pronunciation', description: 'Phonetic feedback (V2)' },
  { value: 'fluency', label: 'Fluency / pauses', description: 'Speed-of-speech exercises' },
  { value: 'listening', label: 'Listening', description: 'Varied tempo and accent' },
  { value: 'writing', label: 'Written grammar', description: 'Not for MVP voice' },
];

export const knownGrammarOptions: Option<KnownGrammarValue>[] = [
  { value: 'present_simple', label: 'Present Simple' },
  { value: 'present_continuous', label: 'Present Continuous' },
  { value: 'past_simple', label: 'Past Simple' },
  { value: 'present_perfect', label: 'Present Perfect' },
  { value: 'future', label: 'Future (will / going to)' },
  { value: 'conditionals_1', label: 'First Conditional' },
  { value: 'conditionals_2', label: 'Second Conditional' },
  { value: 'passive', label: 'Passive Voice' },
  { value: 'reported', label: 'Reported Speech' },
  { value: 'modal_verbs', label: 'Modal Verbs (can, must, should…)' },
];
