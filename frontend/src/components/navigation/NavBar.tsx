import { NavLink } from 'react-router-dom';

import { buttonVariants } from '@/components/ui/Button';
import { useAuth } from '@/hooks/useAuth';
import { cn } from '@/lib/utils';
import { routePaths } from '@/routes/paths';

const links = [
  { to: routePaths.dashboard, label: 'Dashboard', end: true },
  { to: routePaths.vocabulary, label: 'Vocabulary', end: true },
  { to: routePaths.profile, label: 'Profile', end: true },
];

export function NavBar() {
  const { logout, user } = useAuth();
  const isOnboarded = Boolean(user?.profile?.onboarding_done);

  return (
    <nav className="flex flex-wrap items-center gap-2" aria-label="Main navigation">
      {isOnboarded
        ? links.map((link) => (
        <NavLink
          key={link.to}
          to={link.to}
          end={link.end}
          className={({ isActive }) =>
            cn(buttonVariants({ variant: isActive ? 'default' : 'ghost', size: 'sm' }), 'justify-start')
          }
        >
          {link.label}
          </NavLink>
        ))
        : null}
      <button className={cn(buttonVariants({ variant: 'ghost', size: 'sm' }), 'justify-start')} onClick={() => void logout()} type="button">
        Logout
      </button>
    </nav>
  );
}
