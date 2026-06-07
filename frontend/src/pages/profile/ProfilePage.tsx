import { useEffect, useMemo, useState } from 'react';

import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query';
import { AlertCircle, LoaderCircle, RefreshCw, Save } from 'lucide-react';

import { Alert, AlertDescription, AlertTitle } from '@/components/ui/Alert';
import { Badge } from '@/components/ui/Badge';
import { Button } from '@/components/ui/Button';
import { Card, CardContent, CardHeader, CardTitle } from '@/components/ui/Card';
import {
  Dialog,
  DialogContent,
  DialogDescription,
  DialogFooter,
  DialogHeader,
  DialogTitle,
} from '@/components/ui/Dialog';
import { Label } from '@/components/ui/Label';
import { Loader } from '@/components/ui/Loader';
import { Separator } from '@/components/ui/Separator';
import { Textarea } from '@/components/ui/Textarea';
import { useDocumentTitle } from '@/hooks/useDocumentTitle';
import { cn } from '@/lib/utils';
import { LanguageSelect } from '@/pages/onboarding/LanguageSelect';
import { SelectableTile } from '@/pages/onboarding/SelectableTile';
import {
  goalOptions,
  interestOptions,
  knownGrammarOptions,
  lessonDurationOptions,
  levelConfidenceOptions,
  levelOptions,
  nativeLanguageOptions,
  studyFrequencyOptions,
  weakAreaOptions,
} from '@/pages/onboarding/options';
import { getProfile, updateProfile } from '@/services/users.service';
import {
  isProfileFormDirty,
  type ProfileFormState,
  toProfileFormState,
  toProfileUpdatePayload,
} from '@/pages/profile/profileForm';
import { useUnsavedProfileGuard } from '@/pages/profile/useUnsavedProfileGuard';

const profileQueryKey = ['profile'] as const;

function toggle<T>(list: T[], value: T, max?: number): T[] {
  if (list.includes(value)) {
    return list.filter((item) => item !== value);
  }
  if (max && list.length >= max) {
    return list;
  }
  return [...list, value];
}

function getErrorMessage(error: unknown) {
  return error instanceof Error ? error.message : 'Profile is unavailable.';
}

export function ProfilePage() {
  useDocumentTitle('Profile Settings');

  const queryClient = useQueryClient();
  const [form, setForm] = useState<ProfileFormState | null>(null);
  const [savedForm, setSavedForm] = useState<ProfileFormState | null>(null);
  const [saveError, setSaveError] = useState<string | null>(null);
  const [savedMessage, setSavedMessage] = useState<string | null>(null);

  const profileQuery = useQuery({
    queryKey: profileQueryKey,
    queryFn: getProfile,
  });

  useEffect(() => {
    if (profileQuery.data) {
      const nextForm = toProfileFormState(profileQuery.data);
      setForm(nextForm);
      setSavedForm(nextForm);
      setSaveError(null);
    }
  }, [profileQuery.data]);

  const saveMutation = useMutation({
    mutationFn: updateProfile,
    onSuccess: (profile) => {
      const nextForm = toProfileFormState(profile);
      queryClient.setQueryData(profileQueryKey, profile);
      setForm(nextForm);
      setSavedForm(nextForm);
      setSaveError(null);
      setSavedMessage('Profile saved.');
    },
    onError: (error) => {
      setSavedMessage(null);
      setSaveError(getErrorMessage(error));
    },
  });

  const isValid = useMemo(() => {
    if (!form) {
      return false;
    }
    return form.interests.length >= 1 && form.weak_areas.length >= 1 && form.notes.length <= 300;
  }, [form]);

  const handleSave = () => {
    if (!form || !isValid) {
      setSaveError('Select at least one interest and one weak area before saving.');
      return;
    }
    setSaveError(null);
    setSavedMessage(null);
    saveMutation.mutate(toProfileUpdatePayload(form));
  };

  const isDirty = Boolean(form && savedForm && isProfileFormDirty(form, savedForm));
  const navigationBlocker = useUnsavedProfileGuard(isDirty);

  if (profileQuery.isLoading || !form) {
    return (
      <div className="py-6">
        <Loader />
      </div>
    );
  }

  if (profileQuery.isError) {
    return (
      <Alert variant="destructive">
        <AlertCircle className="h-4 w-4" />
        <AlertTitle>Profile unavailable</AlertTitle>
        <AlertDescription className="flex flex-col gap-4 sm:flex-row sm:items-center sm:justify-between">
          <span>{getErrorMessage(profileQuery.error)}</span>
          <Button onClick={() => void profileQuery.refetch()} size="sm" variant="secondary">
            <RefreshCw className="h-4 w-4" />
            Retry
          </Button>
        </AlertDescription>
      </Alert>
    );
  }

  return (
    <div className="space-y-8 pb-28">
      <Dialog
        open={navigationBlocker.state === 'blocked'}
        onOpenChange={(open) => {
          if (!open && navigationBlocker.state === 'blocked') {
            navigationBlocker.reset();
          }
        }}
      >
        <DialogContent>
          <DialogHeader>
            <DialogTitle>Leave without saving?</DialogTitle>
            <DialogDescription>Your profile changes will be lost if you leave this page.</DialogDescription>
          </DialogHeader>
          <DialogFooter>
            <Button
              onClick={() => {
                if (navigationBlocker.state === 'blocked') {
                  navigationBlocker.reset();
                }
              }}
              type="button"
              variant="secondary"
            >
              Keep editing
            </Button>
            <Button
              onClick={() => {
                if (navigationBlocker.state === 'blocked') {
                  navigationBlocker.proceed();
                }
              }}
              type="button"
              variant="destructive"
            >
              Leave without saving
            </Button>
          </DialogFooter>
        </DialogContent>
      </Dialog>

      <section className="rounded-xl border border-border bg-card p-6">
        <div className="flex flex-col gap-4 lg:flex-row lg:items-end lg:justify-between">
          <div className="space-y-3">
            <Badge className="w-fit" variant="secondary">
              Profile
            </Badge>
            <div className="space-y-2">
              <h1 className="text-3xl font-semibold tracking-tight">Learning Profile</h1>
              <p className="max-w-2xl text-sm leading-6 text-muted-foreground">
                Keep your goals, level, lesson preferences, and focus areas current.
              </p>
            </div>
          </div>
          <Button onClick={handleSave} disabled={!isValid || saveMutation.isPending} type="button">
            {saveMutation.isPending ? <LoaderCircle className="h-4 w-4 animate-spin" /> : <Save className="h-4 w-4" />}
            Save changes
          </Button>
        </div>
      </section>

      {saveError ? (
        <Alert variant="destructive">
          <AlertCircle className="h-4 w-4" />
          <AlertTitle>Could not save profile</AlertTitle>
          <AlertDescription>{saveError}</AlertDescription>
        </Alert>
      ) : null}

      {savedMessage ? (
        <Alert>
          <AlertTitle>{savedMessage}</AlertTitle>
          <AlertDescription>Your next lessons will use the updated preferences.</AlertDescription>
        </Alert>
      ) : null}

      <Card className="border-border bg-card shadow-none">
        <CardHeader>
          <CardTitle>Goal and cadence</CardTitle>
        </CardHeader>
        <CardContent className="space-y-8">
          <div className="space-y-3">
            <Label className="text-sm font-medium text-foreground">Learning goal</Label>
            <div className="grid gap-3 sm:grid-cols-2">
              {goalOptions.map((option) => (
                <SelectableTile
                  key={option.value}
                  emoji={option.emoji}
                  selected={form.goal === option.value}
                  title={option.label}
                  description={option.description}
                  onClick={() => setForm((prev) => (prev ? { ...prev, goal: option.value } : prev))}
                />
              ))}
            </div>
          </div>

          <Separator className="bg-border" />

          <div className="grid gap-6 lg:grid-cols-2">
            <div className="space-y-3">
              <Label className="text-sm font-medium text-foreground">Study frequency</Label>
              <div className="grid gap-3">
                {studyFrequencyOptions.map((option) => (
                  <SelectableTile
                    key={option.value}
                    selected={form.study_frequency === option.value}
                    title={option.label}
                    onClick={() => setForm((prev) => (prev ? { ...prev, study_frequency: option.value } : prev))}
                  />
                ))}
              </div>
            </div>
            <div className="space-y-3">
              <Label className="text-sm font-medium text-foreground">Lesson length</Label>
              <div className="grid gap-3">
                {lessonDurationOptions.map((option) => (
                  <SelectableTile
                    key={option.value}
                    selected={form.lesson_duration === option.value}
                    title={option.label}
                    description={option.description}
                    onClick={() => setForm((prev) => (prev ? { ...prev, lesson_duration: option.value } : prev))}
                  />
                ))}
              </div>
            </div>
          </div>
        </CardContent>
      </Card>

      <Card className="border-border bg-card shadow-none">
        <CardHeader>
          <CardTitle>Level and language</CardTitle>
        </CardHeader>
        <CardContent className="space-y-8">
          <div className="space-y-3">
            <Label className="text-sm font-medium text-foreground">English level</Label>
            <div className="grid gap-3">
              {levelOptions.map((option) => (
                <SelectableTile
                  key={option.value}
                  selected={form.level === option.value}
                  title={option.label}
                  description={option.description}
                  onClick={() => setForm((prev) => (prev ? { ...prev, level: option.value } : prev))}
                />
              ))}
            </div>
          </div>

          <Separator className="bg-border" />

          <div className="grid gap-6 lg:grid-cols-2">
            <div className="space-y-3">
              <Label className="text-sm font-medium text-foreground">Level confidence</Label>
              <div className="grid gap-3">
                {levelConfidenceOptions.map((option) => (
                  <SelectableTile
                    key={option.value}
                    selected={form.level_confidence === option.value}
                    title={option.label}
                    onClick={() => setForm((prev) => (prev ? { ...prev, level_confidence: option.value } : prev))}
                  />
                ))}
              </div>
            </div>
            <div className="space-y-3">
              <Label htmlFor="profile-native-language" className="text-sm font-medium text-foreground">
                Native language
              </Label>
              <LanguageSelect
                id="profile-native-language"
                value={form.native_language}
                options={nativeLanguageOptions}
                onChange={(value) => setForm((prev) => (prev ? { ...prev, native_language: value } : prev))}
              />
            </div>
          </div>
        </CardContent>
      </Card>

      <Card className="border-border bg-card shadow-none">
        <CardHeader>
          <CardTitle>Focus areas</CardTitle>
        </CardHeader>
        <CardContent className="space-y-8">
          <div className="space-y-3">
            <div className="flex items-center justify-between">
              <Label className="text-sm font-medium text-foreground">Interests</Label>
              <span className="text-xs text-muted-foreground">{form.interests.length}/5 selected</span>
            </div>
            <div className="grid gap-3 sm:grid-cols-2 lg:grid-cols-3">
              {interestOptions.map((option) => (
                <SelectableTile
                  key={option.value}
                  multi
                  emoji={option.emoji}
                  selected={form.interests.includes(option.value)}
                  title={option.label}
                  onClick={() =>
                    setForm((prev) =>
                      prev ? { ...prev, interests: toggle(prev.interests, option.value, 5) } : prev,
                    )
                  }
                />
              ))}
            </div>
          </div>

          <Separator className="bg-border" />

          <div className="space-y-3">
            <div className="flex items-center justify-between">
              <Label className="text-sm font-medium text-foreground">Weak areas</Label>
              <span className="text-xs text-muted-foreground">{form.weak_areas.length}/4 selected</span>
            </div>
            <div className="grid gap-3 sm:grid-cols-2">
              {weakAreaOptions.map((option) => (
                <SelectableTile
                  key={option.value}
                  multi
                  selected={form.weak_areas.includes(option.value)}
                  title={option.label}
                  description={option.description}
                  onClick={() =>
                    setForm((prev) =>
                      prev ? { ...prev, weak_areas: toggle(prev.weak_areas, option.value, 4) } : prev,
                    )
                  }
                />
              ))}
            </div>
          </div>
        </CardContent>
      </Card>

      <Card className="border-border bg-card shadow-none">
        <CardHeader>
          <CardTitle>Grammar and notes</CardTitle>
        </CardHeader>
        <CardContent className="space-y-8">
          <div className="space-y-3">
            <Label className="text-sm font-medium text-foreground">Known grammar</Label>
            <div className="grid gap-3 sm:grid-cols-2 lg:grid-cols-3">
              {knownGrammarOptions.map((option) => (
                <SelectableTile
                  key={option.value}
                  multi
                  selected={form.known_grammar.includes(option.value)}
                  title={option.label}
                  onClick={() =>
                    setForm((prev) =>
                      prev ? { ...prev, known_grammar: toggle(prev.known_grammar, option.value) } : prev,
                    )
                  }
                />
              ))}
            </div>
          </div>

          <Separator className="bg-border" />

          <div className="space-y-3">
            <Label htmlFor="profile-notes" className="text-sm font-medium text-foreground">
              Notes
            </Label>
            <Textarea
              id="profile-notes"
              value={form.notes}
              onChange={(event) => {
                setSavedMessage(null);
                setForm((prev) => (prev ? { ...prev, notes: event.target.value.slice(0, 300) } : prev));
              }}
              placeholder="Current focus, deadline, exam date, or context for the agent."
              className="min-h-[120px] rounded-xl bg-background"
            />
            <div
              className={cn(
                'flex justify-end text-xs',
                form.notes.length > 300 ? 'text-destructive' : 'text-muted-foreground',
              )}
            >
              {form.notes.length}/300
            </div>
          </div>
        </CardContent>
      </Card>

      <div className="fixed inset-x-4 bottom-4 z-30 mx-auto max-w-7xl rounded-xl border border-border bg-background/95 p-3 shadow-lg backdrop-blur supports-[backdrop-filter]:bg-background/80">
        <div className="flex flex-col gap-3 sm:flex-row sm:items-center sm:justify-between">
          <div className="min-w-0 space-y-1">
            <p className="text-sm font-medium text-foreground">
              {saveMutation.isPending ? 'Saving profile...' : savedMessage ?? 'Profile changes'}
            </p>
            <p className="text-xs text-muted-foreground">
              {isValid ? 'Save changes without scrolling back to the top.' : 'Select at least one interest and one weak area before saving.'}
            </p>
          </div>
          <Button
            className="w-full sm:w-auto"
            onClick={handleSave}
            disabled={!isValid || saveMutation.isPending}
            type="button"
          >
            {saveMutation.isPending ? <LoaderCircle className="h-4 w-4 animate-spin" /> : <Save className="h-4 w-4" />}
            Save changes
          </Button>
        </div>
      </div>
    </div>
  );
}
