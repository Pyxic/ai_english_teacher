export const routePaths = {
  home: '/',
  login: '/login',
  register: '/register',
  dashboard: '/app',
  onboarding: '/app/onboarding',
  profile: '/app/profile',
  vocabulary: '/app/vocabulary',
  lessonDetail: (lessonId: number | string) => `/app/lessons/${lessonId}`,
  lessonVoiceSession: (lessonId: number | string) => `/app/lessons/${lessonId}/live`,
  lessonReport: (lessonId: number | string) => `/app/lessons/${lessonId}/report`,
} as const;
