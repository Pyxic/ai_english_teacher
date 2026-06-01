import { Outlet } from 'react-router-dom';

import { NavBar } from '@/components/navigation/NavBar';
import { Separator } from '@/components/ui/Separator';
import { useAuth } from '@/hooks/useAuth';

export function AppShell() {
  const { user } = useAuth();

  return (
    <div className="min-h-screen bg-background text-foreground">
      <header className="sticky top-0 z-10 border-b border-border bg-background/90 backdrop-blur supports-[backdrop-filter]:bg-background/70">
        <div className="mx-auto flex w-full max-w-7xl flex-col gap-4 px-4 py-5 sm:px-6 lg:flex-row lg:items-center lg:justify-between lg:px-8">
          <div className="space-y-1">
            <p className="text-sm font-medium text-primary">AlexAI workspace</p>
            <p className="text-sm text-muted-foreground">
              {user?.first_name} {user?.last_name}
            </p>
          </div>
          <NavBar />
        </div>
      </header>

      <main className="mx-auto flex w-full max-w-7xl flex-col gap-8 px-4 py-8 sm:px-6 lg:px-8">
        <Separator className="bg-border" />
        <Outlet />
      </main>
    </div>
  );
}
