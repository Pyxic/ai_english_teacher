import { createBrowserRouter } from 'react-router-dom';

import { AppShell } from '@/components/layout/AppShell';
import { LoginPage } from '@/pages/auth/LoginPage';
import { RegisterPage } from '@/pages/auth/RegisterPage';
import { DashboardPage } from '@/pages/dashboard/DashboardPage';
import { LandingPage } from '@/pages/landing/LandingPage';
import { LessonReportPage } from '@/pages/lesson-report/LessonReportPage';
import { LessonVoiceSessionPage } from '@/pages/lesson-voice-session/LessonVoiceSessionPage';
import { NotFoundPage } from '@/pages/not-found/NotFoundPage';
import { OnboardingPage } from '@/pages/onboarding/OnboardingPage';
import { ProfilePage } from '@/pages/profile/ProfilePage';
import { RouteErrorPage } from '@/pages/route-error/RouteErrorPage';
import { VocabularyBankPage } from '@/pages/vocabulary-bank/VocabularyBankPage';
import { GuestOnlyRoute } from '@/routes/GuestOnlyRoute';
import { OnboardingPendingRoute } from '@/routes/OnboardingPendingRoute';
import { OnboardingRequiredRoute } from '@/routes/OnboardingRequiredRoute';
import { ProtectedRoute } from '@/routes/ProtectedRoute';

export const appRouter = createBrowserRouter([
  {
    path: '/',
    element: <LandingPage />,
    errorElement: <RouteErrorPage />,
  },
  {
    element: <GuestOnlyRoute />,
    errorElement: <RouteErrorPage />,
    children: [
      {
        path: 'login',
        element: <LoginPage />,
      },
      {
        path: 'register',
        element: <RegisterPage />,
      },
    ],
  },
  {
    element: <ProtectedRoute />,
    errorElement: <RouteErrorPage />,
    children: [
      {
        path: 'app',
        element: <AppShell />,
        children: [
          {
            element: <OnboardingPendingRoute />,
            children: [
              {
                path: 'onboarding',
                element: <OnboardingPage />,
              },
            ],
          },
          {
            element: <OnboardingRequiredRoute />,
            children: [
              {
                index: true,
                element: <DashboardPage />,
              },
              {
                path: 'lessons/:lessonId',
                element: <LessonReportPage />,
              },
              {
                path: 'lessons/:lessonId/live',
                element: <LessonVoiceSessionPage />,
              },
              {
                path: 'lessons/:lessonId/report',
                element: <LessonReportPage />,
              },
              {
                path: 'vocabulary',
                element: <VocabularyBankPage />,
              },
              {
                path: 'profile',
                element: <ProfilePage />,
              },
            ],
          },
        ],
      },
    ],
  },
  {
    path: '*',
    element: <NotFoundPage />,
    errorElement: <RouteErrorPage />,
  },
]);
