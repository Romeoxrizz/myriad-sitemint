import { useCallback, useEffect, useMemo, useState } from 'react';
import { Link, useNavigate, useParams } from 'react-router-dom';
import { api, ApiError, type CategoryKey, type Issue, type Scan } from '../lib/api';
import { CATEGORY_META, CATEGORY_ORDER, SEVERITY_META, SEVERITY_ORDER, formatDate, hostOf, scoreColor } from '../lib/format';
import { Button, Card, EmptyState, ErrorBanner, Icon, Loading, ScoreBar, SectionLabel, SeverityBadge, Spinner, buttonClass } from '../components/ui';

export default function Repair() {
  const { id = '' } = useParams();
  const navigate = useNavigate();
  const [scan, setScan] = useState<Scan | null>(null);
  const [issues, setIssues] = useState<Issue[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');
  const [statusFilter, setStatusFilter] = useState<'all' | 'open' | 'resolved'>('open');
  const [categoryFilter, setCategoryFilter] = useState<'all' | CategoryKey>('all');
  const [severityFilter, setSeverityFilter] = useState<string>('all');
  const [busyId, setBusyId] = useState('');
  const [openNoteId, setOpenNoteId] = useState('');
  const [noteDraft, setNoteDraft] = useState('');
  const [copiedId, setCopiedId] = useState('');
  const [allScans, setAllScans] = useState<Scan[]>([]);
  const [compareTo, setCompareTo] = useState('');
  const [rerunning, setRerunning] = useState(false);

  const load = useCallback(async () => {
    setLoading(true);
    setError('');
    try {
      const [s, iss, list] = await Promise.all([api.scan(id), api.issues(id), api.scans(50)]);
      setScan(s);
      setIssues(iss);
      setAllScans(list.filter((x) => x.status === 'completed' && x.id !== id));
    } catch (e) {
      setError(e instanceof ApiError ? e.message : 'Could not load the repair workspace.');
    } finally {
      setLoading(false);
    }
  }, [id]);

  useEffect(() => {
    load();
  }, [load]);

  const filtered = useMemo(() => {
    return issues.filter((i) => {
      if (statusFilter === 'open' && i.resolved) return false;
      if (statusFilter === 'resolved' && !i.resolved) return false;
      if (categoryFilter !== 'all' && i.category !== categoryFilter) return false;
      if (severityFilter !== 'all' && i.severity !== severityFilter) return false;
      return true;
    });
  }, [issues, statusFilter, categoryFilter, severityFilter]);

  const resolvedCount = issues.filter((i) => i.resolved).length;
  const pct = issues.length ? Math.round((resolvedCount / issues.length) * 100) : 0;

  async function toggle(issue: Issue) {
    setBusyId(issue.id);
    try {
      const updated = await api.updateIssue(id, issue.id, { resolved: !issue.resolved });
      setIssues((prev) => prev.map((i) => (i.id === issue.id ? updated : i)));
      api.scan(id).then(setScan).catch(() => undefined);
    } catch (e) {
      setError(e instanceof ApiError ? e.message : 'Could not update this finding.');
    } finally {
      setBusyId('');
    }
  }

  async function saveNote(issue: Issue) {
    setBusyId(issue.id);
    try {
      const updated = await api.updateIssue(id, issue.id, { note: noteDraft });
      setIssues((prev) => prev.map((i) => (i.id === issue.id ? updated : i)));
      setOpenNoteId('');
    } catch (e) {
      setError(e instanceof ApiError ? e.message : 'Could not save the note.');
    } finally {
      setBusyId('');
    }
  }

  async function copyFix(issue: Issue) {
    const text = issue.ai_fix || `${issue.recommendation}\n\nPage: ${issue.page_url}\nRule: ${issue.rule_id}`;
    try {
      await navigator.clipboard.writeText(text);
      setCopiedId(issue.id);
      setTimeout(() => setCopiedId(''), 1500);
    } catch {
      setError('Clipboard is not available in this browser.');
    }
  }

  async function rerun() {
    setRerunning(true);
    try {
      const next = await api.rerunScan(id);
      navigate(`/app/scans/${next.id}/live`);
    } catch (e) {
      setError(e instanceof ApiError ? e.message : 'Could not start a new audit.');
      setRerunning(false);
    }
  }

  if (loading) return <Loading label="Loading repair workspace…" />;
  if (error && !scan) return <ErrorBanner message={error} onRetry={load} />;
  if (!scan) return <ErrorBanner message="Scan not found." />;

  return (
    <div className="animate-fade-in space-y-6">
      <div className="flex flex-col gap-4 xl:flex-row xl:items-end xl:justify-between">
        <div>
          <Link to={`/app/scans/${id}`} className="inline-flex items-center gap-1.5 text-xs text-mist-400 hover:text-white"><Icon name="arrow" className="h-3.5 w-3.5 rotate-180" /> {hostOf(scan.url)} audit overview</Link>
          <SectionLabel><span className="mt-3 block">Repair workspace</span></SectionLabel>
          <h1 className="mt-1.5 text-2xl font-semibold tracking-tight text-white sm:text-3xl">Fix what matters, track what is done.</h1>
          <p className="mt-1.5 max-w-2xl text-sm text-mist-400">Work through findings, add notes and mark them resolved. Updates change this audit only; copy a suggestion and apply it in your own codebase to fix the live website.</p>
        </div>
        <div className="flex flex-wrap items-center gap-2">
          <Button variant="secondary" onClick={rerun} disabled={rerunning}>{rerunning ? <Spinner /> : <Icon name="refresh" className="h-4 w-4" />} Re-run audit</Button>
          <Link to={`/app/scans/${id}/report`} className={buttonClass('primary', 'md')}><Icon name="file" className="h-4 w-4" /> Report</Link>
        </div>
      </div>

      {error && <ErrorBanner message={error} onRetry={load} />}

      <div className="grid gap-4 lg:grid-cols-12">
        <Card className="p-6 lg:col-span-7">
          <div className="flex items-center justify-between">
            <div>
              <h2 className="text-base font-semibold text-white">Progress</h2>
              <p className="mt-1 text-xs text-mist-400">{resolvedCount} of {issues.length} findings resolved</p>
            </div>
            <div className="text-right">
              <div className="font-mono text-2xl font-semibold text-white">{pct}%</div>
              <div className="text-[11px] text-mist-400">Complete</div>
            </div>
          </div>
          <div className="mt-4"><ScoreBar score={pct} height={8} color="#34d399" /></div>
          <div className="mt-4 grid grid-cols-5 gap-2">
            {CATEGORY_ORDER.map((c) => {
              const total = issues.filter((i) => i.category === c).length;
              const done = issues.filter((i) => i.category === c && i.resolved).length;
              return (
                <div key={c} className="rounded-lg border border-ink-700/70 bg-ink-900/50 px-2 py-2 text-center">
                  <div className="text-xs font-semibold text-white">{done}/{total}</div>
                  <div className="mt-0.5 text-[10px] text-mist-400">{CATEGORY_META[c].short}</div>
                </div>
              );
            })}
          </div>
        </Card>
        <Card className="p-6 lg:col-span-5">
          <h2 className="text-base font-semibold text-white">Compare with another scan</h2>
          <p className="mt-1 text-xs text-mist-400">See new issues, fixed issues and score changes since a previous audit.</p>
          <div className="mt-3 flex gap-2">
            <label htmlFor="repair-compare" className="sr-only">Select scan to compare</label>
            <select id="repair-compare" value={compareTo} onChange={(e) => setCompareTo(e.target.value)} className="min-w-0 flex-1 rounded-lg border border-ink-600 bg-ink-950/70 px-3 py-2 text-sm text-mist-200 focus:border-electric-400/60 focus:outline-none">
              <option value="">Select a scan…</option>
              {allScans.map((s) => <option key={s.id} value={s.id}>{formatDate(s.created_at)} · score {s.overall_score}</option>)}
            </select>
            <Button variant="secondary" disabled={!compareTo} onClick={() => navigate(`/app/compare?a=${id}&b=${compareTo}`)}>Compare</Button>
          </div>
          <div className="mt-4 flex items-center justify-between text-xs">
            <span className="text-mist-400">Current score</span>
            <span className="font-semibold" style={{ color: scoreColor(scan.overall_score) }}>{scan.overall_score ?? '—'} / 100 · Grade {scan.scores?.overall?.grade ?? '—'}</span>
          </div>
        </Card>
      </div>

      {/* Filters */}
      <Card className="p-4">
        <div className="flex flex-col gap-3 xl:flex-row xl:items-center xl:justify-between">
          <div className="flex flex-wrap gap-1.5">
            {(['open', 'all', 'resolved'] as const).map((f) => (
              <button key={f} onClick={() => setStatusFilter(f)} className={`rounded-lg px-3 py-1.5 text-xs font-medium capitalize ${statusFilter === f ? 'bg-electric-500/15 text-white' : 'text-mist-300 hover:text-white'}`}>
                {f} ({f === 'all' ? issues.length : f === 'open' ? issues.length - resolvedCount : resolvedCount})
              </button>
            ))}
          </div>
          <div className="flex flex-wrap gap-2">
            <select aria-label="Filter by category" value={categoryFilter} onChange={(e) => setCategoryFilter(e.target.value as any)} className="rounded-lg border border-ink-600 bg-ink-950/70 px-2.5 py-1.5 text-xs text-mist-200 focus:border-electric-400/60 focus:outline-none">
              <option value="all">All categories</option>
              {CATEGORY_ORDER.map((c) => <option key={c} value={c}>{CATEGORY_META[c].label}</option>)}
            </select>
            <select aria-label="Filter by severity" value={severityFilter} onChange={(e) => setSeverityFilter(e.target.value)} className="rounded-lg border border-ink-600 bg-ink-950/70 px-2.5 py-1.5 text-xs text-mist-200 focus:border-electric-400/60 focus:outline-none">
              <option value="all">All severities</option>
              {SEVERITY_ORDER.map((s) => <option key={s} value={s}>{SEVERITY_META[s].label}</option>)}
            </select>
          </div>
        </div>
      </Card>

      <div className="space-y-2.5">
        {filtered.map((issue) => (
          <Card key={issue.id} className={`p-4 ${issue.resolved ? 'opacity-65' : ''}`}>
            <div className="flex flex-col gap-3 sm:flex-row sm:items-start">
              <button onClick={() => toggle(issue)} disabled={busyId === issue.id} aria-label={issue.resolved ? 'Reopen finding' : 'Mark finding resolved'} className={`mt-0.5 flex h-5 w-5 shrink-0 items-center justify-center rounded-md border transition-colors ${issue.resolved ? 'border-emerald-400/60 bg-emerald-500/20 text-emerald-300' : 'border-ink-500 bg-ink-950 text-transparent hover:border-electric-400'}`}>
                {busyId === issue.id ? <Spinner className="h-3 w-3 text-mist-300" /> : <Icon name="check" className="h-3.5 w-3.5" strokeWidth={2.4} />}
              </button>
              <div className="min-w-0 flex-1">
                <div className="flex flex-wrap items-center gap-2">
                  <SeverityBadge severity={issue.severity} />
                  <span className="rounded-md border border-ink-600 bg-ink-900/60 px-1.5 py-0.5 text-[10px] text-mist-400">{CATEGORY_META[issue.category].short}</span>
                  {issue.resolved && <span className="text-[11px] font-semibold text-emerald-300">Resolved</span>}
                  <span className="font-mono text-[10px] text-mist-400">{issue.rule_id}</span>
                </div>
                <div className={`mt-1.5 text-sm font-medium ${issue.resolved ? 'text-mist-400 line-through' : 'text-white'}`}>{issue.title}</div>
                <div className="mt-0.5 truncate text-xs text-mist-400">{issue.page_url}</div>
                <div className="mt-1.5 text-xs leading-relaxed text-mist-300">{issue.recommendation}</div>
                {issue.note && openNoteId !== issue.id && <div className="mt-2 rounded-lg border border-electric-400/20 bg-electric-500/[0.05] px-2.5 py-1.5 text-xs text-electric-100"><span className="font-semibold">Note: </span>{issue.note}</div>}
                {openNoteId === issue.id && (
                  <div className="mt-2">
                    <textarea value={noteDraft} onChange={(e) => setNoteDraft(e.target.value)} rows={3} aria-label="Note for this finding" placeholder="What did you change, or what is left to do?" className="w-full rounded-lg border border-ink-600 bg-ink-950/70 p-2.5 text-xs text-mist-100 placeholder:text-mist-400 focus:border-electric-400/60 focus:outline-none" />
                    <div className="mt-1.5 flex gap-2">
                      <Button size="sm" onClick={() => saveNote(issue)} disabled={busyId === issue.id}>Save note</Button>
                      <Button size="sm" variant="ghost" onClick={() => setOpenNoteId('')}>Cancel</Button>
                    </div>
                  </div>
                )}
              </div>
              <div className="flex shrink-0 flex-wrap gap-1.5 sm:flex-col">
                <button onClick={() => copyFix(issue)} className={buttonClass('subtle', 'sm')}><Icon name={copiedId === issue.id ? 'check' : 'copy'} className="h-3.5 w-3.5" /> {copiedId === issue.id ? 'Copied' : 'Copy fix'}</button>
                <button onClick={() => { setOpenNoteId(openNoteId === issue.id ? '' : issue.id); setNoteDraft(issue.note || ''); }} className={buttonClass('subtle', 'sm')}><Icon name="file" className="h-3.5 w-3.5" /> {issue.note ? 'Edit note' : 'Add note'}</button>
                <Link to={`/app/scans/${id}/issues/${issue.id}`} className={buttonClass('ghost', 'sm')}>Details <Icon name="arrow" className="h-3.5 w-3.5" /></Link>
              </div>
            </div>
          </Card>
        ))}
        {filtered.length === 0 && (
          issues.length === 0 ? (
            <EmptyState icon="check" title="No findings to repair" body="This scan has no issues in the repair workspace." />
          ) : (
            <EmptyState icon="check" title={statusFilter === 'open' ? 'No open findings' : 'Nothing matches these filters'} body={statusFilter === 'open' ? 'Every finding in this view is marked resolved. Switch to All to review them.' : 'Change the filters to see more findings.'} />
          )
        )}
      </div>
    </div>
  );
}
