import { useMemo, useState } from 'react';

import { AlertCircle, BookMarked, ChevronLeft, ChevronRight, RefreshCw, Search } from 'lucide-react';

import { Alert, AlertDescription, AlertTitle } from '@/components/ui/Alert';
import { Badge } from '@/components/ui/Badge';
import { Button } from '@/components/ui/Button';
import { Card, CardContent, CardHeader, CardTitle } from '@/components/ui/Card';
import { Input } from '@/components/ui/Input';
import { Skeleton } from '@/components/ui/Skeleton';
import { useDocumentTitle } from '@/hooks/useDocumentTitle';
import { useVocabularyBankQuery, useVocabularyBankStatsQuery } from '@/hooks/useVocabularyBank';
import { cn } from '@/lib/utils';
import type {
  VocabularyBankItemDto,
  VocabularyBankListDto,
  VocabularyBankStatsDto,
  VocabularyStatus,
  VocabularyStatusFilter,
} from '@/types/vocabulary';

const PAGE_SIZE = 20;
const STATUS_FILTERS: VocabularyStatusFilter[] = ['all', 'new', 'learning', 'known', 'forgotten'];

const statusLabels: Record<VocabularyStatusFilter, string> = {
  all: 'All',
  new: 'New',
  learning: 'Learning',
  known: 'Known',
  forgotten: 'Forgotten',
};

const statusClasses: Record<VocabularyStatus, string> = {
  new: 'border-border bg-secondary text-secondary-foreground',
  learning: 'border-amber-400/40 bg-amber-400/15 text-amber-100',
  known: 'border-emerald-400/40 bg-emerald-400/15 text-emerald-100',
  forgotten: 'border-destructive/40 bg-destructive/15 text-red-100',
};

function getErrorMessage(error: unknown) {
  return error instanceof Error ? error.message : 'Vocabulary data is unavailable.';
}

function getStatusCount(stats: VocabularyBankStatsDto | undefined, status: VocabularyStatusFilter) {
  if (!stats) {
    return 0;
  }
  if (status === 'all') {
    return stats.total;
  }
  return stats.by_status[status] ?? 0;
}

function formatStatus(status: VocabularyStatus) {
  return statusLabels[status];
}

function VocabularyEntry({ item }: { item: VocabularyBankItemDto }) {
  const firstExample = item.examples?.find(Boolean);
  const metadata = [item.cefr_level?.toUpperCase(), ...(item.topic_tags ?? [])].filter(Boolean);

  return (
    <Card className="border-border bg-card shadow-none">
      <CardHeader className="gap-3">
        <div className="flex flex-col gap-3 sm:flex-row sm:items-start sm:justify-between">
          <div className="min-w-0 space-y-1">
            <CardTitle className="break-words text-xl leading-7">{item.word}</CardTitle>
            <p className="break-words text-sm text-muted-foreground">{item.translation}</p>
          </div>
          <Badge className={cn('w-fit border', statusClasses[item.status])} variant="outline">
            {formatStatus(item.status)}
          </Badge>
        </div>
      </CardHeader>
      <CardContent className="space-y-3">
        {firstExample ? <p className="text-sm leading-6 text-foreground">{firstExample}</p> : null}
        {metadata.length > 0 ? (
          <div className="flex flex-wrap gap-2">
            {metadata.map((value) => (
              <Badge key={value} variant="secondary">
                {value}
              </Badge>
            ))}
          </div>
        ) : null}
      </CardContent>
    </Card>
  );
}

interface VocabularyBankViewProps {
  stats?: VocabularyBankStatsDto;
  list?: VocabularyBankListDto;
  selectedStatus: VocabularyStatusFilter;
  search: string;
  offset: number;
  isLoading: boolean;
  isError: boolean;
  error?: unknown;
  onStatusChange: (status: VocabularyStatusFilter) => void;
  onSearchChange: (search: string) => void;
  onPreviousPage: () => void;
  onNextPage: () => void;
  onRetry: () => void;
}

export function VocabularyBankView({
  stats,
  list,
  selectedStatus,
  search,
  offset,
  isLoading,
  isError,
  error,
  onStatusChange,
  onSearchChange,
  onPreviousPage,
  onNextPage,
  onRetry,
}: VocabularyBankViewProps) {
  const items = list?.items ?? [];
  const total = list?.total ?? 0;
  const hasNextPage = offset + PAGE_SIZE < total;
  const hasPreviousPage = offset > 0;
  const hasActiveFilter = selectedStatus !== 'all' || search.trim().length > 0;

  return (
    <div className="space-y-8">
      <section className="rounded-xl border border-border bg-card p-6">
        <div className="flex flex-col gap-6 lg:flex-row lg:items-end lg:justify-between">
          <div className="space-y-3">
            <Badge className="w-fit" variant="secondary">
              Vocabulary Bank
            </Badge>
            <div className="space-y-2">
              <h1 className="text-3xl font-semibold tracking-tight">My Vocabulary</h1>
              <p className="max-w-2xl text-sm leading-6 text-muted-foreground">
                Review the words already saved from generated lessons and live practice.
              </p>
            </div>
          </div>
          <div className="flex items-center gap-3 rounded-lg border border-border px-4 py-3">
            <BookMarked className="h-5 w-5 text-primary" />
            <div>
              <div className="text-2xl font-semibold">{stats?.total ?? 0}</div>
              <div className="text-xs text-muted-foreground">words saved</div>
            </div>
          </div>
        </div>
      </section>

      <section className="space-y-4">
        <div className="flex flex-wrap gap-2">
          {STATUS_FILTERS.map((status) => {
            const isSelected = selectedStatus === status;
            return (
              <Button
                key={status}
                onClick={() => onStatusChange(status)}
                size="sm"
                type="button"
                variant={isSelected ? 'default' : 'outline'}
              >
                {statusLabels[status]}
                <span className="rounded bg-background/30 px-1.5 py-0.5 text-[11px]">
                  {getStatusCount(stats, status)}
                </span>
              </Button>
            );
          })}
        </div>

        <div className="relative max-w-xl">
          <Search className="pointer-events-none absolute left-3 top-1/2 h-4 w-4 -translate-y-1/2 text-muted-foreground" />
          <Input
            aria-label="Search vocabulary"
            className="pl-9"
            onChange={(event) => onSearchChange(event.target.value)}
            placeholder="Search word or translation"
            value={search}
          />
        </div>
      </section>

      {isLoading ? (
        <div className="grid gap-4">
          <Skeleton className="h-32 w-full" />
          <Skeleton className="h-32 w-full" />
          <Skeleton className="h-32 w-full" />
        </div>
      ) : null}

      {isError ? (
        <Alert variant="destructive">
          <AlertCircle className="h-4 w-4" />
          <AlertTitle>Vocabulary unavailable</AlertTitle>
          <AlertDescription className="flex flex-col gap-4 sm:flex-row sm:items-center sm:justify-between">
            <span>{getErrorMessage(error)}</span>
            <Button onClick={onRetry} size="sm" variant="secondary">
              <RefreshCw className="h-4 w-4" />
              Retry
            </Button>
          </AlertDescription>
        </Alert>
      ) : null}

      {!isLoading && !isError && items.length === 0 ? (
        <section className="rounded-xl border border-dashed border-border bg-card p-8">
          <div className="space-y-2">
            <h2 className="text-xl font-semibold">
              {hasActiveFilter ? 'No matching words' : 'No vocabulary saved yet'}
            </h2>
            <p className="max-w-xl text-sm leading-6 text-muted-foreground">
              {hasActiveFilter
                ? 'Try another status or search term.'
                : 'Words will appear here after lessons generate vocabulary for your profile.'}
            </p>
          </div>
        </section>
      ) : null}

      {items.length > 0 ? (
        <section className="space-y-4">
          <div className="grid gap-4">
            {items.map((item) => (
              <VocabularyEntry item={item} key={item.id} />
            ))}
          </div>
          <div className="flex flex-col gap-3 sm:flex-row sm:items-center sm:justify-between">
            <p className="text-sm text-muted-foreground">
              Showing {offset + 1}-{offset + items.length} of {total}
            </p>
            <div className="flex gap-2">
              <Button disabled={!hasPreviousPage} onClick={onPreviousPage} type="button" variant="outline">
                <ChevronLeft className="h-4 w-4" />
                Previous
              </Button>
              <Button disabled={!hasNextPage} onClick={onNextPage} type="button" variant="outline">
                Next
                <ChevronRight className="h-4 w-4" />
              </Button>
            </div>
          </div>
        </section>
      ) : null}
    </div>
  );
}

export function VocabularyBankPage() {
  useDocumentTitle('Vocabulary Bank');

  const [selectedStatus, setSelectedStatus] = useState<VocabularyStatusFilter>('all');
  const [search, setSearch] = useState('');
  const [offset, setOffset] = useState(0);
  const status = selectedStatus === 'all' ? undefined : selectedStatus;
  const trimmedSearch = search.trim();
  const listParams = useMemo(
    () => ({
      status,
      search: trimmedSearch || undefined,
      limit: PAGE_SIZE,
      offset,
    }),
    [offset, status, trimmedSearch],
  );
  const statsQuery = useVocabularyBankStatsQuery();
  const listQuery = useVocabularyBankQuery(listParams);

  const handleStatusChange = (nextStatus: VocabularyStatusFilter) => {
    setSelectedStatus(nextStatus);
    setOffset(0);
  };

  const handleSearchChange = (nextSearch: string) => {
    setSearch(nextSearch);
    setOffset(0);
  };

  const handleRetry = () => {
    void statsQuery.refetch();
    void listQuery.refetch();
  };

  return (
    <VocabularyBankView
      error={listQuery.error ?? statsQuery.error}
      isError={listQuery.isError || statsQuery.isError}
      isLoading={listQuery.isLoading || statsQuery.isLoading}
      list={listQuery.data}
      offset={offset}
      onNextPage={() => setOffset((current) => current + PAGE_SIZE)}
      onPreviousPage={() => setOffset((current) => Math.max(0, current - PAGE_SIZE))}
      onRetry={handleRetry}
      onSearchChange={handleSearchChange}
      onStatusChange={handleStatusChange}
      search={search}
      selectedStatus={selectedStatus}
      stats={statsQuery.data}
    />
  );
}
