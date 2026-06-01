import { HeartPulse, Layers3 } from 'lucide-react';

import { Alert, AlertDescription, AlertTitle } from '@/components/ui/Alert';
import { Badge } from '@/components/ui/Badge';
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from '@/components/ui/Card';
import { Skeleton } from '@/components/ui/Skeleton';
import { useDocumentTitle } from '@/hooks/useDocumentTitle';
import { useHealthQuery } from '@/hooks/useHealthQuery';
import { API_BASE_URL } from '@/utils/env';

const structureItems = ['src/app', 'src/routes', 'src/components', 'src/pages', 'src/services', 'src/hooks', 'src/types', 'src/utils'];

export function HomePage() {
  useDocumentTitle('Overview');

  const healthQuery = useHealthQuery();

  return (
    <div className="space-y-8">
      <section className="rounded-3xl border bg-gradient-to-br from-background via-background to-muted/40 p-8 shadow-sm">
        <div className="max-w-3xl space-y-4">
          <div className="flex flex-wrap items-center gap-2">
            <Badge variant="secondary">React + TypeScript + Vite</Badge>
            <Badge variant="outline">shadcn/ui</Badge>
            <Badge variant="outline">FastAPI integration</Badge>
          </div>
          <div className="space-y-2">
            <h2 className="text-3xl font-semibold tracking-tight sm:text-4xl">Frontend foundation aligned with the current FastAPI backend</h2>
            <p className="text-base text-muted-foreground sm:text-lg">
              The workspace now uses a shadcn/ui-first component strategy: route modules, typed services, reusable UI primitives,
              and feature pages designed for scaling.
            </p>
          </div>
        </div>
      </section>

      <div className="grid gap-6 lg:grid-cols-2">
        <Card>
          <CardHeader>
            <div className="flex items-center gap-2 text-muted-foreground">
              <HeartPulse className="h-4 w-4" />
              <span className="text-sm font-medium">Monitoring</span>
            </div>
            <CardTitle>Backend health</CardTitle>
            <CardDescription>Uses `GET /api/health` from the existing FastAPI app.</CardDescription>
          </CardHeader>
          <CardContent className="space-y-4">
            {healthQuery.isLoading ? <Skeleton className="h-6 w-28" /> : null}
            {healthQuery.isError ? (
              <Alert variant="destructive">
                <AlertTitle>Backend unavailable</AlertTitle>
                <AlertDescription>{healthQuery.error.message}</AlertDescription>
              </Alert>
            ) : null}
            {healthQuery.data ? <Badge variant="success">Healthy</Badge> : null}
            <div className="rounded-lg bg-muted p-3 text-sm text-muted-foreground">
              API base URL: <code className="font-mono text-foreground">{API_BASE_URL}</code>
            </div>
          </CardContent>
        </Card>

        <Card>
          <CardHeader>
            <div className="flex items-center gap-2 text-muted-foreground">
              <Layers3 className="h-4 w-4" />
              <span className="text-sm font-medium">Architecture</span>
            </div>
            <CardTitle>Project structure</CardTitle>
            <CardDescription>Prepared for scaling by routes, pages, hooks, services, and types.</CardDescription>
          </CardHeader>
          <CardContent>
            <div className="flex flex-wrap gap-2">
              {structureItems.map((item) => (
                <Badge key={item} variant="outline">
                  {item}
                </Badge>
              ))}
            </div>
          </CardContent>
        </Card>
      </div>

    </div>
  );
}
