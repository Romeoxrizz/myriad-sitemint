import { useCallback, useEffect, useState } from 'react';
import { Link, useNavigate } from 'react-router-dom';
import { api, ApiError, type Scan } from '../lib/api';
import { CATEGORY_ORDER, formatDate, hostOf } from '../lib/format';
import { Button, Card, EmptyState, ErrorBanner, Icon, Loading, ScoreBar, ScoreRing, SectionLabel, StatusPill, buttonClass } from '../components/ui';

export default function History() {
  const navigate = useNavigate();
  const [scans, setScans] = useState<Scan[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');
  const [busyId, setBusyId] = useState('');
  const [baseId, setBaseId] = useState('');
  const [compareId, setCompareId] = useState('');

  const load = useCallback(async () => {
    setLoading(true);
    setError('');
    try {
      setScans(await api.scans(100));
    } catch (e) {
      setError(e instanceof ApiError ? e.message : 'Could not load scan history.');
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    load();
  }, [load]);

  async function remove(scan: Scan) {
    if (!window.confirm(`Delete the scan for ${hostOf(scan.url)}? This also deletes its pages, findings and notes.`)) return;
    setBusyId(scan.id);
    try {
      await api.deleteScan(scan.id);
      setScans((prev) => prev.filter((s) => s.id !== scan.id));
      if (baseId === scan.id) setBaseId('');
      if (compareId === scan.id) setCompareId('');
    } catch (e) {
      setError(e instanceof ApiError ? e.message : 'Could not delete the scan.');
    } finally {
      setBusyId('');
    }
  }

  const completed = scans.filter((s) => s.status === 'completed');

  if (loading) return <Loading label="Loading scan history…" />;

  return (
    <div className="animate-fade-in space-y-6">
      <div className="flex flex-col justify-between gap-4 sm:flex-row sm:items-end">
        <div>
          <SectionLabel>History</SectionLabel>
          <h1 className="mt-2 text-2xl font-semibold tracking-tight text-white sm:text-3xl">Scan history</h1>
          <p className="mt-1.5 text-sm text-mist-400">Every audit in this workspace, with scores, finding counts and exports.</p>
        </div>
        <Link to="/app/new" className={buttonClass('primary', 'md')}><Icon name="plus" className="h-4 w-4" /> New audit</Link>
      </div>

      {error && <ErrorBanner message={error} onRetry={load} />}

      {completed.length >= 2 && (
        <Card className="p-5">
          <h2 className="text-sm font-semibold text-white">Compare two scans</h2>
          <p className="mt-1 text-xs text-mist-400">Pick an older scan as the base and a newer scan to see score changes, new issues and fixed issues.</p>
          <div className="mt-3 flex flex-col gap-2 sm:flex-row">
            <label htmlFor="hist-base" className="sr-only">Base scan</label>
            <select id="hist-base" value={baseId} onChange={(e) => setBaseId(e.target.value)} className="min-w-0 flex-1 rounded-lg border border-ink-600 bg-ink-950/70 px-3 py-2 text-sm text-mist-200 focus:border-electric-400/60 focus:outline-none">
              <option value="">Base scan (older)…</option>
              {completed.map((s) => <option key={s.id} value={s.id}>{hostOf(s.url)} · {s.overall_score} · {formatDate(s.created_at)}</option>)}
            </select>
            <label htmlFor="hist-compare" className="sr-only">Scan to compare</label>
            <select id="hist-compare" value={compareId} onChange={(e) => setCompareId(e.target.value)} className="min-w-0 flex-1 rounded-lg border border-ink-600 bg-ink-950/70 px-3 py-2 text-sm text-mist-200 focus:border-electric-400/60 focus:outline-none">
              <option value="">Compare scan (newer)…</option>
              {completed.map((s) => <option key={s.id} value={s.id}>{hostOf(s.url)} · {s.overall_score} · {formatDate(s.created_at)}</option>)}
            </select>
            <Button variant="secondary" disabled={!baseId || !compareId || baseId === compareId} onClick={() => navigate(`/app/compare?a=${baseId}&b=${compareId}`)}>Compare <Icon name="arrow" className="h-4 w-4" /></Button>
          </div>
        </Card>
      )}

      {scans.length === 0 ? (
        <EmptyState icon="history" title="No scans yet" body="Start your first audit and it will appear here with its score, findings and reports.">
          <Link to="/app/new" className={buttonClass('primary', 'md')}><Icon name="plus" className="h-4 w-4" /> Start an audit</Link>
        </EmptyState>
      ) : (
        <Card className="overflow-hidden">
          <div className="overflow-x-auto">
            <table className="w-full text-left text-sm">
              <thead className="border-b border-ink-700/70 bg-ink-900/60 text-[11px] uppercase tracking-wider text-mist-400">
                <tr>
                  <th className="px-5 py-3 font-medium">Site</th>
                  <th className="px-4 py-3 font-medium">Status</th>
                  <th className="px-4 py-3 font-medium">Overall</th>
                  <th className="px-4 py-3 font-medium">Categories</th>
                  <th className="px-4 py-3 font-medium">Findings</th>
                  <th className="px-4 py-3 font-medium">Date</th>
                  <th className="px-5 py-3 text-right font-medium">Actions</th>
                </tr>
              </thead>
              <tbody>
                {scans.map((s) => (
                  <tr key={s.id} className="border-b border-ink-700/50 align-middle last:border-0 hover:bg-ink-850/50">
                    <td className="px-5 py-3.5">
                      <Link to={s.status === 'running' || s.status === 'queued' ? `/app/scans/${s.id}/live` : `/app/scans/${s.id}`} className="font-medium text-white hover:text-electric-300">{hostOf(s.url)}</Link>
                      <div className="mt-0.5 max-w-[260px] truncate text-[11px] text-mist-400">{s.url}</div>
                    </td>
                    <td className="px-4 py-3.5"><StatusPill status={s.status} /></td>
                    <td className="px-4 py-3.5"><ScoreRing score={s.overall_score} size={42} stroke={4} /></td>
                    <td className="px-4 py-3.5">
                      <div className="flex items-center gap-2">
                        {CATEGORY_ORDER.map((c) => (
                          <div key={c} className="w-10" title={`${c}: ${s.scores?.categories?.[c]?.score ?? '—'}`}>
                            <ScoreBar score={s.scores?.categories?.[c]?.score ?? 0} height={4} />
                          </div>
                        ))}
                      </div>
                      <div className="mt-1 text-[10px] text-mist-400">{s.pages_found} page(s) found</div>
                    </td>
                    <td className="px-4 py-3.5">
                      {s.issue_counts ? (
                        <div className="flex flex-wrap gap-1 text-[11px]">
                          <span className="text-red-300">{s.issue_counts.critical} crit</span>
                          <span className="text-orange-300">{s.issue_counts.high} high</span>
                          <span className="text-amber-300">{s.issue_counts.medium} med</span>
                          <span className="text-blue-300">{s.issue_counts.low} low</span>
                        </div>
                      ) : <span className="text-xs text-mist-400">—</span>}
                    </td>
                    <td className="whitespace-nowrap px-4 py-3.5 text-xs text-mist-400">{formatDate(s.created_at)}</td>
                    <td className="px-5 py-3.5">
                      <div className="flex items-center justify-end gap-1">
                        <Link to={`/app/scans/${s.id}`} className={buttonClass('ghost', 'sm')} title="Open overview" aria-label="Open overview"><Icon name="eye" className="h-4 w-4" /></Link>
                        <Link to={`/app/scans/${s.id}/report`} className={buttonClass('ghost', 'sm')} title="Report" aria-label="Open report"><Icon name="file" className="h-4 w-4" /></Link>
                        <button onClick={() => remove(s)} disabled={busyId === s.id} className={buttonClass('ghost', 'sm')} title="Delete scan" aria-label="Delete scan"><Icon name="close" className="h-4 w-4" /></button>
                      </div>
                    </td>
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
