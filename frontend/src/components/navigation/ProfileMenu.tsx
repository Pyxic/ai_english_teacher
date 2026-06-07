import { useState } from 'react';
import { Link } from 'react-router-dom';

import { ChevronDown, LogOut, Settings } from 'lucide-react';

import { buttonVariants } from '@/components/ui/Button';
import { cn } from '@/lib/utils';
import { routePaths } from '@/routes/paths';

interface ProfileMenuProps {
  firstName?: string;
  lastName?: string;
  onLogout: () => void;
}

export function ProfileMenu({ firstName, lastName, onLogout }: ProfileMenuProps) {
  const [isOpen, setIsOpen] = useState(false);
  const fullName = [firstName, lastName].filter(Boolean).join(' ') || 'Profile';
  const initials = [firstName, lastName]
    .filter(Boolean)
    .map((value) => value?.[0])
    .join('')
    .toUpperCase() || 'P';

  return (
    <details
      className="group relative"
      onToggle={(event) => setIsOpen(event.currentTarget.open)}
      open={isOpen}
    >
      <summary
        className={cn(
          buttonVariants({ variant: 'outline', size: 'sm' }),
          'cursor-pointer list-none gap-2 [&::-webkit-details-marker]:hidden',
        )}
      >
        <span className="grid h-6 w-6 place-items-center rounded-full bg-primary/15 text-[10px] font-semibold text-primary">
          {initials}
        </span>
        <span className="max-w-36 truncate">{fullName}</span>
        <ChevronDown className="h-3.5 w-3.5 transition-transform group-open:rotate-180" />
      </summary>

      <div className="absolute right-0 z-20 mt-2 grid min-w-52 gap-1 rounded-lg border border-border bg-card p-2">
        <Link
          className={cn(buttonVariants({ variant: 'ghost', size: 'sm' }), 'justify-start')}
          onClick={() => setIsOpen(false)}
          to={routePaths.profile}
        >
          <Settings className="h-4 w-4" />
          Profile settings
        </Link>
        <button
          className={cn(buttonVariants({ variant: 'ghost', size: 'sm' }), 'justify-start text-destructive hover:text-destructive')}
          onClick={() => {
            setIsOpen(false);
            onLogout();
          }}
          type="button"
        >
          <LogOut className="h-4 w-4" />
          Log out
        </button>
      </div>
    </details>
  );
}
