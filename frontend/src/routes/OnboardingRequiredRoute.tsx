import { Navigate, Outlet } from 'react-router-dom';

import { useAuth } from '@/hooks/useAuth';
import { routePaths } from '@/routes/paths';

export function OnboardingRequiredRoute() {
  const { user } = useAuth();
  const isOnboarded = Boolean(user?.profile?.onboarding_done);

  if (!isOnboarded) {
    return <Navigate to={routePaths.onboarding} replace />;
  }

  return <Outlet />;
}
