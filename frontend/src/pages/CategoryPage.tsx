import { useCallback, useEffect, useMemo, useState } from 'react';
import { Link, useParams } from 'react-router-dom';
import { api, ApiError, type CategoryKey, type Issue, type Scan } from '../lib/api';
import { CATEGORY_META, CATEGORY_ORDER, SEVERITY_META, SEVERITY_ORDER, hostOf, scoreColor } from '../lib/format';
import { Button, Card, CodeBlock, EmptyState, ErrorBanner, Icon, Loading, ScoreBar, ScoreRing, SectionLabel, SeverityBadge, buttonClass } from '../components/ui';

export default function CategoryPage({ category }: { category: CategoryKey }) {
  const { id = '' } = useParams();
  const [scan, setScan] = useState<Scan | null>(null);
  const [issues, setIssues] = useState<Issue[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');
  const [severity, setSeverity] = useState<string>('all');
  const [statusFilter, setStatusFilter] = useState<'all' | 'open' | 'resolved'>('all');
  const [query, setQuery] = useState('');
  const [busyId, setBusyId] = useState('');

  const meta = CATEGORY_META[category];

  const load = useCallback(async () => {
    setLoading(true);
    setError('');
    try {
      const [s, iss] = await Promise.all([api.scan(id), api.issues(id, { category })]);
      setScan(s);
      setIssues(iss);
    } catch (e) {
      setError(e instanceof ApiError ? e.message : 'Could not load this category.');
    } finally {
      setLoading(false);
    }
  }, [id, category]);

  useEffect(() => {
    setSeverity('all');
    setStatusFilter('all');
    setQuery('');
    load();
  }, [load]);

  const filtered = useMemo(() => {
    const q = query.trim().toLowerCase();
    return issues.filter((i) => {
      if (severity !== 'all' && i.severity !== severity) return false;
      if (statusFilter === 'open' && i.resolved) return false;
      if (statusFilter === 'resolved' && !i.resolved) return false;
      if (q && !(i.title.toLowerCase().includes(q) || i.rule_id.toLowerCase().includes(q) || i.page_url.toLowerCase().includes(q))) return false;
      return true;
    });
  }, [issues, severity, statusFilter, query]);

  async function toggleResolved(issue: Issue) {
    setBusyId(issue.id);
    try {
      const updated = await api.updateIssue(id, issue.id, { resolved: !issue.resolved });
      setIssues((prev) => prev.map((i) => (i.id === issue.id ? updated : i)));
      api.scan(id).then(setScan).catch(() => undefined);
    } catch (e) {
      setError(e instanceof ApiError ? e.message : 'Could not update the issue.');
    } finally {
      setBusyId('');
    }
  }

  if (loading) return <Loading label="Loading analysis…" />;
  if (error && !scan) return <ErrorBanner message={error} onRetry={load} />;
  if (!scan) return <ErrorBanner message="Scan not found." />;

  const catScore = scan.scores?.categories?.[category];
  const counts = SEVERITY_ORDER.map((s) => ({ severity: s, count: issues.filter((i) => i.severity === s).length }));
  const openCount = issues.filter((i) => !i.resolved).length;

  return (
    <div className="animate-fade-in space-y-6">
      <div>
        <Link to={`/app/scans/${id}`} className="inline-flex items-center gap-1.5 text-xs text-mist-400 hover:text-white"><Icon name="arrow" className="h-3.5 w-3.5 rotate-180" /> {hostOf(scan.url)} audit overview</Link>
        <div className="mt-3 flex flex-wrap items-center justify-between gap-4">
          <div>
            <SectionLabel>Analysis</SectionLabel>
            <h1 className="mt-1.5 flex items-center gap-2.5 text-2xl font-semibold tracking-tight text-white sm:text-3xl">
              <span className="h-2.5 w-2.5 rounded-full" style={{ background: meta.accent }} /> {meta.label}
            </h1>
            <p className="mt-1.5 max-w-2xl text-sm text-mist-400">{meta.blurb}</p>
          </div>
          <Card className="flex items-center gap-4 px-5 py-3">
            <ScoreRing score={catScore?.score ?? null} size={62} stroke={6} />
            <div>
              <div className="text-sm font-semibold" style={{ color: scoreColor(catScore?.score) }}>Grade {catScore?.grade ?? '—'}</div>
              <div className="mt-0.5 text-xs text-mist-400">{openCount} open · {issues.length - openCount} resolved</div>
              <div className="mt-1 w-32"><ScoreBar score={catScore?.score ?? 0} color={meta.accent} /></div>
            </div>
          </Card>
        </div>
      </div>

      {/* Category navigation */}
      <div className="flex flex-wrap gap-2">
        {CATEGORY_ORDER.map((c) => (
          <Link key={c} to={`/app/scans/${id}/${c}`} className={`rounded-lg border px-3 py-1.5 text-xs font-medium transition-colors ${c === category ? 'border-electric-400/50 bg-electric-500/12 text-white' : 'border-ink-700 bg-ink-900/50 text-mist-300 hover:border-ink-500 hover:text-white'}`}>
            {CATEGORY_META[c].label}
            <span className="ml-1.5 text-[10px] text-mist-400">{scan.scores?.categories?.[c]?.score ?? '—'}</span>
          </Link>
        ))}
      </div>

      {category === 'accessibility' && (
        <div className="rounded-xl border border-amber-500/20 bg-amber-500/[0.05] px-4 py-3 text-xs leading-relaxed text-amber-200/90">
          <span className="font-semibold">Automated checks.</span> Each accessibility finding is a potential issue found by static HTML analysis. Confirm with keyboard testing and a screen reader before you close it.
        </div>
      )}
      {category === 'security' && (
        <div className="rounded-xl border border-electric-400/20 bg-electric-500/[0.05] px-4 py-3 text-xs leading-relaxed text-electric-100/90">
          <span className="font-semibold">Passive configuration checks.</span> These findings come from public response headers and markup. Missing headers are configuration risks, not proof of a vulnerability. SITEMINT does not perform penetration testing.
        </div>
      )}

      {error && <ErrorBanner message={error} />}

      {/* Filters */}
      <Card className="p-4">
        <div className="flex flex-col gap-3 lg:flex-row lg:items-center lg:justify-between">
          <div className="flex flex-wrap items-center gap-1.5">
            <button onClick={() => setSeverity('all')} className={`rounded-lg px-2.5 py-1.5 text-xs font-medium ${severity === 'all' ? 'bg-electric-500/15 text-white' : 'text-mist-300 hover:text-white'}`}>All ({issues.length})</button>
            {counts.map(({ severity: s, count }) => (
              <button key={s} onClick={() => setSeverity(s)} disabled={count === 0} className={`rounded-lg px-2.5 py-1.5 text-xs font-medium disabled:opacity-35 ${severity === s ? SEVERITY_META[s].bg + ' ' + SEVERITY_META[s].border + ' border' : 'text-mist-300 hover:text-white'}`} style={severity === s ? { color: SEVERITY_META[s].color } : undefined}>
                {SEVERITY_META[s].label} ({count})
              </button>
            ))}
          </div>
          <div className="flex flex-wrap items-center gap-2">
            <select value={statusFilter} onChange={(e) => setStatusFilter(e.target.value as any)} aria-label="Filter by status" className="rounded-lg border border-ink-600 bg-ink-950/70 px-2.5 py-1.5 text-xs text-mist-200 focus:border-electric-400/60 focus:outline-none">
              <option value="all">All states</option><option value="open">Open</option><option value="resolved">Resolved</option>
            </select>
            <div className="flex items-center gap-2 rounded-lg border border-ink-600 bg-ink-950/70 px-2.5 py-1.5">
              <Icon name="search" className="h-3.5 w-3.5 text-mist-400" />
              <input value={query} onChange={(e) => setQuery(e.target.value)} placeholder="Filter findings…" aria-label="Filter findings" className="w-36 bg-transparent text-xs text-white placeholder:text-mist-400 focus:outline-none" />
            </div>
          </div>
        </div>
      </Card>

      <div className="space-y-3">
        {filtered.map((issue) => (
          <Card key={issue.id} className={`p-5 ${issue.resolved ? 'opacity-70' : ''}`}>
            <div className="flex flex-col gap-3 sm:flex-row sm:items-start sm:justify-between">
              <div className="min-w-0 flex-1">
                <div className="flex flex-wrap items-center gap-2">
                  <SeverityBadge severity={issue.severity} />
                  {issue.resolved && <span className="rounded-full border border-emerald-500/30 bg-emerald-500/10 px-2 py-0.5 text-[11px] font-semibold text-emerald-300">Resolved</span>}
                  <span className="font-mono text-[11px] text-mist-400">{issue.rule_id}</span>
                </div>
                <h2 className="mt-2 text-base font-semibold text-white">{issue.title}</h2>
                <div className="mt-1 break-all text-xs text-mist-400">{issue.page_url}</div>
                <p className="mt-3 text-sm leading-relaxed text-mist-300">{issue.description}</p>
                <p className="mt-2 text-sm leading-relaxed text-mist-400"><span className="font-medium text-mist-200">Why it matters: </span>{issue.why}</p>
                {issue.evidence && (
                  <details className="mt-3 group">
                    <summary className="cursor-pointer text-xs font-medium text-electric-300 hover:text-white">View evidence ({issue.evidence.split('\n').length} line{issue.evidence.split('\n').length > 1 ? 's' : ''})</summary>
                    <div className="mt-2"><CodeBlock code={issue.evidence} title="Evidence" /></div>
                  </details>
                )}
                <p className="mt-3 text-sm leading-relaxed text-mist-200"><span className="font-medium text-white">Recommended fix: </span>{issue.recommendation}</p>
                <div className="mt-3 flex flex-wrap gap-1.5 text-[11px]">
                  <span className="rounded-md border border-ink-600 bg-ink-900/60 px-2 py-0.5 text-mist-300">Impact: {issue.impact}</span>
                  <span className="rounded-md border border-ink-600 bg-ink-900/60 px-2 py-0.5 text-mist-300">Fix difficulty: {issue.fix_difficulty}</span>
                  {issue.note && <span className="rounded-md border border-electric-400/25 bg-electric-500/10 px-2 py-0.5 text-electric-200">Note: {issue.note.length > 60 ? issue.note.slice(0, 60) + '…' : issue.note}</span>}
                </div>
              </div>
              <div className="flex shrink-0 flex-wrap gap-2 sm:flex-col">
                <Link to={`/app/scans/${id}/issues/${issue.id}`} className={buttonClass('secondary', 'sm')}>Details & repair <Icon name="arrow" className="h-3.5 w-3.5" /></Link>
                <Button variant={issue.resolved ? 'ghost' : 'subtle'} size="sm" onClick={() => toggleResolved(issue)} disabled={busyId === issue.id}>
                  <Icon name={issue.resolved ? 'refresh' : 'check'} className="h-3.5 w-3.5" /> {issue.resolved ? 'Reopen' : 'Mark resolved'}
                </Button>
              </div>
            </div>
          </Card>
        ))}
        {filtered.length === 0 && (
          issues.length === 0 ? (
            <EmptyState icon="check" title={`No ${meta.label.toLowerCase()} issues found`} body="This category is clean in the scanned pages." />
          ) : (
            <EmptyState icon="search" title="No findings match your filters" body="Change the severity, state or search filter." />
          )
        )}
      </div>
    </div>
  );
}
