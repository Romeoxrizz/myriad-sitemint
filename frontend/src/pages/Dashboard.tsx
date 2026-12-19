import { useCallback, useEffect, useMemo, useState } from 'react';
import { Link } from 'react-router-dom';
import { Bar, BarChart, CartesianGrid, Cell, ResponsiveContainer, Tooltip, XAxis, YAxis } from 'recharts';
import { api, ApiError, type Meta, type Scan } from '../lib/api';
import { CATEGORY_META, CATEGORY_ORDER, formatDate, hostOf, scoreColor, timeAgo } from '../lib/format';
import { Card, EmptyState, ErrorBanner, Icon, Loading, ScoreBar, ScoreRing, SectionLabel, StatusPill, buttonClass } from '../components/ui';

export default function Dashboard() {
  const [scans, setScans] = useState<Scan[]>([]);
  const [meta, setMeta] = useState<Meta | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');

  const load = useCallback(async () => {
    setLoading(true);
    setError('');
    try {
      const [s, m] = await Promise.all([api.scans(30), api.meta()]);
      setScans(s);
      setMeta(m);
    } catch (e) {
      setError(e instanceof ApiError ? e.message : 'Could not load dashboard.');
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    load();
  }, [load]);

  const completed = useMemo(() => scans.filter((s) => s.status === 'completed' && s.overall_score != null), [scans]);
  const avgScore = completed.length ? Math.round(completed.reduce((a, s) => a + (s.overall_score || 0), 0) / completed.length) : null;
  const openHigh = scans.reduce((a, s) => a + ((s.issue_counts?.critical || 0) + (s.issue_counts?.high || 0)), 0);

  const categoryChart = useMemo(() => {
    return CATEGORY_ORDER.map((c) => {
      const vals = completed.map((s) => s.scores?.categories?.[c]?.score).filter((v): v is number => typeof v === 'number');
      const avg = vals.length ? Math.round((vals.reduce((a, b) => a + b, 0) / vals.length) * 10) / 10 : 0;
      return { name: CATEGORY_META[c].short, full: CATEGORY_META[c].label, score: avg, color: CATEGORY_META[c].accent };
    });
  }, [completed]);

  const hasChartData = completed.length > 0;

  if (loading) return <Loading label="Loading dashboard…" />;

  return (
    <div className="animate-fade-in space-y-7">
      <div className="flex flex-col justify-between gap-4 sm:flex-row sm:items-end">
        <div>
          <SectionLabel>Workspace</SectionLabel>
          <h1 className="mt-2 text-2xl font-semibold tracking-tight text-white sm:text-3xl">Dashboard</h1>
          <p className="mt-1.5 text-sm text-mist-400">Your website audits, scores and open issues at a glance.</p>
        </div>
        <div className="flex flex-wrap gap-2">
          <Link to="/app/history" className={buttonClass('secondary', 'md')}><Icon name="history" className="h-4 w-4" /> History</Link>
          <Link to="/app/new" className={buttonClass('primary', 'md')}><Icon name="plus" className="h-4 w-4" /> New audit</Link>
        </div>
      </div>

      {error && <ErrorBanner message={error} onRetry={load} />}

      <div className="grid gap-4 sm:grid-cols-2 xl:grid-cols-4">
        <Card className="flex items-center justify-between p-5">
          <div>
            <div className="text-xs font-medium text-mist-400">Total scans</div>
            <div className="mt-1.5 text-3xl font-semibold text-white">{scans.length}</div>
            <div className="mt-1 text-xs text-mist-400">{completed.length} completed</div>
          </div>
          <div className="flex h-11 w-11 items-center justify-center rounded-xl border border-electric-400/25 bg-electric-500/10 text-electric-300"><Icon name="history" className="h-5 w-5" /></div>
        </Card>
        <Card className="flex items-center justify-between p-5">
          <div>
            <div className="text-xs font-medium text-mist-400">Average health score</div>
            <div className="mt-1.5 text-3xl font-semibold" style={{ color: scoreColor(avgScore) }}>{avgScore ?? '—'}</div>
            <div className="mt-1 text-xs text-mist-400">Across completed scans</div>
          </div>
          <ScoreRing score={avgScore} size={58} stroke={5} />
        </Card>
        <Card className="flex items-center justify-between p-5">
          <div>
            <div className="text-xs font-medium text-mist-400">Critical + high findings</div>
            <div className="mt-1.5 text-3xl font-semibold text-white">{openHigh}</div>
            <div className="mt-1 text-xs text-mist-400">In recent scans</div>
          </div>
          <div className="flex h-11 w-11 items-center justify-center rounded-xl border border-red-500/25 bg-red-500/10 text-red-300"><Icon name="alert" className="h-5 w-5" /></div>
        </Card>
        <Card className="flex items-center justify-between p-5">
          <div>
            <div className="text-xs font-medium text-mist-400">Rules in engine</div>
            <div className="mt-1.5 text-3xl font-semibold text-white">{meta?.rule_count ?? '—'}</div>
            <div className="mt-1 text-xs text-mist-400">Rule-based · AI optional</div>
          </div>
          <div className="flex h-11 w-11 items-center justify-center rounded-xl border border-emerald-500/25 bg-emerald-500/10 text-emerald-300"><Icon name="shield" className="h-5 w-5" /></div>
        </Card>
      </div>

      <div className="grid gap-4 lg:grid-cols-5">
        <Card className="p-6 lg:col-span-3">
          <div className="flex items-center justify-between">
            <div>
              <h2 className="text-base font-semibold text-white">Average category scores</h2>
              <p className="mt-1 text-xs text-mist-400">Real scores from your completed scans</p>
            </div>
            <span className="rounded-md border border-ink-600 bg-ink-800 px-2 py-1 text-[11px] text-mist-400">Last {completed.length || 0} scans</span>
          </div>
          <div className="mt-5 h-64">
            {hasChartData ? (
              <ResponsiveContainer width="100%" height="100%">
                <BarChart data={categoryChart} margin={{ top: 6, right: 8, left: -22, bottom: 0 }}>
                  <CartesianGrid strokeDasharray="3 3" stroke="rgba(125,160,220,0.1)" vertical={false} />
                  <XAxis dataKey="name" tick={{ fill: '#9dabc0', fontSize: 12 }} axisLine={false} tickLine={false} />
                  <YAxis domain={[0, 100]} tick={{ fill: '#7d8ca3', fontSize: 11 }} axisLine={false} tickLine={false} />
                  <Tooltip cursor={{ fill: 'rgba(125,180,255,0.06)' }} contentStyle={{ background: '#0b1019', border: '1px solid rgba(125,160,220,0.2)', borderRadius: 10, fontSize: 12 }} labelStyle={{ color: '#e6ecf5' }} formatter={(v: any) => [`${v} / 100`, 'Average score']} labelFormatter={(_l, p: any) => p?.[0]?.payload?.full || ''} />
                  <Bar dataKey="score" radius={[6, 6, 0, 0]} maxBarSize={46}>
                    {categoryChart.map((c) => <Cell key={c.name} fill={c.color} fillOpacity={0.85} />)}
                  </Bar>
                </BarChart>
              </ResponsiveContainer>
            ) : (
              <EmptyState icon="gauge" title="No completed scans yet" body="Run your first audit to see real category scores here.">
                <Link to="/app/new" className={buttonClass('primary', 'sm')}><Icon name="plus" className="h-4 w-4" /> New audit</Link>
              </EmptyState>
            )}
          </div>
        </Card>

        <Card className="p-6 lg:col-span-2">
          <h2 className="text-base font-semibold text-white">Recent scans</h2>
          <p className="mt-1 text-xs text-mist-400">Latest audits in this workspace</p>
          <div className="mt-4 space-y-2">
            {scans.slice(0, 5).map((s) => (
              <Link key={s.id} to={s.status === 'running' || s.status === 'queued' ? `/app/scans/${s.id}/live` : `/app/scans/${s.id}`} className="flex items-center gap-3 rounded-xl border border-ink-700/70 bg-ink-850/60 p-3 transition-colors hover:border-electric-400/40">
                <ScoreRing score={s.overall_score} size={44} stroke={4} />
                <div className="min-w-0 flex-1">
                  <div className="truncate text-sm font-medium text-white">{hostOf(s.url)}</div>
                  <div className="mt-0.5 flex items-center gap-2 text-[11px] text-mist-400">
                    <StatusPill status={s.status} /> <span>{timeAgo(s.created_at)}</span>
                  </div>
                </div>
                <Icon name="arrow" className="h-4 w-4 text-mist-400" />
              </Link>
            ))}
            {scans.length === 0 && (
              <div className="rounded-xl border border-dashed border-ink-600 p-6 text-center text-sm text-mist-400">
                No scans yet. Start with a URL.
                <div className="mt-3"><Link to="/app/new" className={buttonClass('primary', 'sm')}>New audit</Link></div>
              </div>
            )}
          </div>
        </Card>
      </div>

      {scans.length > 0 && (
        <Card className="overflow-hidden">
          <div className="flex items-center justify-between px-6 py-4">
            <h2 className="text-base font-semibold text-white">Latest results</h2>
            <Link to="/app/history" className="text-xs font-medium text-electric-300 hover:text-white">View all history</Link>
          </div>
          <div className="overflow-x-auto">
            <table className="w-full text-left text-sm">
              <thead className="border-y border-ink-700/70 bg-ink-900/60 text-[11px] uppercase tracking-wider text-mist-400">
                <tr><th className="px-6 py-2.5 font-medium">Site</th><th className="px-4 py-2.5 font-medium">Status</th><th className="px-4 py-2.5 font-medium">Score</th><th className="px-4 py-2.5 font-medium">SEO</th><th className="px-4 py-2.5 font-medium">Perf</th><th className="px-4 py-2.5 font-medium">A11y</th><th className="px-4 py-2.5 font-medium">Security</th><th className="px-4 py-2.5 font-medium">Tech</th><th className="px-4 py-2.5 font-medium">Date</th></tr>
              </thead>
              <tbody>
                {completed.slice(0, 8).map((s) => (
                  <tr key={s.id} className="border-b border-ink-700/50 last:border-0 hover:bg-ink-850/60">
                    <td className="px-6 py-3"><Link to={`/app/scans/${s.id}`} className="font-medium text-white hover:text-electric-300">{hostOf(s.url)}</Link></td>
                    <td className="px-4 py-3"><StatusPill status={s.status} /></td>
                    <td className="px-4 py-3"><span className="font-semibold" style={{ color: scoreColor(s.overall_score) }}>{s.overall_score ?? '—'}</span></td>
                    {CATEGORY_ORDER.map((c) => (
                      <td key={c} className="px-4 py-3">
                        <div className="w-16"><ScoreBar score={s.scores?.categories?.[c]?.score ?? 0} /></div>
                      </td>
                    ))}
                    <td className="whitespace-nowrap px-4 py-3 text-xs text-mist-400">{formatDate(s.created_at)}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </Card>
      )}
    </div>
  );
}
