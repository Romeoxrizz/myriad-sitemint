import { useCallback, useEffect, useMemo, useState } from 'react';
import { Link, useNavigate, useParams } from 'react-router-dom';
import { PolarAngleAxis, PolarGrid, PolarRadiusAxis, Radar, RadarChart, ResponsiveContainer, Tooltip } from 'recharts';
import { api, ApiError, getAIConfig, type Issue, type Meta, type PageInfo, type Scan } from '../lib/api';
import { CATEGORY_META, CATEGORY_ORDER, SEVERITY_META, SEVERITY_ORDER, formatBytes, formatDate, formatMs, gradeFor, hostOf, scoreColor, statusLabel } from '../lib/format';
import { Button, Card, ErrorBanner, Icon, Loading, ScoreBar, ScoreRing, SectionLabel, SeverityBadge, Spinner, StatusPill, buttonClass } from '../components/ui';

const SEV_RANK: Record<string, number> = { critical: 0, high: 1, medium: 2, low: 3, informational: 4 };

export default function Overview() {
  const { id = '' } = useParams();
  const navigate = useNavigate();
  const [scan, setScan] = useState<Scan | null>(null);
  const [issues, setIssues] = useState<Issue[]>([]);
  const [pages, setPages] = useState<PageInfo[]>([]);
  const [allScans, setAllScans] = useState<Scan[]>([]);
  const [meta, setMeta] = useState<Meta | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');
  const [aiBusy, setAiBusy] = useState(false);
  const [aiNote, setAiNote] = useState('');
  const [compareTo, setCompareTo] = useState('');
  const [rerunning, setRerunning] = useState(false);

  const load = useCallback(async () => {
    setLoading(true);
    setError('');
    try {
      const [s, iss, pg, list, m] = await Promise.all([api.scan(id), api.issues(id), api.pages(id), api.scans(50), api.meta()]);
      setScan(s);
      setIssues(iss);
      setPages(pg);
      setAllScans(list.filter((x) => x.status === 'completed' && x.id !== id));
      setMeta(m);
    } catch (e) {
      setError(e instanceof ApiError ? e.message : 'Could not load the scan.');
    } finally {
      setLoading(false);
    }
  }, [id]);

  useEffect(() => {
    load();
  }, [load]);

  const openIssues = useMemo(() => issues.filter((i) => !i.resolved), [issues]);
  const resolvedCount = issues.length - openIssues.length;
  const priority = useMemo(() => [...openIssues].sort((a, b) => (SEV_RANK[a.severity] ?? 9) - (SEV_RANK[b.severity] ?? 9)).slice(0, 8), [openIssues]);
  const radarData = useMemo(() => CATEGORY_ORDER.map((c) => ({ subject: CATEGORY_META[c].short, score: scan?.scores?.categories?.[c]?.score ?? 0, fullMark: 100 })), [scan]);

  async function generateSummary() {
    setAiBusy(true);
    setAiNote('');
    try {
      const saved = getAIConfig();
      const cfg = saved.api_key || saved.api_base || saved.model ? saved : undefined;
      const res = await api.aiSummary(id, cfg);
      setScan((prev) => (prev ? { ...prev, ai_summary: res.ai_summary } : prev));
      setAiNote('');
    } catch (e) {
      setAiNote(e instanceof ApiError ? e.message : 'AI request failed.');
    } finally {
      setAiBusy(false);
    }
  }

  async function rerun() {
    setRerunning(true);
    try {
      const next = await api.rerunScan(id);
      navigate(`/app/scans/${next.id}/live`);
    } catch (e) {
      setError(e instanceof ApiError ? e.message : 'Could not start a new scan.');
      setRerunning(false);
    }
  }

  if (loading) return <Loading label="Loading audit overview…" />;
  if (error && !scan) return <ErrorBanner message={error} onRetry={load} />;
  if (!scan) return <ErrorBanner message="Scan not found." />;

  const aiConfigured = !!meta?.features.ai_configured || !!getAIConfig().api_key;
  const scores = scan.scores;

  return (
    <div className="animate-fade-in space-y-6">
      {/* Header */}
      <div className="flex flex-col gap-4 xl:flex-row xl:items-end xl:justify-between">
        <div className="min-w-0">
          <Link to="/app" className="inline-flex items-center gap-1.5 text-xs text-mist-400 hover:text-white"><Icon name="arrow" className="h-3.5 w-3.5 rotate-180" /> Dashboard</Link>
          <div className="mt-2 flex flex-wrap items-center gap-2.5">
            <h1 className="truncate text-2xl font-semibold tracking-tight text-white sm:text-3xl">{hostOf(scan.url)}</h1>
            <StatusPill status={scan.status} />
          </div>
          <p className="mt-1 break-all text-sm text-mist-400">{scan.url} · {formatDate(scan.finished_at || scan.created_at)} · depth {scan.depth} · {pages.length} page(s)</p>
          {scan.status === 'failed' && scan.error && <div className="mt-3"><ErrorBanner message={scan.error} /></div>}
          {scan.status === 'cancelled' && <p className="mt-2 text-xs text-amber-300">This scan was cancelled. Results cover the pages fetched before cancellation.</p>}
        </div>
        <div className="flex flex-wrap items-center gap-2">
          <Button variant="secondary" onClick={rerun} disabled={rerunning}>{rerunning ? <Spinner /> : <Icon name="refresh" className="h-4 w-4" />} Re-run audit</Button>
          <Link to={`/app/scans/${id}/repair`} className={buttonClass('secondary', 'md')}><Icon name="wrench" className="h-4 w-4" /> Repair workspace</Link>
          <Link to={`/app/scans/${id}/report`} className={buttonClass('primary', 'md')}><Icon name="file" className="h-4 w-4" /> Report</Link>
        </div>
      </div>

      {scan.status === 'completed' || scan.status === 'cancelled' ? (
        <>
          {/* Score hero */}
          <div className="grid gap-4 lg:grid-cols-12">
            <Card className="flex flex-col items-center justify-center p-6 lg:col-span-3">
              <ScoreRing score={scan.overall_score} size={168} stroke={11} label="Overall" />
              <div className="mt-3 text-center">
                <div className="text-sm font-semibold" style={{ color: scoreColor(scan.overall_score) }}>Grade {scores?.overall?.grade || gradeFor(scan.overall_score ?? 0)}</div>
                <div className="mt-1 text-xs text-mist-400">{openIssues.length} open · {resolvedCount} resolved</div>
              </div>
            </Card>

            <Card className="p-6 lg:col-span-5">
              <div className="flex items-center justify-between">
                <h2 className="text-base font-semibold text-white">Category scores</h2>
                <span className="text-[11px] text-mist-400">Open a category for its findings</span>
              </div>
              <div className="mt-5 space-y-4">
                {CATEGORY_ORDER.map((c) => {
                  const cat = scores?.categories?.[c];
                  const catOpen = openIssues.filter((i) => i.category === c).length;
                  return (
                    <Link key={c} to={`/app/scans/${id}/${c}`} className="group block">
                      <div className="flex items-center justify-between text-sm">
                        <span className="flex items-center gap-2 font-medium text-mist-100 group-hover:text-white">
                          <span className="h-2 w-2 rounded-full" style={{ background: CATEGORY_META[c].accent }} />
                          {CATEGORY_META[c].label}
                        </span>
                        <span className="flex items-center gap-3 text-xs text-mist-400">
                          <span>{catOpen} open</span>
                          <span className="font-mono text-mist-200">{cat?.score ?? '—'}</span>
                          <span className="w-9 rounded border border-ink-600 px-1 text-center text-[11px]">{cat?.grade ?? '—'}</span>
                        </span>
                      </div>
                      <div className="mt-2"><ScoreBar score={cat?.score ?? 0} color={CATEGORY_META[c].accent} /></div>
                    </Link>
                  );
                })}
              </div>
            </Card>

            <Card className="p-6 lg:col-span-4">
              <h2 className="text-base font-semibold text-white">Issue profile</h2>
              <div className="mt-2 h-48">
                <ResponsiveContainer width="100%" height="100%">
                  <RadarChart data={radarData} outerRadius="72%">
                    <PolarGrid stroke="rgba(125,160,220,0.18)" />
                    <PolarAngleAxis dataKey="subject" tick={{ fill: '#9dabc0', fontSize: 11 }} />
                    <PolarRadiusAxis domain={[0, 100]} tick={false} axisLine={false} />
                    <Radar dataKey="score" stroke="#4d95ff" fill="#2f7bff" fillOpacity={0.28} strokeWidth={2} />
                    <Tooltip contentStyle={{ background: '#0b1019', border: '1px solid rgba(125,160,220,0.2)', borderRadius: 10, fontSize: 12 }} formatter={(v: any) => [`${v} / 100`, 'Score']} />
                  </RadarChart>
                </ResponsiveContainer>
              </div>
              <div className="mt-2 grid grid-cols-5 gap-1.5">
                {SEVERITY_ORDER.map((sev) => (
                  <div key={sev} className="rounded-lg border border-ink-700/70 bg-ink-900/50 px-2 py-2 text-center" title={SEVERITY_META[sev].label}>
                    <div className="text-sm font-semibold" style={{ color: SEVERITY_META[sev].color }}>{issues.filter((i) => i.severity === sev).length}</div>
                    <div className="mt-0.5 text-[10px] text-mist-400">{SEVERITY_META[sev].label}</div>
                  </div>
                ))}
              </div>
            </Card>
          </div>

          {/* AI summary + Compare */}
          <div className="grid gap-4 lg:grid-cols-12">
            <Card className="p-6 lg:col-span-8">
              <div className="flex flex-wrap items-center justify-between gap-3">
                <div className="flex items-center gap-2">
                  <Icon name="sparkles" className="h-4 w-4 text-electric-300" />
                  <h2 className="text-base font-semibold text-white">AI repair plan <span className="ml-1 text-xs font-normal text-mist-400">optional</span></h2>
                </div>
                {aiConfigured ? (
                  <Button variant="secondary" size="sm" onClick={generateSummary} disabled={aiBusy}>
                    {aiBusy ? <Spinner className="h-3.5 w-3.5" /> : <Icon name="sparkles" className="h-3.5 w-3.5" />}
                    {scan.ai_summary ? 'Regenerate plan' : 'Generate plan'}
                  </Button>
                ) : (
                  <Link to="/app/settings" className={buttonClass('ghost', 'sm')}>Configure AI <Icon name="arrow" className="h-3.5 w-3.5" /></Link>
                )}
              </div>
              {aiNote && <div className="mt-3"><ErrorBanner message={aiNote} /></div>}
              {scan.ai_summary ? (
                <div className="mt-4">
                  <pre className="whitespace-pre-wrap rounded-xl border border-ink-700/70 bg-ink-950/70 p-4 font-sans text-sm leading-relaxed text-mist-200">{scan.ai_summary}</pre>
                  <p className="mt-2 text-[11px] text-mist-400">AI suggestion. Review before you use it. AI never changes a live website.</p>
                </div>
              ) : (
                <p className="mt-3 text-sm leading-relaxed text-mist-400">
                  The audit works fully without AI. {aiConfigured ? 'Generate a short prioritized repair plan from the findings above.' : 'Add an OpenAI-compatible endpoint in Settings to get plain-language explanations and suggested fixes.'}
                </p>
              )}
            </Card>

            <Card className="p-6 lg:col-span-4">
              <h2 className="text-base font-semibold text-white">Compare scans</h2>
              <p className="mt-1 text-sm text-mist-400">See what improved and what is new since another audit.</p>
              <label htmlFor="compare-select" className="sr-only">Select a scan to compare</label>
              <select id="compare-select" value={compareTo} onChange={(e) => setCompareTo(e.target.value)} className="mt-4 w-full rounded-lg border border-ink-600 bg-ink-950/70 px-3 py-2.5 text-sm text-mist-200 focus:border-electric-400/60 focus:outline-none">
                <option value="">Select a previous scan…</option>
                {allScans.map((s) => (
                  <option key={s.id} value={s.id}>{hostOf(s.url)} · {s.overall_score} · {formatDate(s.created_at)}</option>
                ))}
              </select>
              <Button className="mt-3 w-full" variant="secondary" disabled={!compareTo} onClick={() => navigate(`/app/compare?a=${id}&b=${compareTo}`)}>
                Compare <Icon name="arrow" className="h-4 w-4" />
              </Button>
              {allScans.length === 0 && <p className="mt-3 text-xs text-mist-400">Run another audit of this site (Re-run audit) to unlock comparisons.</p>}
            </Card>
          </div>

          {/* Priority issues */}
          <Card className="p-6">
            <div className="flex items-center justify-between">
              <div>
                <h2 className="text-base font-semibold text-white">Priority findings</h2>
                <p className="mt-0.5 text-xs text-mist-400">Open issues sorted by severity</p>
              </div>
              <Link to={`/app/scans/${id}/repair`} className="text-xs font-medium text-electric-300 hover:text-white">Open repair workspace</Link>
            </div>
            <div className="mt-4 space-y-2">
              {priority.map((issue) => (
                <Link key={issue.id} to={`/app/scans/${id}/issues/${issue.id}`} className="flex items-start gap-3 rounded-xl border border-ink-700/70 bg-ink-850/50 p-3.5 transition-colors hover:border-electric-400/40">
                  <SeverityBadge severity={issue.severity} />
                  <div className="min-w-0 flex-1">
                    <div className="text-sm font-medium text-white">{issue.title}</div>
                    <div className="mt-0.5 truncate text-xs text-mist-400">{issue.page_url} · {issue.rule_id}</div>
                  </div>
                  <span className="hidden rounded-md border border-ink-600 px-2 py-0.5 text-[11px] text-mist-400 sm:inline">{issue.fix_difficulty} fix</span>
                  <Icon name="arrow" className="mt-0.5 h-4 w-4 shrink-0 text-mist-400" />
                </Link>
              ))}
              {priority.length === 0 && <div className="rounded-xl border border-emerald-500/20 bg-emerald-500/[0.06] p-5 text-sm text-emerald-200">No open findings. This audit is clean.</div>}
            </div>
          </Card>

          {/* Categories */}
          <div className="grid gap-4 md:grid-cols-2 xl:grid-cols-3">
            {CATEGORY_ORDER.map((c) => {
              const catIssues = issues.filter((i) => i.category === c);
              const catOpen = catIssues.filter((i) => !i.resolved);
              const cat = scores?.categories?.[c];
              return (
                <Card key={c} hover className="flex flex-col p-5">
                  <div className="flex items-start justify-between">
                    <div>
                      <div className="flex items-center gap-2 text-sm font-semibold text-white"><span className="h-2 w-2 rounded-full" style={{ background: CATEGORY_META[c].accent }} />{CATEGORY_META[c].label}</div>
                      <p className="mt-1.5 text-xs leading-relaxed text-mist-400">{CATEGORY_META[c].blurb}</p>
                    </div>
                    <div className="text-right">
                      <div className="font-mono text-lg font-semibold" style={{ color: scoreColor(cat?.score) }}>{cat?.score ?? '—'}</div>
                      <div className="text-[10px] uppercase tracking-wider text-mist-400">Grade {cat?.grade ?? '—'}</div>
                    </div>
                  </div>
                  <div className="mt-3"><ScoreBar score={cat?.score ?? 0} color={CATEGORY_META[c].accent} /></div>
                  <div className="mt-4 flex flex-wrap gap-1.5">
                    {SEVERITY_ORDER.map((sev) => {
                      const n = catIssues.filter((i) => i.severity === sev).length;
                      if (!n) return null;
                      return <span key={sev} className="rounded-md border px-1.5 py-0.5 text-[10px] font-semibold" style={{ color: SEVERITY_META[sev].color, borderColor: SEVERITY_META[sev].color + '44', background: SEVERITY_META[sev].color + '14' }}>{n} {SEVERITY_META[sev].label}</span>;
                    })}
                    {catIssues.length === 0 && <span className="text-xs text-emerald-300">No findings</span>}
                  </div>
                  <div className="mt-4 flex-1 space-y-1.5">
                    {catOpen.slice(0, 3).map((i) => (
                      <Link key={i.id} to={`/app/scans/${id}/issues/${i.id}`} className="flex items-center gap-2 text-xs text-mist-300 hover:text-white">
                        <Icon name="arrow" className="h-3 w-3 shrink-0 text-mist-400" /><span className="truncate">{i.title}</span>
                      </Link>
                    ))}
                    {catOpen.length > 3 && <div className="text-[11px] text-mist-400">+{catOpen.length - 3} more open</div>}
                  </div>
                  <Link to={`/app/scans/${id}/${c}`} className={`${buttonClass('subtle', 'sm')} mt-4 w-full`}>Open {CATEGORY_META[c].label} analysis <Icon name="arrow" className="h-3.5 w-3.5" /></Link>
                </Card>
              );
            })}
          </div>

          {/* Pages & methodology */}
          <div className="grid gap-4 lg:grid-cols-12">
            <Card className="overflow-hidden lg:col-span-8">
              <div className="flex items-center justify-between px-6 py-4">
                <h2 className="text-base font-semibold text-white">Pages analyzed</h2>
                <span className="text-xs text-mist-400">{pages.length} page(s)</span>
              </div>
              <div className="max-h-[420px] overflow-auto">
                <table className="w-full text-left text-sm">
                  <thead className="sticky top-0 border-y border-ink-700/70 bg-ink-900 text-[11px] uppercase tracking-wider text-mist-400">
                    <tr><th className="px-6 py-2.5 font-medium">URL</th><th className="px-3 py-2.5 font-medium">Status</th><th className="px-3 py-2.5 font-medium">Title</th><th className="px-3 py-2.5 font-medium">Size</th><th className="px-3 py-2.5 font-medium">Time</th></tr>
                  </thead>
                  <tbody>
                    {pages.map((p) => (
                      <tr key={p.id} className="border-b border-ink-700/50 align-top last:border-0">
                        <td className="max-w-[260px] px-6 py-3"><div className="truncate font-mono text-xs text-mist-200" title={p.final_url}>{p.url}</div>{p.fetch_error && <div className="mt-0.5 text-[11px] text-red-300">{p.fetch_error}</div>}</td>
                        <td className="px-3 py-3"><span className={`rounded-md px-1.5 py-0.5 font-mono text-[11px] ${p.status_code && p.status_code < 300 ? 'bg-emerald-500/10 text-emerald-300' : p.status_code && p.status_code < 400 ? 'bg-amber-500/10 text-amber-300' : 'bg-red-500/10 text-red-300'}`}>{p.status_code ?? 'ERR'}</span></td>
                        <td className="max-w-[220px] px-3 py-3"><div className="truncate text-xs text-mist-300" title={p.title || ''}>{p.title || '—'}</div></td>
                        <td className="whitespace-nowrap px-3 py-3 text-xs text-mist-400">{formatBytes(p.size_bytes)}</td>
                        <td className="whitespace-nowrap px-3 py-3 text-xs text-mist-400">{formatMs(p.response_time_ms)}</td>
                      </tr>
                    ))}
                    {pages.length === 0 && <tr><td colSpan={5} className="px-6 py-8 text-center text-sm text-mist-400">No pages were crawled. {scan.status === 'cancelled' ? 'The scan was cancelled early.' : 'Robots.txt may block crawling, or the home page failed to load.'}</td></tr>}
                  </tbody>
                </table>
              </div>
            </Card>

            <Card className="p-6 lg:col-span-4">
              <h2 className="text-base font-semibold text-white">How scoring works</h2>
              <p className="mt-2 text-sm leading-relaxed text-mist-300">{scores?.method || meta?.scoring.method}</p>
              <div className="mt-4 space-y-2 text-xs text-mist-400">
                {meta && Object.entries(meta.scoring.severity_deduction).map(([sev, val]) => (
                  <div key={sev} className="flex items-center justify-between border-b border-ink-700/50 pb-2 last:border-0">
                    <span className="capitalize">{sev}</span><span className="font-mono text-mist-200">−{val} points</span>
                  </div>
                ))}
              </div>
              {scan.weights && (
                <div className="mt-4">
                  <SectionLabel>Weights used</SectionLabel>
                  <div className="mt-2 grid grid-cols-2 gap-1.5 text-xs">
                    {CATEGORY_ORDER.map((c) => <div key={c} className="flex justify-between rounded-md border border-ink-700/60 bg-ink-900/50 px-2 py-1.5"><span className="text-mist-400">{CATEGORY_META[c].short}</span><span className="font-mono text-mist-200">{Math.round((scan.weights?.[c] ?? 0) * 100)}%</span></div>)}
                  </div>
                </div>
              )}
              {scan.pagespeed && (
                <div className="mt-4 rounded-xl border border-ink-700/70 bg-ink-900/50 p-3 text-xs text-mist-300">
                  <div className="font-semibold text-white">PageSpeed Insights</div>
                  <div className="mt-1">Strategy: {scan.pagespeed.strategy || 'mobile'} · {(scan.pagespeed.metrics || []).length} measured metrics</div>
                </div>
              )}
              <div className="mt-4 rounded-xl border border-amber-500/20 bg-amber-500/[0.05] p-3 text-[11px] leading-relaxed text-amber-200/90">
                Automated accessibility findings are potential issues that need manual review. Security findings describe public configuration only and are not a penetration test.
              </div>
            </Card>
          </div>
        </>
      ) : (
        <Card className="p-8 text-center">
          <div className="text-lg font-semibold text-white">{statusLabel(scan.status)}</div>
          <p className="mt-1 text-sm text-mist-400">{scan.progress_message}</p>
          <div className="mt-4 flex justify-center gap-2">
            <Button onClick={rerun} disabled={rerunning}><Icon name="refresh" className="h-4 w-4" /> Run again</Button>
            <Link to="/app" className={buttonClass('secondary', 'md')}>Dashboard</Link>
          </div>
        </Card>
      )}
    </div>
  );
}
