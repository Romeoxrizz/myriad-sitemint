import { useCallback, useEffect, useState } from 'react';
import { Link, useParams } from 'react-router-dom';
import { api, ApiError, getAIConfig, type Issue, type Scan } from '../lib/api';
import { CATEGORY_META, hostOf } from '../lib/format';
import { Button, Card, CodeBlock, CopyButton, ErrorBanner, Icon, Loading, SectionLabel, SeverityBadge, Spinner, buttonClass } from '../components/ui';

export default function IssueDetail() {
  const { id = '', issueId = '' } = useParams();
  const [scan, setScan] = useState<Scan | null>(null);
  const [issue, setIssue] = useState<Issue | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');
  const [note, setNote] = useState('');
  const [saving, setSaving] = useState(false);
  const [savedMsg, setSavedMsg] = useState('');
  const [aiBusy, setAiBusy] = useState('');
  const [aiError, setAiError] = useState('');
  const [aiEnabled, setAiEnabled] = useState(false);

  const load = useCallback(async () => {
    setLoading(true);
    setError('');
    try {
      const [s, i] = await Promise.all([api.scan(id), api.issue(id, issueId)]);
      setScan(s);
      setIssue(i);
      setNote(i.note || '');
    } catch (e) {
      setError(e instanceof ApiError ? e.message : 'Could not load this issue.');
    } finally {
      setLoading(false);
    }
  }, [id, issueId]);

  useEffect(() => {
    load();
    api.aiStatus().then((s) => setAiEnabled(s.enabled)).catch(() => undefined);
  }, [load]);

  const saved = getAIConfig();
  const aiConfigured = aiEnabled || !!saved.api_key;

  async function saveNote(resolved?: boolean) {
    if (!issue) return;
    setSaving(true);
    setSavedMsg('');
    try {
      const updated = await api.updateIssue(id, issue.id, { note, resolved: resolved ?? issue.resolved });
      setIssue(updated);
      setSavedMsg('Saved');
      setTimeout(() => setSavedMsg(''), 1800);
      if (resolved !== undefined) api.scan(id).then(setScan).catch(() => undefined);
    } catch (e) {
      setError(e instanceof ApiError ? e.message : 'Could not save the note.');
    } finally {
      setSaving(false);
    }
  }

  async function runAI(kind: 'explain' | 'fix') {
    if (!issue) return;
    setAiBusy(kind);
    setAiError('');
    try {
      const cfg = saved.api_key || saved.api_base || saved.model ? saved : undefined;
      if (kind === 'explain') {
        const res = await api.aiExplain(issue.id, cfg);
        setIssue((prev) => (prev ? { ...prev, ai_explanation: res.ai_explanation } : prev));
      } else {
        const res = await api.aiFix(issue.id, cfg);
        setIssue((prev) => (prev ? { ...prev, ai_fix: res.ai_fix } : prev));
      }
    } catch (e) {
      setAiError(e instanceof ApiError ? e.message : 'AI request failed.');
    } finally {
      setAiBusy('');
    }
  }

  if (loading) return <Loading label="Loading finding…" />;
  if (error && !issue) return <ErrorBanner message={error} onRetry={load} />;
  if (!issue || !scan) return <ErrorBanner message="Issue not found." />;

  const meta = CATEGORY_META[issue.category];
  const fixText = issue.ai_fix || issue.recommendation;

  return (
    <div className="mx-auto max-w-6xl animate-fade-in space-y-6">
      <div className="flex flex-wrap items-center gap-x-2 gap-y-1 text-xs text-mist-400">
        <Link to="/app" className="hover:text-white">Dashboard</Link><span>/</span>
        <Link to={`/app/scans/${id}`} className="hover:text-white">{hostOf(scan.url)}</Link><span>/</span>
        <Link to={`/app/scans/${id}/${issue.category}`} className="hover:text-white">{meta.label}</Link><span>/</span>
        <span className="text-mist-200">{issue.rule_id}</span>
      </div>

      <div className="flex flex-col gap-4 lg:flex-row lg:items-start lg:justify-between">
        <div className="min-w-0">
          <div className="flex flex-wrap items-center gap-2">
            <SeverityBadge severity={issue.severity} />
            <span className="rounded-md border border-ink-600 bg-ink-900/60 px-2 py-0.5 text-[11px] text-mist-300">{meta.label}</span>
            {issue.resolved && <span className="rounded-full border border-emerald-500/30 bg-emerald-500/10 px-2 py-0.5 text-[11px] font-semibold text-emerald-300">Resolved</span>}
          </div>
          <h1 className="mt-3 text-2xl font-semibold tracking-tight text-white sm:text-3xl">{issue.title}</h1>
          <div className="mt-2 flex flex-wrap items-center gap-2 text-xs text-mist-400">
            <span>Affected URL:</span>
            <a href={issue.page_url} target="_blank" rel="noreferrer" className="break-all font-mono text-electric-300 hover:text-white">{issue.page_url}</a>
            <CopyButton text={issue.page_url} label="Copy URL" />
          </div>
        </div>
        <div className="flex shrink-0 flex-wrap gap-2">
          <Button variant={issue.resolved ? 'secondary' : 'primary'} onClick={() => saveNote(!issue.resolved)} disabled={saving}>
            <Icon name={issue.resolved ? 'refresh' : 'check'} className="h-4 w-4" /> {issue.resolved ? 'Reopen finding' : 'Mark resolved'}
          </Button>
          <Button variant="secondary" onClick={() => window.open(issue.page_url, '_blank', 'noopener')}><Icon name="external" className="h-4 w-4" /> Open page</Button>
        </div>
      </div>

      <div className="grid gap-4 lg:grid-cols-12">
        <div className="space-y-4 lg:col-span-8">
          <Card className="p-6">
            <SectionLabel>What is wrong</SectionLabel>
            <p className="mt-2 text-[15px] leading-relaxed text-mist-100">{issue.description}</p>
            <div className="mt-5 border-t border-ink-700/60 pt-5">
              <SectionLabel>Why it matters</SectionLabel>
              <p className="mt-2 text-sm leading-relaxed text-mist-300">{issue.why}</p>
            </div>
            <div className="mt-5 border-t border-ink-700/60 pt-5">
              <SectionLabel>Evidence</SectionLabel>
              <div className="mt-2"><CodeBlock code={issue.evidence || '(no extra evidence)'} title={`Evidence · ${issue.rule_id}`} /></div>
            </div>
            <div className="mt-5 border-t border-ink-700/60 pt-5">
              <div className="flex items-center justify-between">
                <SectionLabel>Recommended fix</SectionLabel>
                <CopyButton text={fixText} label="Copy fix" />
              </div>
              <p className="mt-2 text-sm leading-relaxed text-mist-100">{issue.recommendation}</p>
              {issue.ai_fix && (
                <div className="mt-3">
                  <div className="mb-1.5 text-[11px] text-mist-400">AI suggested fix — a suggestion only. Copy it and apply it yourself in your codebase.</div>
                  <CodeBlock code={issue.ai_fix} title="AI suggested fix (not applied)" copy={false} />
                </div>
              )}
            </div>
            <div className="mt-5 border-t border-ink-700/60 pt-5">
              <SectionLabel>Technical explanation</SectionLabel>
              <p className="mt-2 text-sm leading-relaxed text-mist-300">{issue.technical_explanation}</p>
            </div>
          </Card>

          {/* AI assistant */}
          <Card className="p-6">
            <div className="flex items-center gap-2">
              <Icon name="sparkles" className="h-4 w-4 text-electric-300" />
              <h2 className="text-base font-semibold text-white">AI assistant <span className="ml-1 text-xs font-normal text-mist-400">optional</span></h2>
            </div>
            {!aiConfigured && (
              <p className="mt-2 text-sm text-mist-400">
                AI is not configured. The finding above is complete without AI.{' '}
                <Link to="/app/settings" className="text-electric-300 underline underline-offset-2 hover:text-white">Add an OpenAI-compatible endpoint in Settings</Link> to get simple-language explanations and code suggestions.
              </p>
            )}
            {aiError && <div className="mt-3"><ErrorBanner message={aiError} /></div>}
            <div className="mt-3 flex flex-wrap gap-2">
              <Button variant="secondary" size="sm" onClick={() => runAI('explain')} disabled={!aiConfigured || !!aiBusy}>
                {aiBusy === 'explain' ? <Spinner className="h-3.5 w-3.5" /> : <Icon name="eye" className="h-3.5 w-3.5" />} Explain in simple words
              </Button>
              <Button variant="secondary" size="sm" onClick={() => runAI('fix')} disabled={!aiConfigured || !!aiBusy}>
                {aiBusy === 'fix' ? <Spinner className="h-3.5 w-3.5" /> : <Icon name="code" className="h-3.5 w-3.5" />} Generate suggested fix
              </Button>
            </div>
            {issue.ai_explanation && (
              <div className="mt-4 rounded-xl border border-electric-400/20 bg-electric-500/[0.05] p-4">
                <div className="mb-1.5 flex items-center justify-between">
                  <span className="text-[11px] font-semibold uppercase tracking-[0.14em] text-electric-300">AI explanation</span>
                  <CopyButton text={issue.ai_explanation} />
                </div>
                <p className="whitespace-pre-wrap text-sm leading-relaxed text-mist-100">{issue.ai_explanation}</p>
                <p className="mt-2 text-[11px] text-mist-400">AI suggestion. Review before you use it.</p>
              </div>
            )}
            {issue.ai_fix && (
              <div className="mt-4">
                <CodeBlock code={issue.ai_fix} title="AI suggested fix (suggestion, not applied)" copy={false} />
                <p className="mt-2 text-[11px] text-mist-400">AI never modifies a live website. Copy the suggestion and apply it in your own workflow.</p>
              </div>
            )}
          </Card>
        </div>

        <div className="space-y-4 lg:col-span-4">
          <Card className="p-6">
            <SectionLabel>Finding details</SectionLabel>
            <dl className="mt-4 space-y-3 text-sm">
              {[
                ['Severity', issue.severity],
                ['Category', meta.label],
                ['Impact', issue.impact],
                ['Fix difficulty', issue.fix_difficulty],
                ['Rule ID', issue.rule_id],
                ['Automated', issue.category === 'accessibility' ? 'Yes (potential issue)' : 'Yes'],
              ].map(([k, v]) => (
                <div key={k} className="flex items-center justify-between gap-3 border-b border-ink-700/50 pb-2.5 last:border-0 last:pb-0">
                  <dt className="text-xs text-mist-400">{k}</dt>
                  <dd className="text-right text-xs font-medium capitalize text-mist-100">{v}</dd>
                </div>
              ))}
            </dl>
            {issue.category === 'accessibility' && <p className="mt-4 text-[11px] leading-relaxed text-amber-200/80">Automated accessibility result. Confirm manually with keyboard and screen reader testing.</p>}
            {issue.category === 'security' && <p className="mt-4 text-[11px] leading-relaxed text-electric-200/80">Passive configuration finding. Not a penetration test and not proof of a vulnerability.</p>}
          </Card>

          <Card className="p-6">
            <SectionLabel>Repair notes</SectionLabel>
            <label htmlFor="issue-note" className="sr-only">Note for this finding</label>
            <textarea
              id="issue-note"
              value={note}
              onChange={(e) => setNote(e.target.value)}
              rows={5}
              placeholder="Add a note for your team, a ticket number, or what you changed…"
              className="mt-3 w-full resize-y rounded-xl border border-ink-600 bg-ink-950/70 p-3 text-sm text-mist-100 placeholder:text-mist-400 focus:border-electric-400/60 focus:outline-none"
            />
            <div className="mt-3 flex items-center justify-between gap-2">
              <Button variant="secondary" size="sm" onClick={() => saveNote()} disabled={saving || note === (issue.note || '')}>
                {saving ? <Spinner className="h-3.5 w-3.5" /> : <Icon name="check" className="h-3.5 w-3.5" />} Save note
              </Button>
              {savedMsg && <span className="text-xs text-emerald-300">{savedMsg}</span>}
            </div>
            <div className="mt-4 border-t border-ink-700/60 pt-4">
              <div className="flex items-center justify-between text-xs">
                <span className="text-mist-400">Status</span>
                <span className={issue.resolved ? 'font-medium text-emerald-300' : 'font-medium text-mist-100'}>{issue.resolved ? 'Resolved' : 'Open'}</span>
              </div>
              <p className="mt-1.5 text-[11px] leading-relaxed text-mist-400">Marking as resolved only updates this audit tracker. It does not change your live website.</p>
            </div>
          </Card>

          <Card className="p-6">
            <SectionLabel>Next steps</SectionLabel>
            <div className="mt-3 space-y-2">
              <Link to={`/app/scans/${id}/repair`} className={`${buttonClass('secondary', 'sm')} w-full justify-between`}>Repair workspace <Icon name="arrow" className="h-3.5 w-3.5" /></Link>
              <Link to={`/app/scans/${id}/${issue.category}`} className={`${buttonClass('ghost', 'sm')} w-full justify-between`}>Back to {meta.label} analysis <Icon name="arrow" className="h-3.5 w-3.5" /></Link>
            </div>
          </Card>
        </div>
      </div>
    </div>
  );
}
