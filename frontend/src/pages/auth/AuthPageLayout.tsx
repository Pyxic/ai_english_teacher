import type { ReactNode } from 'react';

import { Link } from 'react-router-dom';

import { ArrowRight, CheckCircle2 } from 'lucide-react';

import { Badge } from '@/components/ui/Badge';
import { Card, CardContent } from '@/components/ui/Card';
import { routePaths } from '@/routes/paths';

interface AuthPageLayoutProps {
  badge: string;
  title: string;
  description: string;
  children: ReactNode;
  footer: ReactNode;
}

const valuePoints = [
  'Voice practice whenever you have time',
  'Instant grammar feedback while you speak',
  'Focused lessons with clear next steps',
];

export function AuthPageLayout({ badge, title, description, children, footer }: AuthPageLayoutProps) {
  return (
    <div className="min-h-screen bg-background px-4 py-6 text-foreground sm:px-6 lg:px-8">
      <div className="mx-auto flex w-full max-w-6xl items-center justify-between py-4">
        <Link className="flex items-center gap-3" to={routePaths.home}>
          <div className="grid h-10 w-10 place-items-center rounded-xl bg-primary text-sm font-bold text-primary-foreground">A</div>
          <div>
            <div className="text-sm font-semibold tracking-wide text-foreground">AlexAI</div>
            <div className="text-xs text-muted-foreground">AI English speaking tutor</div>
          </div>
        </Link>
        <Link className="text-sm text-muted-foreground hover:text-foreground" to={routePaths.home}>
          Back to landing
        </Link>
      </div>

      <div className="mx-auto grid w-full max-w-6xl gap-8 py-8 lg:grid-cols-[minmax(0,1.1fr)_480px] lg:items-stretch">
        <section className="flex flex-col justify-between rounded-[28px] border border-border bg-[linear-gradient(180deg,rgba(30,45,68,0.95),rgba(12,20,36,0.98))] p-8 sm:p-10">
          <div className="space-y-6">
            <Badge className="rounded-full bg-primary/15 px-3 py-1 text-primary hover:bg-primary/20" variant="outline">
              {badge}
            </Badge>
            <div className="space-y-4">
              <h1 className="max-w-xl text-4xl font-bold tracking-tight sm:text-5xl">{title}</h1>
              <p className="max-w-2xl text-base leading-7 text-muted-foreground sm:text-lg">{description}</p>
            </div>
            <div className="grid gap-4 sm:grid-cols-3">
              {valuePoints.map((item) => (
                <Card className="border-border bg-card/60 shadow-none" key={item}>
                  <CardContent className="flex h-full items-start gap-3 p-4">
                    <CheckCircle2 className="mt-0.5 h-4 w-4 shrink-0 text-emerald-400" />
                    <p className="text-sm leading-6 text-secondary-foreground">{item}</p>
                  </CardContent>
                </Card>
              ))}
            </div>
          </div>

          <div className="mt-8 flex items-center gap-2 text-sm text-muted-foreground">
            <span>Voice lessons, AI corrections, and plan-based practice.</span>
            <ArrowRight className="h-4 w-4 text-primary" />
          </div>
        </section>

        <section className="rounded-[28px] border border-border bg-card p-6 shadow-none sm:p-8">
          {children}
          <div className="mt-6 border-t border-border pt-6 text-sm text-muted-foreground">{footer}</div>
        </section>
      </div>
    </div>
  );
}
