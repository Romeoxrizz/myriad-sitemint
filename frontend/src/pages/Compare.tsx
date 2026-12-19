import { useCallback, useEffect, useState } from 'react';
import { Link, useNavigate, useSearchParams } from 'react-router-dom';
import { api, ApiError, type Issue, type Scan } from '../lib/api';
import { CATEGORY_META, CATEGORY_ORDER, formatDate, hostOf } from '../lib/format';
import { Button, Card, ErrorBanner, Icon, Loading, ScoreBar, ScoreRing, SectionLabel, SeverityBadge, StatusPill, buttonClass } from '../components/ui';

interface CompareResult {
  base: Scan;
  compare: Scan;
  deltas: { overall: number; categories: Record<string, number> };
  new_issues: Issue[];
  fixed_issues: Issue[];
  still_open: number;
  resolved_in_base: number;
}

export default function Compare() {
  const navigate = useNavigate();
  const [params, setParams] = useSearchParams();
  const a = params.get('a') || '';
  const b = params.get('b') || '';
  const [scans, setScans] = useState<Scan[]>([]);
  const [data, setData] = useState<CompareResult | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');

  const loadList = useCallback(async () => {
    try {
      const list = await api.scans(100);
      setScans(list.filter((s) => s.status === 'completed'));
    } catch (e) {
      setError(e instanceof ApiError ? e.message : 'Could not load scans.');
    }
  }, []);

  useEffect(() => {
    loadList();
  }, [loadList]);

  useEffect(() => {
    if (!a || !b || a === b) {
      setData(null);
      setLoading(false);
      return;
    }
    setLoading(true);
    setError('');
    api.compare(a, b).then(setData).catch((e) => setError(e instanceof ApiError ? e.message : 'Could not compare scans.')).finally(() => setLoading(false));
  }, [a, b]);

  function setPair(base: string, compare: string) {
    const next = new URLSearchParams();
    if (base) next.set('a', base);
    if (compare) next.set('b', compare);
    setParams(next);
  }

  if (loading) return <Loading label="Comparing scans…" />;

  return (
    <div className="animate-fade-in space-y-6">
      <div>
        <SectionLabel>Comparison</SectionLabel>
        <h1 className="mt-2 text-2xl font-semibold tracking-tight text-white sm:text-3xl">Compare scans</h1>
        <p className="mt-1.5 text-sm text-mist-400">See score changes, new issues and fixed issues between two audits.</p>
      </div>

      <Card className="p-5">
        <div className="grid gap-3 sm:grid-cols-[1fr_1fr_auto] sm:items-end">
          <div>
            <label htmlFor="cmp-a" className="text-xs font-medium text-mist-300">Base scan (older)</label>
            <select id="cmp-a" value={a} onChange={(e) => setPair(e.target.value, b)} className="mt-1.5 w-full rounded-lg border border-ink-600 bg-ink-950/70 px-3 py-2.5 text-sm text-mist-200 focus:border-electric-400/60 focus:outline-none">
              <option value="">Select a scan…</option>
              {scans.map((s) => <option key={s.id} value={s.id}>{hostOf(s.url)} · {s.overall_score} · {formatDate(s.created_at)}</option>)}
            </select>
          </div>
          <div>
            <label htmlFor="cmp-b" className="text-xs font-medium text-mist-300">Compare scan (newer)</label>
            <select id="cmp-b" value={b} onChange={(e) => setPair(a, e.target.value)} className="mt-1.5 w-full rounded-lg border border-ink-600 bg-ink-950/70 px-3 py-2.5 text-sm text-mist-200 focus:border-electric-400/60 focus:outline-none">
              <option value="">Select a scan…</option>
              {scans.map((s) => <option key={s.id} value={s.id}>{hostOf(s.url)} · {s.overall_score} · {formatDate(s.created_at)}</option>)}
            </select>
          </div>
          <Button variant="secondary" onClick={() => setPair(b, a)} disabled={!a || !b} title="Swap scans"><Icon name="refresh" className="h-4 w-4" /> Swap</Button>
        </div>
        {a && b && a === b && <p className="mt-3 text-xs text-amber-300">Pick two different scans to compare.</p>}
      </Card>

      {error && <ErrorBanner message={error} />}

      {!data && !error && (
        <Card className="p-10 text-center">
          <Icon name="history" className="mx-auto h-6 w-6 text-mist-400" />
          <div className="mt-3 text-sm font-semibold text-white">Pick two scans to compare</div>
          <p className="mt-1 text-sm text-mist-400">You need at least two completed scans. Re-run an audit from its overview page to create a newer scan.</p>
        </Card>
      )}

      {data && (
        <>
          <div className="flex flex-wrap items-center justify-center gap-4 sm:gap-8">
            <div className="flex items-center gap-4">
              <ScoreRing score={data.base.overall_score} size={92} stroke={7} />
              <div>
                <div className="text-xs font-medium text-mist-400">Base</div>
                <div className="text-sm font-semibold text-white">{hostOf(data.base.url)}</div>
                <div className="mt-1 text-xs text-mist-400">{formatDate(data.base.created_at)}</div>
                <Link to={`/app/scans/${data.base.id}`} className="mt-1 inline-flex items-center gap-1 text-[11px] text-electric-300 hover:text-white">Open scan <Icon name="arrow" className="h-3 w-3" /></Link>
              </div>
            </div>
            <div className="text-center">
              <div className="text-2xl font-semibold tabular-nums" style={{ color: data.deltas.overall > 0 ? '#34d399' : data.deltas.overall < 0 ? '#f87171' : '#94a3b8' }}>
                {data.deltas.overall > 0 ? '+' : ''}{data.deltas.overall}
              </div>
              <div className="text-[11px] uppercase tracking-wider text-mist-400">Overall change</div>
              <div className="mt-1"><Icon name="arrow" className="mx-auto h-5 w-5 text-mist-400" /></div>
            </div>
            <div className="flex items-center gap-4">
              <ScoreRing score={data.compare.overall_score} size={92} stroke={7} />
              <div>
                <div className="text-xs font-medium text-mist-400">Compare</div>
                <div className="text-sm font-semibold text-white">{hostOf(data.compare.url)}</div>
                <div className="mt-1 text-xs text-mist-400">{formatDate(data.compare.created_at)}</div>
                <Link to={`/app/scans/${data.compare.id}`} className="mt-1 inline-flex items-center gap-1 text-[11px] text-electric-300 hover:text-white">Open scan <Icon name="arrow" className="h-3 w-3" /></Link>
              </div>
            </div>
          </div>

          {data.base.url !== data.compare.url && (
            <div className="rounded-xl border border-amber-500/25 bg-amber-500/[0.06] px-4 py-3 text-xs text-amber-200">These scans are for different URLs. Comparisons still work, but the result is most useful for the same site.</div>
          )}

          <div className="grid gap-4 md:grid-cols-2 xl:grid-cols-5">
            {CATEGORY_ORDER.map((c) => {
              const delta = data.deltas.categories[c] ?? 0;
              const baseScore = data.base.scores?.categories?.[c]?.score ?? 0;
              const newScore = data.compare.scores?.categories?.[c]?.score ?? 0;
              const color = delta > 0 ? '#34d399' : delta < 0 ? '#f87171' : '#94a3b8';
              return (
                <Card key={c} className="p-5">
                  <div className="flex items-center justify-between">
                    <span className="flex items-center gap-2 text-sm font-medium text-white"><span className="h-2 w-2 rounded-full" style={{ background: CATEGORY_META[c].accent }} />{CATEGORY_META[c].label}</span>
                    <span className="font-mono text-sm font-semibold" style={{ color }}>{delta > 0 ? '+' : ''}{delta}</span>
                  </div>
                  <div className="mt-3 flex items-baseline gap-2">
                    <span className="text-2xl font-semibold text-white">{newScore}</span>
                    <span className="text-xs text-mist-400">was {baseScore}</span>
                  </div>
                  <div className="mt-3"><ScoreBar score={newScore} color={CATEGORY_META[c].accent} /></div>
                </Card>
              );
            })}
          </div>

          <div className="grid gap-4 sm:grid-cols-3">
            <Card className="p-5 text-center">
              <div className="text-3xl font-semibold text-red-300">{data.new_issues.length}</div>
              <div className="mt-1 text-xs text-mist-400">New issues</div>
            </Card>
            <Card className="p-5 text-center">
              <div className="text-3xl font-semibold text-emerald-300">{data.fixed_issues.length}</div>
              <div className="mt-1 text-xs text-mist-400">Fixed since base</div>
            </Card>
            <Card className="p-5 text-center">
              <div className="text-3xl font-semibold text-mist-100">{data.still_open}</div>
              <div className="mt-1 text-xs text-mist-400">Still present</div>
            </Card>
          </div>

          <div className="grid gap-4 lg:grid-cols-2">
            <Card className="p-5">
              <h2 className="flex items-center gap-2 text-sm font-semibold text-white"><span className="h-2 w-2 rounded-full bg-red-400" /> New issues ({data.new_issues.length})</h2>
              <div className="mt-3 space-y-2">
                {data.new_issues.map((i) => (
                  <Link key={i.id} to={`/app/scans/${data.compare.id}/issues/${i.id}`} className="flex items-start gap-2.5 rounded-lg border border-ink-700/70 bg-ink-900/50 p-3 hover:border-red-400/40">
                    <SeverityBadge severity={i.severity} />
                    <div className="min-w-0 flex-1"><div className="text-xs font-medium text-white">{i.title}</div><div className="mt-0.5 truncate text-[11px] text-mist-400">{i.page_url}</div></div>
                  </Link>
                ))}
                {data.new_issues.length === 0 && <p className="rounded-lg border border-dashed border-ink-600 p-5 text-center text-xs text-mist-400">No new issues appeared.</p>}
              </div>
            </Card>
            <Card className="p-5">
              <h2 className="flex items-center gap-2 text-sm font-semibold text-white"><span className="h-2 w-2 rounded-full bg-emerald-400" /> Fixed since base ({data.fixed_issues.length})</h2>
              <div className="mt-3 space-y-2">
                {data.fixed_issues.map((i) => (
                  <div key={i.id} className="flex items-start gap-2.5 rounded-lg border border-ink-700/70 bg-ink-900/50 p-3 opacity-80">
                    <SeverityBadge severity={i.severity} />
                    <div className="min-w-0 flex-1"><div className="text-xs font-medium text-white line-through">{i.title}</div><div className="mt-0.5 truncate text-[11px] text-mist-400">{i.page_url}</div></div>
                    <span className="rounded-full border border-emerald-500/30 bg-emerald-500/10 px-1.5 py-0.5 text-[10px] font-semibold text-emerald-300">Fixed</span>
                  </div>
                ))}
                {data.fixed_issues.length === 0 && <p className="rounded-lg border border-dashed border-ink-600 p-5 text-center text-xs text-mist-400">No issues disappeared. Check the repair workspace and re-run after fixes.</p>}
              </div>
            </Card>
          </div>

          <div className="flex flex-wrap gap-2">
            <button onClick={() => navigate(`/app/scans/${data.compare.id}/repair`)} className={buttonClass('primary', 'md')}><Icon name="wrench" className="h-4 w-4" /> Open repair workspace</button>
            <button onClick={() => navigate(`/app/scans/${data.compare.id}/report`)} className={buttonClass('secondary', 'md')}><Icon name="file" className="h-4 w-4" /> Open report</button>
            <span className="inline-flex items-center gap-2 text-xs text-mist-400"><StatusPill status={data.compare.status} /> Newest scan</span>
          </div>
        </>
      )}
    </div>
  );
}
