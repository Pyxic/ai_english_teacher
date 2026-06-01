import type { FormEvent } from 'react';
import { useMemo, useState } from 'react';

import { useNavigate } from 'react-router-dom';

import { ArrowLeft, ArrowRight, CheckCircle2, LoaderCircle } from 'lucide-react';

import { Alert, AlertDescription, AlertTitle } from '@/components/ui/Alert';
import { Badge } from '@/components/ui/Badge';
import { Button } from '@/components/ui/Button';
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from '@/components/ui/Card';
import { Label } from '@/components/ui/Label';
import { Separator } from '@/components/ui/Separator';
import { Textarea } from '@/components/ui/Textarea';
import { useAuth } from '@/hooks/useAuth';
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
import { routePaths } from '@/routes/paths';
import { completeOnboarding } from '@/services/users.service';
import type {
  GoalValue,
  InterestValue,
  KnownGrammarValue,
  LessonDurationValue,
  LevelConfidenceValue,
  LevelValue,
  NativeLanguageValue,
  OnboardingPayload,
  StudyFrequencyValue,
  WeakAreaValue,
} from '@/types/onboarding';

interface OnboardingFormState {
  goal: GoalValue | null;
  study_frequency: StudyFrequencyValue;
  lesson_duration: LessonDurationValue;
  native_language: NativeLanguageValue;
  level: LevelValue | null;
  level_confidence: LevelConfidenceValue | null;
  interests: InterestValue[];
  weak_areas: WeakAreaValue[];
  known_grammar: KnownGrammarValue[];
  notes: string;
}

const totalSteps = 4;

const stepTitles = [
  { title: 'Your goal', subtitle: 'How you want to use English and how often.' },
  { title: 'Your level', subtitle: 'A quick self-assessment so we calibrate lessons.' },
  { title: 'Focus areas', subtitle: 'Pick interests and what you want to improve.' },
  { title: 'Grammar & notes', subtitle: 'Tell us what you already know — and anything else.' },
];

const initialState: OnboardingFormState = {
  goal: null,
  study_frequency: '3x_week',
  lesson_duration: '30min',
  native_language: 'uk',
  level: null,
  level_confidence: null,
  interests: [],
  weak_areas: [],
  known_grammar: [],
  notes: '',
};

function toggle<T>(list: T[], value: T, max?: number): T[] {
  if (list.includes(value)) {
    return list.filter((item) => item !== value);
  }
  if (max && list.length >= max) {
    return list;
  }
  return [...list, value];
}

export function OnboardingPage() {
  useDocumentTitle('Onboarding');

  const navigate = useNavigate();
  const { user, refreshUser } = useAuth();

  const [step, setStep] = useState(0);
  const [form, setForm] = useState<OnboardingFormState>(initialState);
  const [errorMessage, setErrorMessage] = useState<string | null>(null);
  const [isSubmitting, setIsSubmitting] = useState(false);

  const stepValid = useMemo(() => {
    switch (step) {
      case 0:
        return Boolean(form.goal);
      case 1:
        return Boolean(form.level && form.level_confidence);
      case 2:
        return form.interests.length >= 1 && form.weak_areas.length >= 1;
      case 3:
        return true;
      default:
        return false;
    }
  }, [form, step]);

  const handleNext = () => {
    if (!stepValid) {
      return;
    }
    setErrorMessage(null);
    setStep((current) => Math.min(current + 1, totalSteps - 1));
  };

  const handleBack = () => {
    setErrorMessage(null);
    setStep((current) => Math.max(current - 1, 0));
  };

  const handleSubmit = async (event: FormEvent<HTMLFormElement>) => {
    event.preventDefault();

    if (!form.goal || !form.level || !form.level_confidence) {
      setErrorMessage('Please fill in all required steps before finishing.');
      return;
    }
    if (form.interests.length === 0 || form.weak_areas.length === 0) {
      setErrorMessage('Please select at least one interest and one weak area.');
      return;
    }

    const payload: OnboardingPayload = {
      goal: form.goal,
      level: form.level,
      level_confidence: form.level_confidence,
      interests: form.interests,
      weak_areas: form.weak_areas,
      known_grammar: form.known_grammar,
      lesson_duration: form.lesson_duration,
      study_frequency: form.study_frequency,
      native_language: form.native_language,
      notes: form.notes.trim() ? form.notes.trim() : null,
    };

    setIsSubmitting(true);
    setErrorMessage(null);

    try {
      await completeOnboarding(payload);
      await refreshUser();
      navigate(routePaths.dashboard, { replace: true });
    } catch (error) {
      setErrorMessage(error instanceof Error ? error.message : 'Could not save your onboarding answers.');
    } finally {
      setIsSubmitting(false);
    }
  };

  const progress = ((step + 1) / totalSteps) * 100;

  return (
    <div className="min-h-[calc(100vh-160px)] py-2">
      <form onSubmit={handleSubmit} className="space-y-8">
        <header className="space-y-4 rounded-[28px] border border-border bg-[linear-gradient(180deg,rgba(30,45,68,0.95),rgba(17,28,48,0.95))] p-8">
          <div className="flex flex-wrap items-center justify-between gap-4">
            <Badge className="rounded-full bg-primary/15 px-3 py-1 text-primary hover:bg-primary/20" variant="outline">
              Onboarding · 2–3 minutes
            </Badge>
            <span className="text-sm text-muted-foreground">
              Step {step + 1} of {totalSteps}
            </span>
          </div>
          <div className="space-y-2">
            <h1 className="text-3xl font-semibold tracking-tight sm:text-4xl">
              {user?.first_name ? `Nice to meet you, ${user.first_name}.` : 'Welcome to AlexAI.'}
            </h1>
            <p className="max-w-2xl text-base leading-7 text-muted-foreground">
              Tell us a bit about yourself so we can generate your first personalized lesson plan.
            </p>
          </div>
          <div className="h-1.5 w-full overflow-hidden rounded-full bg-background">
            <div
              className="h-full rounded-full bg-primary transition-all"
              style={{ width: `${progress}%` }}
              aria-hidden
            />
          </div>
        </header>

        <Card className="border-border bg-card shadow-none">
          <CardHeader>
            <CardTitle>{stepTitles[step].title}</CardTitle>
            <CardDescription>{stepTitles[step].subtitle}</CardDescription>
          </CardHeader>
          <CardContent className="space-y-8">
            {step === 0 ? (
              <div className="space-y-8">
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
                        onClick={() => setForm((prev) => ({ ...prev, goal: option.value }))}
                      />
                    ))}
                  </div>
                </div>

                <Separator className="bg-border" />

                <div className="grid gap-6 lg:grid-cols-2">
                  <div className="space-y-3">
                    <Label className="text-sm font-medium text-foreground">How often do you want to study?</Label>
                    <div className="grid gap-3">
                      {studyFrequencyOptions.map((option) => (
                        <SelectableTile
                          key={option.value}
                          selected={form.study_frequency === option.value}
                          title={option.label}
                          onClick={() => setForm((prev) => ({ ...prev, study_frequency: option.value }))}
                        />
                      ))}
                    </div>
                  </div>
                  <div className="space-y-3">
                    <Label className="text-sm font-medium text-foreground">Preferred lesson length</Label>
                    <div className="grid gap-3">
                      {lessonDurationOptions.map((option) => (
                        <SelectableTile
                          key={option.value}
                          selected={form.lesson_duration === option.value}
                          title={option.label}
                          description={option.description}
                          onClick={() => setForm((prev) => ({ ...prev, lesson_duration: option.value }))}
                        />
                      ))}
                    </div>
                  </div>
                </div>

                <Separator className="bg-border" />

                <div className="grid gap-3 sm:max-w-sm">
                  <Label htmlFor="native-language" className="text-sm font-medium text-foreground">
                    Native language (optional)
                  </Label>
                  <LanguageSelect
                    id="native-language"
                    value={form.native_language}
                    options={nativeLanguageOptions}
                    onChange={(value) => setForm((prev) => ({ ...prev, native_language: value }))}
                  />
                  <p className="text-xs text-muted-foreground">
                    Helps the agent anticipate typical mistakes for your background.
                  </p>
                </div>
              </div>
            ) : null}

            {step === 1 ? (
              <div className="space-y-8">
                <div className="space-y-3">
                  <Label className="text-sm font-medium text-foreground">Self-assessed level</Label>
                  <div className="grid gap-3">
                    {levelOptions.map((option) => (
                      <SelectableTile
                        key={option.value}
                        selected={form.level === option.value}
                        title={option.label}
                        description={option.description}
                        onClick={() => setForm((prev) => ({ ...prev, level: option.value }))}
                      />
                    ))}
                  </div>
                </div>

                <Separator className="bg-border" />

                <div className="space-y-3">
                  <Label className="text-sm font-medium text-foreground">How sure are you?</Label>
                  <div className="grid gap-3 sm:grid-cols-3">
                    {levelConfidenceOptions.map((option) => (
                      <SelectableTile
                        key={option.value}
                        selected={form.level_confidence === option.value}
                        title={option.label}
                        onClick={() => setForm((prev) => ({ ...prev, level_confidence: option.value }))}
                      />
                    ))}
                  </div>
                  <p className="text-xs text-muted-foreground">
                    If you pick &ldquo;No idea&rdquo;, the agent will calibrate your level during the first lesson.
                  </p>
                </div>
              </div>
            ) : null}

            {step === 2 ? (
              <div className="space-y-8">
                <div className="space-y-3">
                  <div className="flex items-center justify-between">
                    <Label className="text-sm font-medium text-foreground">Interests (1–5)</Label>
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
                          setForm((prev) => ({ ...prev, interests: toggle(prev.interests, option.value, 5) }))
                        }
                      />
                    ))}
                  </div>
                </div>

                <Separator className="bg-border" />

                <div className="space-y-3">
                  <div className="flex items-center justify-between">
                    <Label className="text-sm font-medium text-foreground">Weak areas (1–4)</Label>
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
                          setForm((prev) => ({ ...prev, weak_areas: toggle(prev.weak_areas, option.value, 4) }))
                        }
                      />
                    ))}
                  </div>
                </div>
              </div>
            ) : null}

            {step === 3 ? (
              <div className="space-y-8">
                <div className="space-y-3">
                  <Label className="text-sm font-medium text-foreground">Grammar you already know (optional)</Label>
                  <div className="grid gap-3 sm:grid-cols-2 lg:grid-cols-3">
                    {knownGrammarOptions.map((option) => (
                      <SelectableTile
                        key={option.value}
                        multi
                        selected={form.known_grammar.includes(option.value)}
                        title={option.label}
                        onClick={() =>
                          setForm((prev) => ({ ...prev, known_grammar: toggle(prev.known_grammar, option.value) }))
                        }
                      />
                    ))}
                  </div>
                </div>

                <Separator className="bg-border" />

                <div className="space-y-3">
                  <Label htmlFor="onboarding-notes" className="text-sm font-medium text-foreground">
                    Anything else? (optional)
                  </Label>
                  <Textarea
                    id="onboarding-notes"
                    value={form.notes}
                    onChange={(event) => setForm((prev) => ({ ...prev, notes: event.target.value.slice(0, 300) }))}
                    placeholder="Context, current focus, deadline, exam date — anything you want the agent to know."
                    className="min-h-[120px] rounded-xl bg-background"
                  />
                  <div className="flex justify-end text-xs text-muted-foreground">{form.notes.length}/300</div>
                </div>
              </div>
            ) : null}

            {errorMessage ? (
              <Alert variant="destructive">
                <AlertTitle>Something went wrong</AlertTitle>
                <AlertDescription>{errorMessage}</AlertDescription>
              </Alert>
            ) : null}
          </CardContent>
        </Card>

        <div className="flex flex-col-reverse items-stretch justify-between gap-3 sm:flex-row sm:items-center">
          <Button
            type="button"
            variant="ghost"
            onClick={handleBack}
            disabled={step === 0 || isSubmitting}
            className={cn('h-11 px-5 sm:w-auto', step === 0 && 'invisible sm:visible')}
          >
            <ArrowLeft className="h-4 w-4" />
            Back
          </Button>

          <div className="flex items-center gap-2 text-xs text-muted-foreground">
            <CheckCircle2 className="h-4 w-4 text-emerald-400" />
            <span>You can revisit answers later from settings.</span>
          </div>

          {step < totalSteps - 1 ? (
            <Button
              type="button"
              onClick={handleNext}
              disabled={!stepValid || isSubmitting}
              className="h-11 px-6"
              size="lg"
            >
              Continue
              <ArrowRight className="h-4 w-4" />
            </Button>
          ) : (
            <Button type="submit" disabled={isSubmitting} className="h-11 px-6" size="lg">
              {isSubmitting ? (
                <>
                  <LoaderCircle className="h-4 w-4 animate-spin" />
                  Saving...
                </>
              ) : (
                <>
                  Finish onboarding
                  <ArrowRight className="h-4 w-4" />
                </>
              )}
            </Button>
          )}
        </div>
      </form>
    </div>
  );
}
