import type { ButtonHTMLAttributes, ReactNode } from 'react';

import { Check } from 'lucide-react';

import { cn } from '@/lib/utils';

interface SelectableTileProps extends Omit<ButtonHTMLAttributes<HTMLButtonElement>, 'children' | 'title'> {
  selected: boolean;
  title: ReactNode;
  description?: ReactNode;
  emoji?: string;
  multi?: boolean;
}

export function SelectableTile({ selected, title, description, emoji, multi, className, ...props }: SelectableTileProps) {
  return (
    <button
      type="button"
      role={multi ? 'checkbox' : 'radio'}
      aria-checked={selected}
      className={cn(
        'group relative flex w-full items-start gap-3 rounded-xl border bg-card p-4 text-left transition-colors hover:border-primary/60 hover:bg-card/80 focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-ring',
        selected ? 'border-primary bg-primary/10 ring-1 ring-primary/40' : 'border-border',
        className,
      )}
      {...props}
    >
      {emoji ? <span className="text-xl leading-none">{emoji}</span> : null}
      <div className="flex-1 space-y-1">
        <div className="text-sm font-medium text-foreground">{title}</div>
        {description ? <div className="text-xs leading-5 text-muted-foreground">{description}</div> : null}
      </div>
      <span
        className={cn(
          'mt-0.5 grid h-5 w-5 shrink-0 place-items-center rounded-full border transition-colors',
          selected ? 'border-primary bg-primary text-primary-foreground' : 'border-border text-transparent',
        )}
        aria-hidden
      >
        <Check className="h-3 w-3" />
      </span>
    </button>
  );
}
