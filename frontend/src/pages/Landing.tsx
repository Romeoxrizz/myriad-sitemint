import { useState, type FormEvent } from 'react';
import { Link, useNavigate } from 'react-router-dom';
import { api, ApiError } from '../lib/api';
import { CATEGORY_META, CATEGORY_ORDER, normalizeUrlInput } from '../lib/format';
import { Button, Card, Icon, Spinner, buttonClass } from '../components/ui';

const FEATURES = [
  { icon: 'search', title: 'SEO intelligence', body: 'Titles, meta descriptions, headings, canonicals, Open Graph, Twitter cards, JSON-LD, duplicate content and URL readability. Every issue explains what is wrong, why it matters and how to fix it.' },
  { icon: 'gauge', title: 'Performance insight', body: 'Response time, page weight, compression, cache headers, image sizes and formats, render-blocking assets. Measured values are always separated from estimates.' },
  { icon: 'eye', title: 'Accessibility checks', body: 'Alt text, form labels, button and link names, heading order, landmarks, ARIA, contrast and viewport zoom. Automated findings are clearly marked as potential issues.' },
  { icon: 'lock', title: 'Security configuration', body: 'HTTPS, redirects, HSTS, CSP, X-Content-Type-Options, Referrer-Policy, Permissions-Policy, cookies and mixed content. Passive inspection only, never a penetration test.' },
  { icon: 'wrench', title: 'Technical health', body: 'HTTP errors, redirect chains and loops, broken internal and external links, favicon, charset and failed resources. All verified with bounded, safe requests.' },
  { icon: 'file', title: 'Agency-ready reports', body: 'Download a polished PDF, a styled HTML report, structured JSON or CSV. Share findings, evidence and fixes with clients or your team in one click.' },
];

const STEPS = [
  { n: '01', title: 'Enter a URL', body: 'Pick a scan depth and a page limit. The crawler reads robots.txt, discovers sitemap.xml and visits allowed public pages only.' },
  { n: '02', title: 'Watch findings appear', body: 'A real asynchronous crawler fetches each page, checks links and assets, then runs the rule engine. Progress updates live.' },
  { n: '03', title: 'Understand every issue', body: 'Each finding carries its severity, evidence, affected URL, plain-language explanation, technical detail, impact and fix difficulty.' },
  { n: '04', title: 'Repair, compare, export', body: 'Track fixes in the repair workspace, add notes, re-run the audit, compare scans and export a professional report.' },
];

const SCREENS = [
  { to: '/app', label: 'Dashboard', desc: 'Overview of your audits' },
  { to: '/app/new', label: 'New audit', desc: 'Start a website scan' },
  { to: '/app/history', label: 'Scan history', desc: 'All past scans' },
  { to: '/app/settings', label: 'Settings', desc: 'AI assistant and scoring' },
];

export default function Landing() {
  const navigate = useNavigate();
  const [url, setUrl] = useState('');
  const [depth, setDepth] = useState(2);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState('');

  async function startAudit(e: FormEvent) {
    e.preventDefault();
    const target = normalizeUrlInput(url);
    if (!target) {
      setError('Enter a website URL first.');
      return;
    }
    setBusy(true);
    setError('');
    try {
      const scan = await api.createScan({ url: target, depth, max_pages: 25 });
      navigate(`/app/scans/${scan.id}/live`);
    } catch (err) {
      setError(err instanceof ApiError ? err.message : 'Could not start the audit.');
    } finally {
      setBusy(false);
    }
  }

  return (
    <div className="min-h-screen overflow-hidden bg-ink-950 text-mist-100">
      {/* Nav */}
      <header className="relative z-20 mx-auto flex max-w-6xl items-center justify-between px-5 py-5">
        <Link to="/" className="flex items-center gap-2.5">
          <span className="flex h-8 w-8 items-center justify-center rounded-lg bg-gradient-to-br from-electric-400 to-electric-600 text-white">
            <Icon name="logo" className="h-4.5 w-4.5" strokeWidth={2} />
          </span>
          <span className="leading-tight">
            <span className="block text-[10px] font-semibold uppercase tracking-[0.22em] text-mist-400">Myriad</span>
            <span className="block text-sm font-semibold tracking-tight text-white">SITEMINT</span>
          </span>
        </Link>
        <nav className="hidden items-center gap-7 text-sm text-mist-300 md:flex" aria-label="Landing navigation">
          <a href="#features" className="hover:text-white">Features</a>
          <a href="#how" className="hover:text-white">How it works</a>
          <a href="#architecture" className="hover:text-white">Architecture</a>
          <a href="https://github.com/Romeoxrizz/myriad-sitemint/tree/main/docs" target="_blank" rel="noreferrer" className="hover:text-white">Docs</a>
        </nav>
        <div className="flex items-center gap-2">
          <a href="https://github.com/Romeoxrizz/myriad-sitemint" target="_blank" rel="noreferrer" className={buttonClass('ghost', 'sm')}>
            <Icon name="github" className="h-4 w-4" /> <span className="hidden sm:inline">GitHub</span>
          </a>
          <Link to="/app" className={buttonClass('primary', 'sm')}>Open app</Link>
        </div>
      </header>

      {/* Hero */}
      <section className="relative">
        <div className="pointer-events-none absolute inset-0 bg-grid [mask-image:radial-gradient(ellipse_70%_60%_at_50%_20%,black,transparent)]" aria-hidden="true" />
        <div className="pointer-events-none absolute inset-0 bg-radial-hero" aria-hidden="true" />
        <div className="relative mx-auto max-w-6xl px-5 pb-20 pt-14 text-center sm:pt-20">
          <div className="animate-fade-up inline-flex items-center gap-2 rounded-full border border-electric-400/25 bg-electric-500/10 px-3.5 py-1.5 text-xs font-medium text-electric-300">
            <span className="h-1.5 w-1.5 rounded-full bg-electric-400" />
            Open source · MIT licensed · Works without an AI key
          </div>
          <p className="animate-fade-up mt-8 text-xs font-semibold uppercase tracking-[0.34em] text-mist-400">MYRIAD SITEMINT</p>
          <h1 className="animate-fade-up mx-auto mt-4 max-w-4xl text-4xl font-semibold leading-[1.06] tracking-tight sm:text-6xl">
            <span className="text-gradient">Know what&apos;s broken.</span>
            <br />
            Understand why. Fix it.
          </h1>
          <p className="animate-fade-up mx-auto mt-6 max-w-2xl text-base leading-relaxed text-mist-300 sm:text-lg">
            An open-source website intelligence platform that transforms complex website diagnostics into clear, actionable improvements.
          </p>

          {/* Scanner */}
          <form onSubmit={startAudit} className="animate-fade-up mx-auto mt-9 flex max-w-2xl flex-col gap-2.5 rounded-2xl border border-ink-500/70 bg-ink-850/80 p-2.5 shadow-[0_30px_80px_-30px_rgba(47,123,255,0.35)] backdrop-blur sm:flex-row sm:items-center">
            <div className="flex flex-1 items-center gap-2.5 px-3">
              <Icon name="globe" className="h-4.5 w-4.5 shrink-0 text-mist-400" />
              <label htmlFor="landing-url" className="sr-only">Website URL</label>
              <input
                id="landing-url"
                value={url}
                onChange={(e) => setUrl(e.target.value)}
                placeholder="yourwebsite.com"
                inputMode="url"
                autoComplete="url"
                className="w-full bg-transparent py-2.5 text-sm text-white placeholder:text-mist-400 focus:outline-none"
              />
            </div>
            <label htmlFor="landing-depth" className="sr-only">Scan depth</label>
            <select id="landing-depth" value={depth} onChange={(e) => setDepth(Number(e.target.value))} className="rounded-lg border border-ink-600 bg-ink-800 px-3 py-2.5 text-sm text-mist-200 focus:outline-none">
              <option value={1}>Depth 1 · start page</option>
              <option value={2}>Depth 2 · recommended</option>
              <option value={3}>Depth 3 · deeper</option>
            </select>
            <Button type="submit" size="md" disabled={busy} className="sm:px-6">
              {busy ? <Spinner /> : <Icon name="search" className="h-4 w-4" />}
              Start Free Audit
            </Button>
          </form>
          {error && <p className="mt-3 text-sm text-red-300" role="alert">{error}</p>}
          <div className="mt-5 flex flex-wrap items-center justify-center gap-x-5 gap-y-2 text-xs text-mist-400">
            <span className="inline-flex items-center gap-1.5"><Icon name="check" className="h-3.5 w-3.5 text-emerald-400" /> Respects robots.txt</span>
            <span className="inline-flex items-center gap-1.5"><Icon name="check" className="h-3.5 w-3.5 text-emerald-400" /> SSRF-protected crawler</span>
            <span className="inline-flex items-center gap-1.5"><Icon name="check" className="h-3.5 w-3.5 text-emerald-400" /> Real evidence, no fake scores</span>
          </div>
          <div className="mt-6">
            <a href="https://github.com/Romeoxrizz/myriad-sitemint" target="_blank" rel="noreferrer" className="inline-flex items-center gap-1.5 text-sm font-medium text-mist-300 hover:text-white">
              Explore on GitHub <Icon name="arrow" className="h-4 w-4" />
            </a>
          </div>
        </div>
      </section>

      {/* Screens preview */}
      <section className="relative mx-auto max-w-6xl px-5 pb-20">
        <div className="panel overflow-hidden p-2 shadow-[0_40px_120px_-50px_rgba(47,123,255,0.45)]">
          <div className="flex items-center gap-2 border-b border-ink-700/70 px-4 py-3">
            <span className="h-2.5 w-2.5 rounded-full bg-ink-500" />
            <span className="h-2.5 w-2.5 rounded-full bg-ink-500" />
            <span className="h-2.5 w-2.5 rounded-full bg-ink-500" />
            <span className="ml-3 text-xs text-mist-400">MYRIAD SITEMINT — workspace</span>
          </div>
          <div className="grid gap-3 p-4 sm:grid-cols-2 lg:grid-cols-4">
            {SCREENS.map((s) => (
              <Link key={s.to} to={s.to} className="panel panel-hover block p-4">
                <div className="text-xs font-semibold text-electric-300">{s.label}</div>
                <div className="mt-1 text-sm text-mist-200">{s.desc}</div>
                <div className="mt-3 inline-flex items-center gap-1 text-xs text-mist-400">Open <Icon name="arrow" className="h-3 w-3" /></div>
              </Link>
            ))}
          </div>
          <div className="border-t border-ink-700/70 px-5 py-3 text-xs text-mist-400">
            Every screen is live and uses real scan data. Start an audit to see the overview, category pages, issue details, repair workspace and report viewer.
          </div>
        </div>
      </section>

      {/* Features */}
      <section id="features" className="relative mx-auto max-w-6xl px-5 py-16">
        <div className="max-w-2xl">
          <div className="text-[11px] font-semibold uppercase tracking-[0.2em] text-electric-300">Capabilities</div>
          <h2 className="mt-3 text-3xl font-semibold tracking-tight text-white sm:text-4xl">Everything a website needs, in one audit.</h2>
          <p className="mt-4 text-mist-300">No meaningless scores. Every point lost has a rule, evidence and a fix.</p>
        </div>
        <div className="mt-10 grid gap-4 md:grid-cols-2 lg:grid-cols-3">
          {FEATURES.map((f) => (
            <Card key={f.title} hover className="p-6">
              <div className="flex h-10 w-10 items-center justify-center rounded-xl border border-electric-400/25 bg-electric-500/10 text-electric-300">
                <Icon name={f.icon} className="h-5 w-5" />
              </div>
              <h3 className="mt-4 text-base font-semibold text-white">{f.title}</h3>
              <p className="mt-2 text-sm leading-relaxed text-mist-300">{f.body}</p>
            </Card>
          ))}
        </div>
      </section>

      {/* Categories */}
      <section className="relative mx-auto max-w-6xl px-5 pb-6">
        <div className="grid gap-3 sm:grid-cols-5">
          {CATEGORY_ORDER.map((c) => (
            <div key={c} className="panel p-4">
              <div className="h-1 w-8 rounded-full" style={{ background: CATEGORY_META[c].accent }} />
              <div className="mt-3 text-sm font-semibold text-white">{CATEGORY_META[c].label}</div>
              <div className="mt-1 text-xs leading-relaxed text-mist-400">{CATEGORY_META[c].blurb}</div>
            </div>
          ))}
        </div>
      </section>

      {/* How it works */}
      <section id="how" className="relative mx-auto max-w-6xl px-5 py-16">
        <div className="text-[11px] font-semibold uppercase tracking-[0.2em] text-electric-300">How it works</div>
        <h2 className="mt-3 text-3xl font-semibold tracking-tight text-white sm:text-4xl">From URL to action plan in seconds.</h2>
        <div className="mt-10 grid gap-4 md:grid-cols-2 lg:grid-cols-4">
          {STEPS.map((s) => (
            <Card key={s.n} className="p-6">
              <div className="font-mono text-xs text-electric-300">{s.n}</div>
              <h3 className="mt-3 text-base font-semibold text-white">{s.title}</h3>
              <p className="mt-2 text-sm leading-relaxed text-mist-300">{s.body}</p>
            </Card>
          ))}
        </div>
      </section>

      {/* Example report */}
      <section className="relative mx-auto max-w-6xl px-5 py-16">
        <div className="panel grid gap-8 p-8 md:grid-cols-2 md:p-10">
          <div>
            <div className="text-[11px] font-semibold uppercase tracking-[0.2em] text-electric-300">Reporting</div>
            <h2 className="mt-3 text-2xl font-semibold tracking-tight text-white sm:text-3xl">A report an agency can send to a client.</h2>
            <p className="mt-4 text-sm leading-relaxed text-mist-300">
              Every scan exports as PDF, HTML, JSON and CSV. The report includes the site, timestamp, overall and category scores, critical issues, affected URLs, evidence, recommended solutions and a scoring method note.
            </p>
            <ul className="mt-5 space-y-2 text-sm text-mist-200">
              {['Transparent scoring formula stored with each scan', 'Evidence attached to every finding', 'Resolved findings leave the score', 'No fabricated metrics or AI-invented numbers'].map((t) => (
                <li key={t} className="flex items-start gap-2"><Icon name="check" className="mt-0.5 h-4 w-4 shrink-0 text-emerald-400" />{t}</li>
              ))}
            </ul>
            <Link to="/app/new" className={`${buttonClass('primary', 'md')} mt-7`}>
              Run your first audit <Icon name="arrow" className="h-4 w-4" />
            </Link>
          </div>
          <div className="rounded-2xl border border-ink-600/70 bg-ink-950/80 p-6">
            <div className="text-[10px] font-semibold uppercase tracking-[0.24em] text-mist-400">MYRIAD · SITEMINT</div>
            <div className="mt-2 text-lg font-semibold text-white">Website Audit Report</div>
            <div className="mt-1 text-xs text-mist-400">Example report sections · illustrative layout</div>
            <div className="mt-6 space-y-3">
              {CATEGORY_ORDER.map((c) => (
                <div key={c} className="flex items-center gap-3">
                  <div className="w-24 text-xs text-mist-300">{CATEGORY_META[c].label}</div>
                  <div className="h-1.5 flex-1 overflow-hidden rounded-full bg-ink-700">
                    <div className="h-full w-full rounded-full opacity-70" style={{ background: `linear-gradient(90deg, ${CATEGORY_META[c].accent}, transparent)` }} />
                  </div>
                  <div className="w-14 text-right font-mono text-[11px] text-mist-400">score /100</div>
                </div>
              ))}
            </div>
            <div className="mt-6 rounded-xl border border-ink-700/70 bg-ink-900/80 p-4 text-xs leading-relaxed text-mist-400">
              Scores are computed from real findings by a documented rule engine. Start a scan to see your own report with real numbers.
            </div>
          </div>
        </div>
      </section>

      {/* Architecture */}
      <section id="architecture" className="relative mx-auto max-w-6xl px-5 py-16">
        <div className="text-[11px] font-semibold uppercase tracking-[0.2em] text-electric-300">Architecture</div>
        <h2 className="mt-3 text-3xl font-semibold tracking-tight text-white sm:text-4xl">Modular by design. Safe by default.</h2>
        <div className="mt-10 grid gap-4 lg:grid-cols-3">
          <Card className="p-6">
            <h3 className="text-base font-semibold text-white">Crawler</h3>
            <p className="mt-2 text-sm leading-relaxed text-mist-300">Async Python crawler with bounded concurrency, robots.txt rules, sitemap discovery, crawl delay, page caps and cancellation.</p>
            <div className="mt-4 flex flex-wrap gap-1.5 text-[11px] text-mist-300">
              {['robots.txt', 'sitemap.xml', 'canonical URLs', 'redirect chains', 'SSRF guard'].map((t) => <span key={t} className="rounded-md border border-ink-600 bg-ink-800 px-2 py-0.5">{t}</span>)}
            </div>
          </Card>
          <Card className="p-6">
            <h3 className="text-base font-semibold text-white">Rule engine</h3>
            <p className="mt-2 text-sm leading-relaxed text-mist-300">Separate SEO, performance, accessibility, security and technical analyzers emit findings with rule IDs, severity, evidence, impact and fix difficulty.</p>
            <div className="mt-4 flex flex-wrap gap-1.5 text-[11px] text-mist-300">
              {['80+ rules', 'transparent scoring', 'optional AI', 'no fabricated metrics'].map((t) => <span key={t} className="rounded-md border border-ink-600 bg-ink-800 px-2 py-0.5">{t}</span>)}
            </div>
          </Card>
          <Card className="p-6">
            <h3 className="text-base font-semibold text-white">Product</h3>
            <p className="mt-2 text-sm leading-relaxed text-mist-300">React, TypeScript, Vite and Tailwind frontend with FastAPI, SQLAlchemy and SQLite backend. Reports in PDF, HTML, JSON and CSV.</p>
            <div className="mt-4 flex flex-wrap gap-1.5 text-[11px] text-mist-300">
              {['FastAPI', 'SQLite', 'React', 'Tailwind', 'Recharts', 'Docker'].map((t) => <span key={t} className="rounded-md border border-ink-600 bg-ink-800 px-2 py-0.5">{t}</span>)}
            </div>
          </Card>
        </div>
        <div className="mt-6 overflow-x-auto rounded-2xl border border-ink-700/70 bg-ink-900/60 p-5 font-mono text-[12px] leading-relaxed text-mist-300">
          <div>Browser (React SPA) ──▶ FastAPI /api ──▶ Scan service ──▶ Async crawler ──▶ SSRF-safe fetcher</div>
          <div className="pl-8">│</div>
          <div className="pl-8">├──▶ SEO · Performance · Accessibility · Security · Technical analyzers</div>
          <div className="pl-8">├──▶ Scoring engine ──▶ SQLite (scans, pages, issues)</div>
          <div className="pl-8">└──▶ Reports (PDF · HTML · JSON · CSV) + optional AI assistant</div>
        </div>
      </section>

      {/* Open source & contribute */}
      <section className="relative mx-auto max-w-6xl px-5 py-16">
        <div className="grid gap-4 md:grid-cols-2">
          <Card className="p-8">
            <div className="flex h-10 w-10 items-center justify-center rounded-xl border border-electric-400/25 bg-electric-500/10 text-electric-300">
              <Icon name="github" className="h-5 w-5" />
            </div>
            <h3 className="mt-4 text-xl font-semibold text-white">Open source, built in public</h3>
            <p className="mt-2 text-sm leading-relaxed text-mist-300">MIT licensed. Read the code, audit the crawler, run it on your laptop, or host it for your agency. No subscriptions and no artificial limits.</p>
            <div className="mt-5 flex flex-wrap gap-2">
              <a href="https://github.com/Romeoxrizz/myriad-sitemint" target="_blank" rel="noreferrer" className={buttonClass('secondary', 'sm')}>Repository <Icon name="external" className="h-3.5 w-3.5" /></a>
              <a href="https://github.com/Romeoxrizz/myriad-sitemint/blob/main/docs/architecture.md" target="_blank" rel="noreferrer" className={buttonClass('ghost', 'sm')}>Architecture docs</a>
              <a href="https://github.com/Romeoxrizz/myriad-sitemint/blob/main/docs/scoring.md" target="_blank" rel="noreferrer" className={buttonClass('ghost', 'sm')}>Scoring docs</a>
            </div>
          </Card>
          <Card className="p-8">
            <div className="flex h-10 w-10 items-center justify-center rounded-xl border border-electric-400/25 bg-electric-500/10 text-electric-300">
              <Icon name="wrench" className="h-5 w-5" />
            </div>
            <h3 className="mt-4 text-xl font-semibold text-white">Contribute</h3>
            <p className="mt-2 text-sm leading-relaxed text-mist-300">Add a rule, improve a recommendation, port a translation or harden the crawler. Issues and pull requests are welcome.</p>
            <div className="mt-5 flex flex-wrap gap-2">
              <a href="https://github.com/Romeoxrizz/myriad-sitemint/blob/main/CONTRIBUTING.md" target="_blank" rel="noreferrer" className={buttonClass('secondary', 'sm')}>Contributing guide <Icon name="external" className="h-3.5 w-3.5" /></a>
              <a href="https://github.com/Romeoxrizz/myriad-sitemint/blob/main/ROADMAP.md" target="_blank" rel="noreferrer" className={buttonClass('ghost', 'sm')}>Roadmap</a>
              <a href="https://github.com/Romeoxrizz/myriad-sitemint/blob/main/SECURITY.md" target="_blank" rel="noreferrer" className={buttonClass('ghost', 'sm')}>Security policy</a>
            </div>
          </Card>
        </div>
      </section>

      <footer className="relative border-t border-ink-700/60 py-10">
        <div className="mx-auto flex max-w-6xl flex-col items-center justify-between gap-4 px-5 text-sm text-mist-400 sm:flex-row">
          <div className="flex items-center gap-2.5">
            <Icon name="logo" className="h-4 w-4 text-electric-300" />
            <span><span className="font-semibold text-mist-200">MYRIAD SITEMINT</span> · Every website has a story. Find what&apos;s broken. Fix what matters.</span>
          </div>
          <div className="flex items-center gap-4 text-xs">
            <span>MYRIAD — Build intelligence into everything.</span>
            <span>MIT © 2026 Romeoxrizz</span>
          </div>
        </div>
      </footer>
    </div>
  );
}
