import { useCallback, useEffect, useState } from 'react';
import { Link, useParams } from 'react-router-dom';
import { api, ApiError } from '../lib/api';
import { hostOf } from '../lib/format';
import { Card, ErrorBanner, Icon, Loading, SectionLabel, buttonClass } from '../components/ui';

const FORMATS = [
  { fmt: 'pdf', label: 'PDF', desc: 'Agency-ready document' },
  { fmt: 'html', label: 'HTML', desc: 'Styled web report' },
  { fmt: 'json', label: 'JSON', desc: 'Structured full data' },
  { fmt: 'csv', label: 'CSV', desc: 'Findings spreadsheet' },
] as const;

export default function ReportViewer() {
  const { id = '' } = useParams();
  const [html, setHtml] = useState('');
  const [url, setUrl] = useState('');
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');

  const load = useCallback(async () => {
    setLoading(true);
    setError('');
    try {
      const s = await api.scan(id);
      setUrl(s.url);
      const res = await fetch(api.reportUrl(id, 'html'));
      if (!res.ok) throw new Error(`Report returned HTTP ${res.status}`);
      setHtml(await res.text());
    } catch (e) {
      setError(e instanceof ApiError ? e.message : e instanceof Error ? e.message : 'Could not build the report.');
    } finally {
      setLoading(false);
    }
  }, [id]);

  useEffect(() => {
    load();
  }, [load]);

  if (loading) return <Loading label="Building report…" />;
  if (error) return <ErrorBanner message={error} onRetry={load} />;

  return (
    <div className="animate-fade-in space-y-5">
      <div className="flex flex-col justify-between gap-4 lg:flex-row lg:items-end">
        <div>
          <Link to={`/app/scans/${id}`} className="inline-flex items-center gap-1.5 text-xs text-mist-400 hover:text-white"><Icon name="arrow" className="h-3.5 w-3.5 rotate-180" /> Back to overview</Link>
          <SectionLabel><span className="mt-3 block">Report viewer</span></SectionLabel>
          <h1 className="mt-1.5 text-2xl font-semibold tracking-tight text-white sm:text-3xl">Audit report for {hostOf(url)}</h1>
          <p className="mt-1.5 text-sm text-mist-400">Preview the client-ready report, then download it in the format you need.</p>
        </div>
        <div className="flex flex-wrap gap-2">
          {FORMATS.map((f) => (
            <a key={f.fmt} href={api.reportUrl(id, f.fmt)} target={f.fmt === 'html' ? '_blank' : undefined} rel="noreferrer" download={f.fmt === 'html' ? undefined : `sitemint-report-${id.slice(0, 8)}.${f.fmt}`} className={buttonClass(f.fmt === 'pdf' ? 'primary' : 'secondary', 'sm')} title={f.desc}>
              <Icon name="download" className="h-3.5 w-3.5" /> {f.label}
            </a>
          ))}
        </div>
      </div>

      <div className="grid gap-4 sm:grid-cols-4">
        {FORMATS.map((f) => (
          <Card key={f.fmt} className="p-4">
            <div className="text-sm font-semibold text-white">{f.label}</div>
            <div className="mt-0.5 text-xs text-mist-400">{f.desc}</div>
            <a href={api.reportUrl(id, f.fmt)} target={f.fmt === 'html' ? '_blank' : undefined} rel="noreferrer" className="mt-3 inline-flex items-center gap-1 text-xs font-medium text-electric-300 hover:text-white">Download <Icon name="download" className="h-3 w-3" /></a>
          </Card>
        ))}
      </div>

      <Card className="overflow-hidden">
        <div className="flex items-center justify-between border-b border-ink-700/70 px-4 py-3">
          <span className="text-xs font-medium text-mist-300">Report preview (HTML)</span>
          <a href={api.reportUrl(id, 'html')} target="_blank" rel="noreferrer" className="inline-flex items-center gap-1 text-xs text-mist-400 hover:text-white">Open in new tab <Icon name="external" className="h-3 w-3" /></a>
        </div>
        <iframe title="Audit report preview" sandbox="" srcDoc={html} className="h-[76vh] w-full bg-white" />
      </Card>
      <p className="text-xs text-mist-400">The PDF and HTML reports include the site, scan timestamp, overall and category scores, critical issues, affected URLs, evidence, recommended solutions and the scoring method. Reports are generated from your saved scan data and are self-contained.</p>
    </div>
  );
}
