import type { FormEvent } from 'react';
import { useState } from 'react';

import { Link, useNavigate } from 'react-router-dom';

import { Alert, AlertDescription, AlertTitle } from '@/components/ui/Alert';
import { Button } from '@/components/ui/Button';
import { Input } from '@/components/ui/Input';
import { Label } from '@/components/ui/Label';
import { useAuth } from '@/hooks/useAuth';
import { useDocumentTitle } from '@/hooks/useDocumentTitle';
import { AuthPageLayout } from '@/pages/auth/AuthPageLayout';
import { routePaths } from '@/routes/paths';

export function RegisterPage() {
  useDocumentTitle('Create account');

  const navigate = useNavigate();
  const { register } = useAuth();

  const [firstName, setFirstName] = useState('');
  const [lastName, setLastName] = useState('');
  const [email, setEmail] = useState('');
  const [password, setPassword] = useState('');
  const [confirmPassword, setConfirmPassword] = useState('');
  const [errorMessage, setErrorMessage] = useState<string | null>(null);
  const [isSubmitting, setIsSubmitting] = useState(false);

  const handleSubmit = async (event: FormEvent<HTMLFormElement>) => {
    event.preventDefault();

    if (password !== confirmPassword) {
      setErrorMessage('Passwords do not match.');
      return;
    }

    setErrorMessage(null);
    setIsSubmitting(true);

    try {
      await register({
        first_name: firstName,
        last_name: lastName,
        email,
        password,
      });
      navigate(routePaths.dashboard, { replace: true });
    } catch (error) {
      setErrorMessage(error instanceof Error ? error.message : 'Unable to create account.');
    } finally {
      setIsSubmitting(false);
    }
  };

  return (
    <AuthPageLayout
      badge="Create your account"
      title="Start speaking with AlexAI today"
      description="Create an account and jump directly into guided AI English speaking practice."
      footer={
        <span>
          Already have an account?{' '}
          <Link className="font-medium text-primary hover:text-primary/90" to={routePaths.login}>
            Sign in here
          </Link>
        </span>
      }
    >
      <div className="space-y-6">
        <div className="space-y-2">
          <h2 className="text-2xl font-semibold tracking-tight">Create free account</h2>
          <p className="text-sm leading-6 text-muted-foreground">We only need a few details to prepare your first lesson.</p>
        </div>

        <form className="space-y-5" onSubmit={handleSubmit}>
          <div className="grid gap-5 sm:grid-cols-2">
            <div className="space-y-2">
              <Label htmlFor="register-first-name">First name</Label>
              <Input
                id="register-first-name"
                autoComplete="given-name"
                className="h-12 rounded-xl bg-background"
                name="firstName"
                onChange={(event) => setFirstName(event.target.value)}
                placeholder="Alex"
                required
                value={firstName}
              />
            </div>
            <div className="space-y-2">
              <Label htmlFor="register-last-name">Last name</Label>
              <Input
                id="register-last-name"
                autoComplete="family-name"
                className="h-12 rounded-xl bg-background"
                name="lastName"
                onChange={(event) => setLastName(event.target.value)}
                placeholder="Kalita"
                required
                value={lastName}
              />
            </div>
          </div>

          <div className="space-y-2">
            <Label htmlFor="register-email">Email</Label>
            <Input
              id="register-email"
              autoComplete="email"
              className="h-12 rounded-xl bg-background"
              name="email"
              onChange={(event) => setEmail(event.target.value)}
              placeholder="you@example.com"
              required
              type="email"
              value={email}
            />
          </div>

          <div className="grid gap-5 sm:grid-cols-2">
            <div className="space-y-2">
              <Label htmlFor="register-password">Password</Label>
              <Input
                id="register-password"
                autoComplete="new-password"
                className="h-12 rounded-xl bg-background"
                name="password"
                onChange={(event) => setPassword(event.target.value)}
                placeholder="Create a strong password"
                required
                type="password"
                value={password}
              />
            </div>
            <div className="space-y-2">
              <Label htmlFor="register-confirm-password">Confirm password</Label>
              <Input
                id="register-confirm-password"
                autoComplete="new-password"
                className="h-12 rounded-xl bg-background"
                name="confirmPassword"
                onChange={(event) => setConfirmPassword(event.target.value)}
                placeholder="Repeat your password"
                required
                type="password"
                value={confirmPassword}
              />
            </div>
          </div>

          {errorMessage ? (
            <Alert variant="destructive">
              <AlertTitle>Registration failed</AlertTitle>
              <AlertDescription>{errorMessage}</AlertDescription>
            </Alert>
          ) : null}

          <Button className="h-12 w-full text-base" disabled={isSubmitting} size="lg" type="submit">
            {isSubmitting ? 'Creating account...' : 'Create account'}
          </Button>
        </form>
      </div>
    </AuthPageLayout>
  );
}
