import { LoaderCircle } from 'lucide-react';
import { Navigate, Outlet } from 'react-router-dom';

import { useAuth } from '@/hooks/useAuth';
import { routePaths } from '@/routes/paths';

export function GuestOnlyRoute() {
  const { isAuthenticated, isReady } = useAuth();

  if (!isReady) {
    return (
      <div className="flex min-h-screen items-center justify-center bg-background text-foreground">
        <div className="flex items-center gap-3 rounded-xl border border-border bg-card px-5 py-4 text-sm text-muted-foreground">
          <LoaderCircle className="h-4 w-4 animate-spin text-primary" />
          Preparing authentication...
        </div>
      </div>
    );
  }

  if (isAuthenticated) {
    return <Navigate to={routePaths.dashboard} replace />;
  }

  return <Outlet />;
}
