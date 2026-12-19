import { useEffect, useState, type FormEvent } from 'react';
import { api, ApiError, clearAIConfig, getAIConfig, saveAIConfig, type AIConfig, type Meta } from '../lib/api';
import { CATEGORY_META, CATEGORY_ORDER } from '../lib/format';
import { Button, Card, ErrorBanner, Icon, SectionLabel, Spinner } from '../components/ui';

export default function Settings() {
  const [config, setConfig] = useState<AIConfig>(getAIConfig());
  const [meta, setMeta] = useState<Meta | null>(null);
  const [serverAi, setServerAi] = useState<{ enabled: boolean; model: string; api_base: string; note: string } | null>(null);
  const [savedMsg, setSavedMsg] = useState('');
  const [testState, setTestState] = useState<{ busy: boolean; ok?: boolean; message?: string }>({ busy: false });
  const [error] = useState('');

  useEffect(() => {
    setConfig(getAIConfig());
    Promise.all([api.meta(), api.aiStatus()]).then(([m, s]) => { setMeta(m); setServerAi(s); }).catch(() => undefined);
  }, []);

  function save(e: FormEvent) {
    e.preventDefault();
    saveAIConfig(config);
    setSavedMsg('Saved in this browser. The key is sent only to your backend with each AI request.');
    setTimeout(() => setSavedMsg(''), 3500);
  }

  async function test() {
    setTestState({ busy: true });
    try {
      const payload = config.api_key || config.api_base || config.model
        ? { api_base: config.api_base || undefined, api_key: config.api_key || undefined, model: config.model || undefined, temperature: config.temperature, max_tokens: config.max_tokens }
        : undefined;
      const res = await api.aiTest(payload);
      setTestState({ busy: false, ok: true, message: `Connected. Model ${res.model} replied: "${res.reply}".` });
    } catch (e) {
      setTestState({ busy: false, ok: false, message: e instanceof ApiError ? e.message : 'Connection test failed.' });
    }
  }

  function clear() {
    clearAIConfig();
    setConfig({ api_base: '', api_key: '', model: '', temperature: 0.2, max_tokens: 700 });
    setSavedMsg('Browser AI settings cleared.');
    setTestState({ busy: false });
    setTimeout(() => setSavedMsg(''), 2500);
  }

  return (
    <div className="animate-fade-in space-y-6">
      <div>
        <SectionLabel>Configuration</SectionLabel>
        <h1 className="mt-2 text-2xl font-semibold tracking-tight text-white sm:text-3xl">Settings</h1>
        <p className="mt-1.5 text-sm text-mist-400">Optional AI assistant, scoring weights and platform limits. SITEMINT works fully without AI.</p>
      </div>

      {error && <ErrorBanner message={error} />}

      <div className="grid gap-4 lg:grid-cols-12">
        <Card className="p-6 lg:col-span-7">
          <div className="flex items-center gap-2">
            <Icon name="sparkles" className="h-4 w-4 text-electric-300" />
            <h2 className="text-base font-semibold text-white">AI assistant <span className="text-xs font-normal text-mist-400">optional</span></h2>
          </div>
          <p className="mt-2 text-sm leading-relaxed text-mist-300">
            Connect any OpenAI-compatible chat completions endpoint to explain findings in simple words, suggest HTML fixes, rewrite titles and descriptions and build a repair plan. AI output is always advice. It never changes a live website.
          </p>
          <div className="mt-3 rounded-xl border border-ink-700/70 bg-ink-900/50 p-3 text-xs leading-relaxed text-mist-400">
            Server environment: {serverAi ? (serverAi.enabled ? `AI key configured on the server (model ${serverAi.model}).` : 'No AI key in the server environment.') : 'checking…'} Settings here are stored in this browser only and override the server defaults per request. Keys are never stored in the database or returned by the API.
          </div>

          <form onSubmit={save} className="mt-5 space-y-4">
            <div>
              <label htmlFor="ai-base" className="text-xs font-medium text-mist-200">API base URL</label>
              <input id="ai-base" value={config.api_base} onChange={(e) => setConfig({ ...config, api_base: e.target.value })} placeholder="https://api.openai.com/v1" className="mt-1.5 w-full rounded-lg border border-ink-600 bg-ink-950/70 px-3 py-2.5 text-sm text-white placeholder:text-mist-400 focus:border-electric-400/60 focus:outline-none" />
              <p className="mt-1 text-[11px] text-mist-400">Leave empty to use the server default (SITEMINT_AI_API_BASE).</p>
            </div>
            <div className="grid gap-4 sm:grid-cols-2">
              <div>
                <label htmlFor="ai-model" className="text-xs font-medium text-mist-200">Model</label>
                <input id="ai-model" value={config.model} onChange={(e) => setConfig({ ...config, model: e.target.value })} placeholder="gpt-4o-mini" className="mt-1.5 w-full rounded-lg border border-ink-600 bg-ink-950/70 px-3 py-2.5 text-sm text-white placeholder:text-mist-400 focus:border-electric-400/60 focus:outline-none" />
              </div>
              <div>
                <label htmlFor="ai-key" className="text-xs font-medium text-mist-200">API key</label>
                <input id="ai-key" type="password" autoComplete="off" value={config.api_key} onChange={(e) => setConfig({ ...config, api_key: e.target.value })} placeholder="sk-…" className="mt-1.5 w-full rounded-lg border border-ink-600 bg-ink-950/70 px-3 py-2.5 text-sm text-white placeholder:text-mist-400 focus:border-electric-400/60 focus:outline-none" />
              </div>
            </div>
            <div className="grid gap-4 sm:grid-cols-2">
              <div>
                <label htmlFor="ai-temp" className="text-xs font-medium text-mist-200">Temperature <span className="font-mono text-electric-300">{config.temperature.toFixed(1)}</span></label>
                <input id="ai-temp" type="range" min={0} max={1} step={0.1} value={config.temperature} onChange={(e) => setConfig({ ...config, temperature: Number(e.target.value) })} className="mt-2 w-full accent-electric-500" />
              </div>
              <div>
                <label htmlFor="ai-tokens" className="text-xs font-medium text-mist-200">Maximum tokens</label>
                <input id="ai-tokens" type="number" min={64} max={4000} value={config.max_tokens} onChange={(e) => setConfig({ ...config, max_tokens: Math.max(64, Math.min(4000, Number(e.target.value) || 700)) })} className="mt-1.5 w-full rounded-lg border border-ink-600 bg-ink-950/70 px-3 py-2 text-sm text-white focus:border-electric-400/60 focus:outline-none" />
              </div>
            </div>
            <div className="flex flex-wrap items-center gap-2">
              <Button type="submit"><Icon name="check" className="h-4 w-4" /> Save settings</Button>
              <Button type="button" variant="secondary" onClick={test} disabled={testState.busy}>
                {testState.busy ? <Spinner /> : <Icon name="sparkles" className="h-4 w-4" />} Test connection
              </Button>
              <Button type="button" variant="ghost" onClick={clear}>Clear</Button>
              {savedMsg && <span className="text-xs text-emerald-300">{savedMsg}</span>}
            </div>
            {testState.message && (
              <div className={`rounded-xl border px-3 py-2.5 text-xs ${testState.ok ? 'border-emerald-500/30 bg-emerald-500/10 text-emerald-200' : 'border-red-500/30 bg-red-500/10 text-red-200'}`}>{testState.message}</div>
            )}
          </form>
        </Card>

        <div className="space-y-4 lg:col-span-5">
          <Card className="p-6">
            <h2 className="text-base font-semibold text-white">Scoring method</h2>
            <p className="mt-2 text-sm leading-relaxed text-mist-300">{meta?.scoring.method ?? 'Loading…'}</p>
            {meta && (
              <>
                <div className="mt-4 space-y-2">
                  {Object.entries(meta.scoring.severity_deduction).map(([sev, val]) => (
                    <div key={sev} className="flex items-center justify-between border-b border-ink-700/50 pb-2 text-xs last:border-0">
                      <span className="capitalize text-mist-300">{sev}</span><span className="font-mono text-mist-100">−{val} points</span>
                    </div>
                  ))}
                  <div className="flex items-center justify-between pt-1 text-xs"><span className="text-mist-300">Repeat rule findings</span><span className="font-mono text-mist-100">×{meta.scoring.repeat_factor} extra</span></div>
                </div>
                <div className="mt-5">
                  <SectionLabel>Default category weights</SectionLabel>
                  <div className="mt-2 grid grid-cols-2 gap-1.5">
                    {CATEGORY_ORDER.map((c) => (
                      <div key={c} className="flex items-center justify-between rounded-lg border border-ink-700/70 bg-ink-900/50 px-2.5 py-2 text-xs">
                        <span className="flex items-center gap-1.5 text-mist-300"><span className="h-1.5 w-1.5 rounded-full" style={{ background: CATEGORY_META[c].accent }} />{CATEGORY_META[c].label}</span>
                        <span className="font-mono text-mist-100">{Math.round(meta.default_weights[c] * 100)}%</span>
                      </div>
                    ))}
                  </div>
                </div>
              </>
            )}
          </Card>

          <Card className="p-6">
            <h2 className="text-base font-semibold text-white">Crawl and safety limits</h2>
            {meta ? (
              <div className="mt-3 space-y-2 text-xs">
                {[
                  ['Default page limit', meta.limits.default_max_pages],
                  ['Maximum pages', meta.limits.max_pages_cap],
                  ['Default depth', meta.limits.default_max_depth],
                  ['Maximum depth', meta.limits.max_depth_cap],
                  ['Concurrency', meta.limits.concurrency],
                  ['Request timeout', `${meta.limits.request_timeout_s}s`],
                  ['Max response size', `${Math.round(meta.limits.max_response_bytes / 1000)} KB`],
                  ['Max external link checks', meta.limits.max_external_link_checks],
                ].map(([k, v]) => (
                  <div key={String(k)} className="flex items-center justify-between border-b border-ink-700/50 pb-2 last:border-0">
                    <span className="text-mist-400">{k}</span><span className="font-mono text-mist-100">{v}</span>
                  </div>
                ))}
              </div>
            ) : <p className="mt-2 text-xs text-mist-400">Loading…</p>}
          </Card>

          <Card className="p-6">
            <h2 className="text-base font-semibold text-white">About</h2>
            <p className="mt-2 text-sm leading-relaxed text-mist-300">MYRIAD SITEMINT v{meta?.version ?? '1.0.0'} · {meta?.rule_count ?? '—'} rules · MIT license. Open-source website intelligence by MYRIAD.</p>
            <div className="mt-3 flex flex-wrap gap-3 text-xs">
              <a href="https://github.com/Romeoxrizz/myriad-sitemint" target="_blank" rel="noreferrer" className="inline-flex items-center gap-1 text-electric-300 hover:text-white">GitHub repository <Icon name="external" className="h-3 w-3" /></a>
              <a href="/api/docs" target="_blank" rel="noreferrer" className="inline-flex items-center gap-1 text-electric-300 hover:text-white">API docs <Icon name="external" className="h-3 w-3" /></a>
            </div>
          </Card>
        </div>
      </div>
    </div>
  );
}
