import { useCallback, useEffect, useRef, useState } from 'react';
import { Link, useNavigate, useParams } from 'react-router-dom';
import { api, ApiError, type Issue, type Scan } from '../lib/api';
import { hostOf } from '../lib/format';
import { Button, Card, ErrorBanner, Icon, SectionLabel, SeverityBadge, Spinner, buttonClass } from '../components/ui';

export default function LiveScan() {
  const { id = '' } = useParams();
  const navigate = useNavigate();
  const [scan, setScan] = useState<Scan | null>(null);
  const [issues, setIssues] = useState<Issue[]>([]);
  const [error, setError] = useState('');
  const [cancelling, setCancelling] = useState(false);
  const finished = useRef(false);

  const load = useCallback(async () => {
    try {
      const [s, iss] = await Promise.all([api.scan(id), api.issues(id)]);
      setScan(s);
      setIssues(iss);
      if ((s.status === 'completed' || s.status === 'cancelled') && !finished.current) {
        finished.current = true;
        setTimeout(() => navigate(`/app/scans/${id}`, { replace: true }), 650);
      }
    } catch (e) {
      setError(e instanceof ApiError ? e.message : 'Could not reach the scan.');
    }
  }, [id, navigate]);

  useEffect(() => {
    load();
    const timer = setInterval(() => {
      if (!finished.current) load();
    }, 700);
    return () => clearInterval(timer);
  }, [load]);

  async function cancel() {
    setCancelling(true);
    try {
      await api.cancelScan(id);
      finished.current = false;
      await load();
    } catch (e) {
      setError(e instanceof ApiError ? e.message : 'Could not cancel the scan.');
    } finally {
      setCancelling(false);
    }
  }

  if (error && !scan) return <ErrorBanner message={error} onRetry={load} />;
  if (!scan) return <div className="flex items-center gap-3 py-20 text-sm text-mist-400"><Spinner /> Preparing scan…</div>;

  const shown = Math.min(scan.pages_found || scan.pages_crawled, scan.max_pages);
  const pct = Math.min(100, Math.round((shown / Math.max(1, scan.max_pages)) * 100));
  const isDone = scan.status === 'completed';
  const isCancelled = scan.status === 'cancelled';
  const isFailed = scan.status === 'failed';

  return (
    <div className="mx-auto max-w-4xl animate-fade-in">
      <SectionLabel>Live scan</SectionLabel>
      <div className="mt-2 flex flex-col justify-between gap-3 sm:flex-row sm:items-end">
        <div>
          <h1 className="text-2xl font-semibold tracking-tight text-white sm:text-3xl">{hostOf(scan.url)}</h1>
          <p className="mt-1 break-all text-sm text-mist-400">{scan.url} · depth {scan.depth} · limit {scan.max_pages} pages</p>
        </div>
        <div className="flex gap-2">
          {(scan.status === 'running' || scan.status === 'queued') && (
            <Button variant="danger" onClick={cancel} disabled={cancelling}>
              {cancelling ? <Spinner /> : <Icon name="stop" className="h-3.5 w-3.5" />} Cancel scan
            </Button>
          )}
          {isFailed && <Link to="/app/new" className={buttonClass('primary', 'md')}>Try again</Link>}
          {isCancelled && <button onClick={() => load()} className={buttonClass('secondary', 'md')}><Icon name="refresh" className="h-4 w-4" /> Refresh</button>}
        </div>
      </div>

      <Card className="mt-6 overflow-hidden p-6">
        <div className="flex items-center justify-between gap-4">
          <div className="flex items-center gap-3">
            <span className={`flex h-10 w-10 items-center justify-center rounded-xl border ${isDone ? 'border-emerald-500/30 bg-emerald-500/10 text-emerald-300' : isFailed ? 'border-red-500/30 bg-red-500/10 text-red-300' : 'border-electric-400/30 bg-electric-500/10 text-electric-300'}`}>
              {isDone ? <Icon name="check" className="h-5 w-5" /> : isFailed ? <Icon name="alert" className="h-5 w-5" /> : <Spinner className="h-5 w-5" />}
            </span>
            <div>
              <div className="text-sm font-semibold text-white">{isDone ? 'Scan complete. Opening results…' : isCancelled ? 'Scan cancelled' : isFailed ? 'Scan failed' : scan.progress_message || 'Starting scan'}</div>
              <div className="mt-0.5 text-xs text-mist-400">Pages found: {scan.pages_found} · Crawled: {scan.pages_crawled} · Findings: {issues.length}</div>
            </div>
          </div>
          <div className="font-mono text-2xl font-semibold text-white">{pct}%</div>
        </div>

        <div className="relative mt-5 h-2 overflow-hidden rounded-full bg-ink-700">
          <div className="h-full rounded-full bg-gradient-to-r from-electric-500 to-cyan-400 transition-[width] duration-500" style={{ width: `${pct}%` }} />
          {(scan.status === 'running' || scan.status === 'queued') && <div className="animate-scan absolute inset-y-0 w-1/3" aria-hidden="true" />}
        </div>

        {scan.error && <div className="mt-4"><ErrorBanner message={scan.error} /></div>}
        {isFailed && !scan.error && <p className="mt-3 text-sm text-mist-400">The scan failed before any page could be analyzed.</p>}

        <div className="mt-6 grid gap-3 sm:grid-cols-3">
          {[
            { label: '1 · Discover', desc: 'robots.txt and sitemap.xml', active: true },
            { label: '2 · Crawl', desc: 'Fetch permitted public pages', active: scan.pages_crawled > 0 || isDone },
            { label: '3 · Analyze', desc: 'Rules, checks and scoring', active: issues.length > 0 || isDone },
          ].map((step) => (
            <div key={step.label} className={`rounded-xl border p-3.5 ${step.active ? 'border-electric-400/30 bg-electric-500/[0.06]' : 'border-ink-700/70 bg-ink-900/40'}`}>
              <div className="text-xs font-semibold text-white">{step.label}</div>
              <div className="mt-0.5 text-[11px] text-mist-400">{step.desc}</div>
            </div>
          ))}
        </div>
      </Card>

      <div className="mt-6">
        <div className="flex items-center justify-between">
          <h2 className="text-sm font-semibold text-white">Findings as they arrive</h2>
          <span className="text-xs text-mist-400">{issues.length} found</span>
        </div>
        <div className="mt-3 space-y-2">
          {issues.slice(0, 12).map((issue) => (
            <Link key={issue.id} to={`/app/scans/${id}/issues/${issue.id}`} className="panel panel-hover flex items-start gap-3 p-3.5">
              <SeverityBadge severity={issue.severity} />
              <div className="min-w-0 flex-1">
                <div className="truncate text-sm font-medium text-white">{issue.title}</div>
                <div className="mt-0.5 truncate text-xs text-mist-400">{issue.page_url}</div>
              </div>
              <Icon name="arrow" className="mt-0.5 h-4 w-4 shrink-0 text-mist-400" />
            </Link>
          ))}
          {issues.length === 0 && (
            <div className="rounded-xl border border-dashed border-ink-600 px-4 py-8 text-center text-sm text-mist-400">
              Results appear here as each page is analyzed.
            </div>
          )}
        </div>
      </div>
    </div>
  );
}
