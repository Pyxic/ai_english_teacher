import { Link } from 'react-router-dom';

import { ChevronDown, LogOut, Settings } from 'lucide-react';

import { Button } from '@/components/ui/Button';
import {
  DropdownMenu,
  DropdownMenuContent,
  DropdownMenuItem,
  DropdownMenuTrigger,
} from '@/components/ui/DropdownMenu';
import { cn } from '@/lib/utils';
import { routePaths } from '@/routes/paths';

interface ProfileMenuProps {
  firstName?: string;
  lastName?: string;
  onLogout: () => void;
}

export function ProfileMenu({ firstName, lastName, onLogout }: ProfileMenuProps) {
  const fullName = [firstName, lastName].filter(Boolean).join(' ') || 'Profile';
  const initials = [firstName, lastName]
    .filter(Boolean)
    .map((value) => value?.[0])
    .join('')
    .toUpperCase() || 'P';

  return (
    <DropdownMenu>
      <DropdownMenuTrigger asChild>
        <Button variant="outline" size="sm" className="gap-2">
          <span className="grid h-6 w-6 place-items-center rounded-full bg-primary/15 text-[10px] font-semibold text-primary">
            {initials}
          </span>
          <span className="max-w-36 truncate">{fullName}</span>
          <ChevronDown className="h-3.5 w-3.5" />
        </Button>
      </DropdownMenuTrigger>

      <DropdownMenuContent align="end" className="min-w-52">
        <DropdownMenuItem asChild>
          <Link to={routePaths.profile}>
            <Settings className="h-4 w-4" />
          Profile settings
          </Link>
        </DropdownMenuItem>
        <DropdownMenuItem
          className={cn('text-destructive focus:text-destructive')}
          onSelect={onLogout}
        >
          <LogOut className="h-4 w-4" />
          Log out
        </DropdownMenuItem>
      </DropdownMenuContent>
    </DropdownMenu>
  );
}
