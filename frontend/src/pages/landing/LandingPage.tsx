import { Link } from 'react-router-dom';

import { ArrowRight, CheckCircle2, Clock3, Mic, NotebookText, Sparkles, Target } from 'lucide-react';

import { Badge } from '@/components/ui/Badge';
import { Button } from '@/components/ui/Button';
import { Card, CardContent, CardHeader, CardTitle } from '@/components/ui/Card';
import { Separator } from '@/components/ui/Separator';
import { useDocumentTitle } from '@/hooks/useDocumentTitle';
import { useAuth } from '@/hooks/useAuth';
import { routePaths } from '@/routes/paths';

const featureCards = [
  {
    icon: Mic,
    title: 'Live speaking practice',
    description: 'Train through live-style voice conversations instead of passive quizzes and vocabulary lists.',
  },
  {
    icon: Sparkles,
    title: 'Corrections in context',
    description: 'Catch mistakes in context and learn the right structure while you are still speaking.',
  },
  {
    icon: NotebookText,
    title: 'Personal lesson plan',
    description: 'Practice grammar, vocabulary, and topics selected around your current level and goals.',
  },
  {
    icon: Target,
    title: 'Clear next steps',
    description: 'See what to repeat after each lesson so your next practice session has a focused target.',
  },
];

const stats = [
  { label: 'AI tutor availability', value: '24/7' },
  { label: 'Setup time', value: '< 2 min' },
  { label: 'First lesson', value: 'Free' },
];

export function LandingPage() {
  useDocumentTitle('AlexAI');

  const { isAuthenticated } = useAuth();
  const primaryCta = isAuthenticated ? routePaths.dashboard : routePaths.register;
  const primaryLabel = isAuthenticated ? 'Open dashboard' : 'Start free';

  return (
    <div className="min-h-screen bg-background text-foreground">
      <header className="border-b border-border bg-background/95 backdrop-blur">
        <div className="mx-auto flex max-w-7xl items-center gap-6 px-4 py-5 sm:px-6 lg:px-8">
          <Link className="flex items-center gap-3" to={routePaths.home}>
            <div className="grid h-11 w-11 place-items-center rounded-xl bg-primary text-sm font-bold text-primary-foreground">A</div>
            <div>
              <div className="text-base font-semibold tracking-wide">AlexAI</div>
              <div className="text-xs text-muted-foreground">AI English speaking tutor</div>
            </div>
          </Link>

          <nav className="hidden items-center gap-6 text-sm text-muted-foreground md:flex">
            <a href="#features">Features</a>
            <a href="#workflow">Workflow</a>
            <a href="#results">Results</a>
          </nav>

          <div className="ml-auto flex items-center gap-3">
            {isAuthenticated ? (
              <Button asChild size="sm" variant="secondary">
                <Link to={routePaths.dashboard}>Dashboard</Link>
              </Button>
            ) : (
              <Button asChild size="sm" variant="ghost">
                <Link to={routePaths.login}>Sign in</Link>
              </Button>
            )}
            <Button asChild size="sm">
              <Link to={primaryCta}>{primaryLabel}</Link>
            </Button>
          </div>
        </div>
      </header>

      <main>
        <section className="px-4 pb-16 pt-16 sm:px-6 lg:px-8 lg:pb-20 lg:pt-20">
          <div className="mx-auto grid max-w-7xl gap-12 lg:grid-cols-[minmax(0,1fr)_minmax(520px,640px)] lg:items-center">
            <div className="space-y-8">
              <Badge className="rounded-full bg-primary/15 px-4 py-1 text-primary hover:bg-primary/20" variant="outline">
                <span className="mr-2 inline-block h-2 w-2 rounded-full bg-emerald-400" />
                Real-time AI voice lessons · Beta
              </Badge>

              <div className="space-y-5">
                <h1 className="max-w-3xl text-5xl font-bold tracking-tight sm:text-6xl">
                  Speak English fluently with your <span className="text-primary">personal AI tutor</span>
                </h1>
                <p className="max-w-2xl text-lg leading-8 text-muted-foreground">
                  Voice conversations, personal lesson plans, and instant grammar correction in one focused workspace for
                  consistent speaking practice.
                </p>
              </div>

              <div className="flex flex-col gap-3 sm:flex-row">
                <Button asChild className="h-12 px-8 text-base" size="lg">
                  <Link to={primaryCta}>
                    {primaryLabel}
                    <ArrowRight className="h-4 w-4" />
                  </Link>
                </Button>
                <Button asChild className="h-12 px-8 text-base" size="lg" variant="secondary">
                  <Link to={isAuthenticated ? routePaths.dashboard : routePaths.login}>{isAuthenticated ? 'Continue learning' : 'Sign in'}</Link>
                </Button>
              </div>

              <div className="flex flex-wrap items-center gap-4 text-sm text-muted-foreground">
                <span className="inline-flex items-center gap-2">
                  <CheckCircle2 className="h-4 w-4 text-emerald-400" />
                  Free lesson included
                </span>
                <span className="inline-flex items-center gap-2">
                  <Clock3 className="h-4 w-4 text-primary" />
                  No scheduling required
                </span>
              </div>

              <div className="grid gap-4 sm:grid-cols-3">
                {stats.map((item) => (
                  <Card className="border-border bg-card shadow-none" key={item.label}>
                    <CardContent className="p-5">
                      <div className="text-2xl font-semibold">{item.value}</div>
                      <p className="mt-2 text-sm text-muted-foreground">{item.label}</p>
                    </CardContent>
                  </Card>
                ))}
              </div>
            </div>

            <Card className="overflow-hidden rounded-[24px] border-border bg-card shadow-none">
              <div className="border-b border-border bg-[rgba(30,45,68,0.85)] px-5 py-4">
                <div className="flex items-center gap-3">
                  <div className="flex gap-2">
                    <span className="h-3 w-3 rounded-full bg-border" />
                    <span className="h-3 w-3 rounded-full bg-border" />
                    <span className="h-3 w-3 rounded-full bg-border" />
                  </div>
                  <div className="mx-auto rounded-md bg-background px-4 py-1 text-xs text-muted-foreground">app.alexai.io/lesson</div>
                </div>
              </div>
              <div className="grid min-h-[420px] lg:grid-cols-[220px_minmax(0,1fr)_220px]">
                <div className="border-r border-border bg-[rgba(17,28,48,0.92)] p-5">
                  <div className="text-xs font-semibold uppercase tracking-[0.18em] text-muted-foreground">Lesson plan</div>
                  <div className="mt-4 space-y-2 text-sm">
                    <div className="rounded-lg bg-muted/20 px-3 py-2 text-muted-foreground line-through opacity-70">Warm-up</div>
                    <div className="rounded-lg border border-primary/30 bg-primary/10 px-3 py-2 font-medium text-foreground">Present Perfect drill</div>
                    <div className="rounded-lg px-3 py-2 text-muted-foreground">Travel vocabulary</div>
                    <div className="rounded-lg px-3 py-2 text-muted-foreground">Free talk</div>
                  </div>
                  <Separator className="my-5 bg-border" />
                  <div className="text-xs font-semibold uppercase tracking-[0.18em] text-muted-foreground">New words</div>
                  <div className="mt-3 flex flex-wrap gap-2">
                    <Badge className="rounded-md bg-emerald-500/15 text-emerald-300 hover:bg-emerald-500/20" variant="outline">
                      itinerary
                    </Badge>
                    <Badge className="rounded-md bg-emerald-500/15 text-emerald-300 hover:bg-emerald-500/20" variant="outline">
                      landmark
                    </Badge>
                  </div>
                </div>

                <div className="space-y-4 p-5">
                  <div>
                    <div className="mb-2 text-xs font-semibold uppercase tracking-[0.18em] text-muted-foreground">Alex</div>
                    <div className="max-w-[92%] rounded-[10px] rounded-tl-[4px] bg-[rgba(30,45,68,0.95)] px-4 py-3 text-sm leading-6">
                      Have you been anywhere interesting lately?
                    </div>
                  </div>
                  <div className="flex flex-col items-end">
                    <div className="mb-2 text-xs font-semibold uppercase tracking-[0.18em] text-muted-foreground">You</div>
                    <div className="max-w-[92%] rounded-[10px] rounded-tr-[4px] border border-primary/20 bg-primary/10 px-4 py-3 text-sm leading-6">
                      Yes, I go to Kyiv last month.
                    </div>
                  </div>
                  <div>
                    <div className="mb-2 text-xs font-semibold uppercase tracking-[0.18em] text-emerald-300">Alex · grammar note</div>
                    <div className="max-w-[92%] rounded-[10px] rounded-tl-[4px] border border-emerald-500/20 bg-emerald-500/10 px-4 py-3 text-sm leading-6">
                      <div className="mb-1 text-xs font-semibold uppercase tracking-[0.12em] text-emerald-300">Correction</div>
                      <span className="text-red-400 line-through">“I go”</span> → <span className="font-semibold text-emerald-300">“I went”</span> — past simple
                    </div>
                  </div>
                  <div>
                    <div className="mb-2 text-xs font-semibold uppercase tracking-[0.18em] text-muted-foreground">Alex</div>
                    <div className="max-w-[92%] rounded-[10px] rounded-tl-[4px] bg-[rgba(30,45,68,0.95)] px-4 py-3 text-sm leading-6">
                      Kyiv! Have you been there before?
                    </div>
                  </div>
                </div>

                <div className="border-l border-border bg-[rgba(17,28,48,0.92)] p-5">
                  <div className="text-xs font-semibold uppercase tracking-[0.18em] text-muted-foreground">Task progress</div>
                  <div className="mt-3 text-sm text-muted-foreground">Correct uses: 1 / 3</div>
                  <div className="mt-2 h-1.5 overflow-hidden rounded-full bg-[rgba(30,45,68,1)]">
                    <div className="h-full w-1/3 rounded-full bg-emerald-400" />
                  </div>

                  <div className="mt-6 text-xs font-semibold uppercase tracking-[0.18em] text-muted-foreground">Lesson</div>
                  <div className="mt-2 h-1.5 overflow-hidden rounded-full bg-[rgba(30,45,68,1)]">
                    <div className="h-full w-[28%] rounded-full bg-primary" />
                  </div>

                  <div className="mt-6 text-xs font-semibold uppercase tracking-[0.18em] text-muted-foreground">Latest mistake</div>
                  <div className="mt-3 rounded-lg bg-[rgba(30,45,68,0.95)] px-4 py-3 text-sm text-muted-foreground">
                    “I go” → “I went”
                    <div className="mt-1 text-xs text-muted-foreground">Past simple</div>
                  </div>

                  <div className="mt-6 inline-flex items-center gap-2 text-sm text-muted-foreground">
                    <Mic className="h-4 w-4 text-primary" />
                    <span>08 min 14 sec</span>
                  </div>
                </div>
              </div>
            </Card>
          </div>
        </section>

        <section className="px-4 py-16 sm:px-6 lg:px-8" id="features">
          <div className="mx-auto max-w-7xl space-y-8">
            <div className="max-w-2xl space-y-3">
              <Badge className="rounded-full bg-primary/15 px-3 py-1 text-primary hover:bg-primary/20" variant="outline">
                Focused speaking practice
              </Badge>
              <h2 className="text-3xl font-semibold tracking-tight sm:text-4xl">Built for serious learners who want speaking time, not interface noise</h2>
              <p className="text-base leading-7 text-muted-foreground">Every lesson is built around speaking, correction, and a short feedback loop you can act on immediately.</p>
            </div>
            <div className="grid gap-5 md:grid-cols-2 xl:grid-cols-4">
              {featureCards.map(({ description, icon: Icon, title }) => (
                <Card className="border-border bg-card shadow-none" key={title}>
                  <CardHeader className="space-y-4">
                    <div className="flex h-11 w-11 items-center justify-center rounded-xl bg-primary/15 text-primary">
                      <Icon className="h-5 w-5" />
                    </div>
                    <CardTitle className="text-xl">{title}</CardTitle>
                  </CardHeader>
                  <CardContent>
                    <p className="text-sm leading-7 text-muted-foreground">{description}</p>
                  </CardContent>
                </Card>
              ))}
            </div>
          </div>
        </section>

        <section className="px-4 py-16 sm:px-6 lg:px-8" id="workflow">
          <div className="mx-auto grid max-w-7xl gap-6 lg:grid-cols-[minmax(0,1fr)_minmax(0,0.9fr)]">
            <Card className="border-border bg-card shadow-none">
              <CardHeader>
                <CardTitle className="text-2xl">A lesson flow that actually moves you forward</CardTitle>
              </CardHeader>
              <CardContent className="grid gap-4 sm:grid-cols-3">
                {[
                  'Start with a warm-up prompt that gets you speaking immediately.',
                  'Practice one grammar pattern with guided corrections and examples.',
                  'Finish with free talk while the AI tracks mistakes and vocabulary growth.',
                ].map((step, index) => (
                  <div className="rounded-2xl border border-border bg-background p-4" key={step}>
                    <div className="mb-3 text-sm font-semibold text-primary">0{index + 1}</div>
                    <p className="text-sm leading-7 text-muted-foreground">{step}</p>
                  </div>
                ))}
              </CardContent>
            </Card>

            <Card className="border-primary/25 bg-[linear-gradient(180deg,rgba(17,28,48,0.95),rgba(26,38,64,0.95))] shadow-none">
              <CardContent className="flex h-full flex-col justify-between p-8">
                <div>
                  <Badge className="rounded-full bg-primary/15 px-3 py-1 text-primary hover:bg-primary/20" variant="outline">
                    Outcome-oriented practice
                  </Badge>
                  <h3 className="mt-4 text-2xl font-semibold">Your first lesson is free and takes less than two minutes to start</h3>
                  <p className="mt-4 text-sm leading-7 text-muted-foreground">Create an account and go straight into a guided speaking session with no scheduling overhead.</p>
                </div>
                <Button asChild className="mt-8 h-12 px-8 text-base" size="lg">
                  <Link to={primaryCta}>
                    {primaryLabel}
                    <ArrowRight className="h-4 w-4" />
                  </Link>
                </Button>
              </CardContent>
            </Card>
          </div>
        </section>

        <section className="px-4 py-16 sm:px-6 lg:px-8" id="results">
          <div className="mx-auto max-w-7xl space-y-8">
            <div className="max-w-2xl space-y-3">
              <h2 className="text-3xl font-semibold tracking-tight sm:text-4xl">After each lesson, you know what to improve next</h2>
              <p className="text-base leading-7 text-muted-foreground">The lesson report turns a conversation into specific grammar, vocabulary, and speaking priorities.</p>
            </div>
            <div className="grid gap-5 md:grid-cols-3">
              {[
                ['Mistakes to repeat', 'A short list of grammar patterns that need more practice.'],
                ['Useful vocabulary', 'New words from the lesson saved for later review.'],
                ['Next lesson focus', 'A practical recommendation for the next speaking session.'],
              ].map(([title, description]) => (
                <Card className="border-border bg-card shadow-none" key={title}>
                  <CardContent className="p-6">
                    <div className="mb-4 flex h-10 w-10 items-center justify-center rounded-lg bg-primary/15 text-primary">
                      <CheckCircle2 className="h-5 w-5" />
                    </div>
                    <h3 className="text-lg font-semibold">{title}</h3>
                    <p className="mt-3 text-sm leading-7 text-muted-foreground">{description}</p>
                  </CardContent>
                </Card>
              ))}
            </div>
          </div>
        </section>

        <section className="px-4 pb-20 pt-8 sm:px-6 lg:px-8">
          <div className="mx-auto max-w-7xl rounded-[28px] border border-primary/25 bg-[linear-gradient(180deg,rgba(17,28,48,0.96),rgba(12,20,36,0.98))] p-8 text-center sm:p-12">
            <Badge className="rounded-full bg-primary/15 px-3 py-1 text-primary hover:bg-primary/20" variant="outline">
              Ready to start speaking?
            </Badge>
            <h2 className="mt-5 text-3xl font-semibold tracking-tight sm:text-4xl">Your first lesson is free. No credit card required.</h2>
            <p className="mx-auto mt-4 max-w-2xl text-base leading-7 text-muted-foreground">Create your account and start a guided AI English lesson right away.</p>
            <div className="mt-8 flex flex-col justify-center gap-3 sm:flex-row">
              <Button asChild className="h-12 px-8 text-base" size="lg">
                <Link to={primaryCta}>Create free account</Link>
              </Button>
              <Button asChild className="h-12 px-8 text-base" size="lg" variant="secondary">
                <Link to={isAuthenticated ? routePaths.dashboard : routePaths.login}>{isAuthenticated ? 'Go to dashboard' : 'Sign in'}</Link>
              </Button>
            </div>
          </div>
        </section>
      </main>

      <footer className="border-t border-border px-4 py-8 text-sm text-muted-foreground sm:px-6 lg:px-8">
        <div className="mx-auto flex max-w-7xl flex-col gap-4 sm:flex-row sm:items-center sm:justify-between">
          <div className="flex items-center gap-3">
            <div className="grid h-9 w-9 place-items-center rounded-lg bg-primary text-xs font-bold text-primary-foreground">A</div>
            <div>
              <div className="font-semibold text-foreground">AlexAI</div>
              <div>AI English speaking tutor</div>
            </div>
          </div>
          <div className="flex flex-wrap items-center gap-4">
            <Link to={routePaths.login}>Sign in</Link>
            <Link to={routePaths.register}>Register</Link>
            <span>© 2026 AlexAI</span>
          </div>
        </div>
      </footer>
    </div>
  );
}
