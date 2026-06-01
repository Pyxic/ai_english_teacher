import { Link } from 'react-router-dom';

import { Button } from '@/components/ui/Button';
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from '@/components/ui/Card';
import { routePaths } from '@/routes/paths';

export function NotFoundPage() {
  return (
    <div className="flex min-h-[50vh] items-center justify-center">
      <Card className="w-full max-w-lg">
        <CardHeader>
          <CardTitle>Page not found</CardTitle>
          <CardDescription>The requested route does not exist.</CardDescription>
        </CardHeader>
        <CardContent>
          <Button asChild>
            <Link to={routePaths.home}>Go back to the dashboard</Link>
          </Button>
        </CardContent>
      </Card>
    </div>
  );
}
