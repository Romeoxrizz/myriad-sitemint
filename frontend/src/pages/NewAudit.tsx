import { useEffect, useState, type FormEvent } from 'react';
import { Link, useNavigate } from 'react-router-dom';
import { api, ApiError, type CategoryKey, type Meta } from '../lib/api';
import { CATEGORY_META, CATEGORY_ORDER, normalizeUrlInput } from '../lib/format';
import { Button, Card, ErrorBanner, Icon, SectionLabel, Spinner, buttonClass } from '../components/ui';

export default function NewAudit() {
  const navigate = useNavigate();
  const [meta, setMeta] = useState<Meta | null>(null);
  const [url, setUrl] = useState('');
  const [depth, setDepth] = useState(2);
  const [maxPages, setMaxPages] = useState(25);
  const [weights, setWeights] = useState<Record<CategoryKey, number>>({ seo: 25, performance: 20, accessibility: 20, security: 20, technical: 15 });
  const [showWeights, setShowWeights] = useState(false);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState('');

  useEffect(() => {
    api.meta().then((m) => {
      setMeta(m);
      setMaxPages(m.limits.default_max_pages);
      setDepth(m.limits.default_max_depth);
      setWeights({
        seo: Math.round(m.default_weights.seo * 100),
        performance: Math.round(m.default_weights.performance * 100),
        accessibility: Math.round(m.default_weights.accessibility * 100),
        security: Math.round(m.default_weights.security * 100),
        technical: Math.round(m.default_weights.technical * 100),
      });
    }).catch(() => undefined);
  }, []);

  const weightTotal = Object.values(weights).reduce((a, b) => a + b, 0);

  async function submit(e: FormEvent) {
    e.preventDefault();
    const target = normalizeUrlInput(url);
    if (!target) {
      setError('Enter a website URL to audit.');
      return;
    }
    setBusy(true);
    setError('');
    try {
      const scan = await api.createScan({
        url: target,
        depth,
        max_pages: maxPages,
        weights: showWeights ? weights : undefined,
      });
      navigate(`/app/scans/${scan.id}/live`);
    } catch (err) {
      setError(err instanceof ApiError ? err.message : 'Could not start the audit.');
      setBusy(false);
    }
  }

  return (
    <div className="mx-auto max-w-3xl animate-fade-in">
      <Link to="/app" className="inline-flex items-center gap-1.5 text-xs text-mist-400 hover:text-white"><Icon name="arrow" className="h-3.5 w-3.5 rotate-180" /> Back to dashboard</Link>
      <div className="mt-4">
        <SectionLabel>New website audit</SectionLabel>
        <h1 className="mt-2 text-2xl font-semibold tracking-tight text-white sm:text-3xl">What should we audit?</h1>
        <p className="mt-2 text-sm text-mist-400">Enter a public website URL. The crawler fetches permitted pages only, respects robots.txt and checks real evidence.</p>
      </div>

      <form onSubmit={submit} className="mt-7 space-y-5">
        <Card className="p-6">
          <label htmlFor="audit-url" className="text-sm font-medium text-mist-200">Website URL</label>
          <div className="mt-2 flex items-center gap-2.5 rounded-xl border border-ink-500/70 bg-ink-950/70 px-3.5 focus-within:border-electric-400/60">
            <Icon name="globe" className="h-4.5 w-4.5 shrink-0 text-mist-400" />
            <input id="audit-url" value={url} onChange={(e) => setUrl(e.target.value)} placeholder="https://example.com" autoFocus autoComplete="url" className="w-full bg-transparent py-3 text-sm text-white placeholder:text-mist-400 focus:outline-none" />
          </div>
          <p className="mt-2 text-xs text-mist-400">Only public http and https URLs work. Private networks, localhost and cloud metadata addresses are blocked.</p>

          <div className="mt-6 grid gap-5 sm:grid-cols-2">
            <div>
              <div className="flex items-center justify-between">
                <label htmlFor="audit-depth" className="text-sm font-medium text-mist-200">Scan depth</label>
                <span className="font-mono text-xs text-electric-300">{depth}</span>
              </div>
              <input id="audit-depth" type="range" min={0} max={meta?.limits.max_depth_cap ?? 5} value={depth} onChange={(e) => setDepth(Number(e.target.value))} className="mt-3 w-full accent-electric-500" />
              <div className="mt-1 flex justify-between text-[11px] text-mist-400"><span>0 · start page only</span><span>max {meta?.limits.max_depth_cap ?? 5}</span></div>
              <p className="mt-2 text-xs text-mist-400">How many link levels the crawler follows from the start page.</p>
            </div>
            <div>
              <div className="flex items-center justify-between">
                <label htmlFor="audit-pages" className="text-sm font-medium text-mist-200">Page limit</label>
                <span className="font-mono text-xs text-electric-300">{maxPages}</span>
              </div>
              <input id="audit-pages" type="number" min={1} max={meta?.limits.max_pages_cap ?? 200} value={maxPages} onChange={(e) => setMaxPages(Math.max(1, Math.min(meta?.limits.max_pages_cap ?? 200, Number(e.target.value) || 1)))} className="mt-3 w-full rounded-lg border border-ink-600 bg-ink-950/70 px-3 py-2 text-sm text-white focus:border-electric-400/60 focus:outline-none" />
              <p className="mt-2 text-xs text-mist-400">Hard cap on pages fetched. Sitemap URLs seed the crawl when present.</p>
            </div>
          </div>

          <div className="mt-6 rounded-xl border border-ink-700/70 bg-ink-900/50 p-4 text-xs leading-relaxed text-mist-400">
            <span className="font-medium text-mist-200">Crawl policy:</span> robots.txt is respected, concurrency is bounded, requests time out after {meta?.limits.request_timeout_s ?? 15}s, and HTML responses are capped at {Math.round((meta?.limits.max_html_bytes ?? 2_000_000) / 1000)} KB. Cancellation is available at any time.
          </div>
        </Card>

        <Card className="p-6">
          <div className="flex items-center justify-between">
            <div>
              <h2 className="text-sm font-semibold text-white">Scoring weights</h2>
              <p className="mt-0.5 text-xs text-mist-400">Optional. Default weights: SEO 25 · Performance 20 · Accessibility 20 · Security 20 · Technical 15.</p>
            </div>
            <Button type="button" variant="ghost" size="sm" onClick={() => setShowWeights((v) => !v)}>
              <Icon name="sliders" className="h-3.5 w-3.5" /> {showWeights ? 'Hide' : 'Adjust'}
            </Button>
          </div>
          {showWeights && (
            <div className="mt-5 space-y-4">
              <div className="grid gap-4 sm:grid-cols-5">
                {CATEGORY_ORDER.map((c) => (
                  <div key={c}>
                    <label htmlFor={`w-${c}`} className="text-xs font-medium" style={{ color: CATEGORY_META[c].accent }}>{CATEGORY_META[c].label}</label>
                    <input id={`w-${c}`} type="number" min={0} max={100} value={weights[c]} onChange={(e) => setWeights({ ...weights, [c]: Math.max(0, Number(e.target.value) || 0) })} className="mt-1.5 w-full rounded-lg border border-ink-600 bg-ink-950/70 px-2.5 py-2 text-sm text-white focus:border-electric-400/60 focus:outline-none" />
                  </div>
                ))}
              </div>
              <div className="flex items-center justify-between text-xs">
                <span className={weightTotal === 0 ? 'text-red-300' : 'text-mist-400'}>Weights are normalized automatically (total {weightTotal}). The weights used are stored with the scan.</span>
                <button type="button" className="text-electric-300 hover:text-white" onClick={() => setWeights({ seo: 25, performance: 20, accessibility: 20, security: 20, technical: 15 })}>Reset</button>
              </div>
            </div>
          )}
        </Card>

        {error && <ErrorBanner message={error} />}

        <div className="flex flex-wrap items-center gap-3">
          <Button type="submit" size="lg" disabled={busy}>
            {busy ? <Spinner /> : <Icon name="search" className="h-4 w-4" />}
            {busy ? 'Starting audit…' : 'Start audit'}
          </Button>
          <Link to="/app" className={buttonClass('ghost', 'lg')}>Cancel</Link>
        </div>
      </form>
    </div>
  );
}
