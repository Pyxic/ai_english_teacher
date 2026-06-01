import { Badge } from '@/components/ui/Badge';

type StatusTone = 'success' | 'error' | 'neutral';

interface StatusBadgeProps {
  children: string;
  tone?: StatusTone;
}

export function StatusBadge({ children, tone = 'neutral' }: StatusBadgeProps) {
  const variant = tone === 'success' ? 'success' : tone === 'error' ? 'destructive' : 'secondary';

  return <Badge variant={variant}>{children}</Badge>;
}
