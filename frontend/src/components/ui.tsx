import { useState, type ButtonHTMLAttributes, type ReactNode } from 'react';
import { SEVERITY_META, scoreColor } from '../lib/format';
import type { Severity } from '../lib/api';

// ── Icons (inline, no dependency) ─────────────────────────────────────────────
const ICON_PATHS: Record<string, string> = {
  logo: 'M12 2 3 7v10l9 5 9-5V7l-9-5Zm0 4.2 5 2.8v6l-5 2.8-5-2.8V9l5-2.8Z',
  dashboard: 'M3 3h8v8H3V3Zm10 0h8v5h-8V3ZM3 13h8v8H3v-8Zm10-3h8v11h-8V10Z',
  plus: 'M12 5v14M5 12h14',
  history: 'M3 12a9 9 0 1 0 3-6.7L3 8m0-5v5h5M12 7v5l3 2',
  settings: 'M12 15a3 3 0 1 0 0-6 3 3 0 0 0 0 6Zm8.4-3a8.4 8.4 0 0 0-.1-1.3l2-1.5-2-3.4-2.3 1a8.4 8.4 0 0 0-2.3-1.3L15.3 3h-4l-.4 2.5A8.4 8.4 0 0 0 8.6 6.8l-2.3-1-2 3.4 2 1.5a8.4 8.4 0 0 0 0 2.6l-2 1.5 2 3.4 2.3-1a8.4 8.4 0 0 0 2.3 1.3l.4 2.5h4l.4-2.5a8.4 8.4 0 0 0 2.3-1.3l2.3 1 2-3.4-2-1.5c.1-.4.1-.9.1-1.3Z',
  external: 'M14 4h6v6M20 4l-9 9M10 5H5v14h14v-5',
  arrow: 'M5 12h14m-6-6 6 6-6 6',
  check: 'm5 12 5 5 9-10',
  close: 'M6 6l12 12M18 6 6 18',
  alert: 'M12 3 2 20h20L12 3Zm0 6v5m0 3v.5',
  download: 'M12 3v12m-5-5 5 5 5-5M4 20h16',
  refresh: 'M20 12a8 8 0 1 1-2.3-5.6L20 9m0-5v5h-5',
  github: 'M9 19c-5 1.5-5-2.5-7-3m14 6v-3.9c0-1.1-.1-1.5-.6-2 3.1-.3 6.4-1.5 6.4-6.9A5.4 5.4 0 0 0 20.4 5 5 5 0 0 0 20.3 1S19.2.7 17 2.2a13 13 0 0 0-7 0C7.8.7 6.7 1 6.7 1a5 5 0 0 0-.1 4 5.4 5.4 0 0 0-1.5 3.7c0 5.4 3.3 6.6 6.4 6.9-.5.5-.6 1-.6 2V22',
  sparkles: 'm12 3 1.8 4.7L18.5 9.5l-4.7 1.8L12 16l-1.8-4.7L5.5 9.5l4.7-1.8L12 3Zm7 9 .9 2.3 2.3.9-2.3.9L19 18.4l-.9-2.3-2.3-.9 2.3-.9L19 12ZM5 14l.8 2 2 .8-2 .8L5 19.8 4.2 17.6 2.2 16.8l2-.8L5 14Z',
  copy: 'M9 9h10v12H9V9ZM5 15H3V3h12v2',
  stop: 'M6 6h12v12H6z',
  search: 'm21 21-4.3-4.3M17 10a7 7 0 1 1-14 0 7 7 0 0 1 14 0Z',
  globe: 'M12 3a9 9 0 1 0 0 18 9 9 0 0 0 0-18Zm-9 9h18M12 3c2.5 2.5 3.5 5.5 3.5 9s-1 6.5-3.5 9c-2.5-2.5-3.5-5.5-3.5-9s1-6.5 3.5-9Z',
  wrench: 'M14.7 6.3a4 4 0 0 0-5.4 5.4L3 18l3 3 6.3-6.3a4 4 0 0 0 5.4-5.4l-2.6 2.6-2.4-.6-.6-2.4 2.6-2.6Z',
  clock: 'M12 21a9 9 0 1 0 0-18 9 9 0 0 0 0 18Zm0-13v4l3 2',
  file: 'M6 2h8l5 5v15H6V2Zm8 0v5h5',
  info: 'M12 21a9 9 0 1 0 0-18 9 9 0 0 0 0 18Zm0-6v-5m0-3v.5',
  code: 'm8 6-6 6 6 6m8-12 6 6-6 6M14 4l-4 16',
  eye: 'M2 12s3.5-7 10-7 10 7 10 7-3.5 7-10 7S2 12 2 12Zm10 3a3 3 0 1 0 0-6 3 3 0 0 0 0 6Z',
  lock: 'M6 11h12v10H6V11Zm3 0V7a3 3 0 0 1 6 0v4',
  gauge: 'M12 21a9 9 0 1 0 0-18 9 9 0 0 0 0 18Zm4.5-12.5L12 13l-2.5-3.5',
  sliders: 'M4 6h10m4 0h2M4 12h2m4 0h10M4 18h10m4 0h2M14 4v4M8 10v4M14 16v4',
  menu: 'M4 6h16M4 12h16M4 18h16',
  shield: 'M12 3 4 6v6c0 5 3.5 8.2 8 9 4.5-.8 8-4 8-9V6l-8-3Zm-3 9 2.2 2.2L15 10.5',
};

export function Icon({ name, className = 'h-4 w-4', strokeWidth = 1.8 }: { name: string; className?: string; strokeWidth?: number }) {
  const d = ICON_PATHS[name] || ICON_PATHS.info;
  return (
    <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth={strokeWidth} strokeLinecap="round" strokeLinejoin="round" className={className} aria-hidden="true">
      <path d={d} />
    </svg>
  );
}

// ── Buttons ───────────────────────────────────────────────────────────────────
type ButtonVariant = 'primary' | 'secondary' | 'ghost' | 'danger' | 'subtle';

export function buttonClass(variant: ButtonVariant = 'primary', size: 'sm' | 'md' | 'lg' = 'md'): string {
  const base = 'inline-flex items-center justify-center gap-2 rounded-lg font-medium transition-all duration-150 disabled:opacity-45 disabled:cursor-not-allowed cursor-pointer whitespace-nowrap';
  const sizes = { sm: 'px-3 py-1.5 text-xs', md: 'px-4 py-2.5 text-sm', lg: 'px-5 py-3 text-sm' };
  const variants = {
    primary: 'bg-electric-500 text-white hover:bg-electric-400 shadow-[0_0_0_1px_rgba(125,180,255,0.25),0_8px_24px_-8px_rgba(47,123,255,0.7)]',
    secondary: 'bg-ink-700/70 text-mist-100 border border-ink-500/60 hover:border-electric-400/50 hover:bg-ink-600/70',
    ghost: 'text-mist-300 hover:text-white hover:bg-ink-700/60',
    danger: 'bg-red-500/10 text-red-300 border border-red-500/30 hover:bg-red-500/20',
    subtle: 'bg-ink-800/80 text-mist-200 border border-ink-600/60 hover:border-ink-500',
  };
  return `${base} ${sizes[size]} ${variants[variant]}`;
}

export function Button({ variant = 'primary', size = 'md', className = '', children, ...rest }: ButtonHTMLAttributes<HTMLButtonElement> & { variant?: ButtonVariant; size?: 'sm' | 'md' | 'lg' }) {
  return (
    <button className={`${buttonClass(variant, size)} ${className}`} {...rest}>
      {children}
    </button>
  );
}

// ── Cards & labels ────────────────────────────────────────────────────────────
export function Card({ children, className = '', hover = false }: { children: ReactNode; className?: string; hover?: boolean }) {
  return <div className={`panel ${hover ? 'panel-hover' : ''} ${className}`}>{children}</div>;
}

export function SectionLabel({ children }: { children: ReactNode }) {
  return <div className="text-[11px] font-semibold uppercase tracking-[0.16em] text-mist-400">{children}</div>;
}

export function SeverityBadge({ severity, className = '' }: { severity: Severity; className?: string }) {
  const meta = SEVERITY_META[severity] || SEVERITY_META.informational;
  return (
    <span className={`inline-flex items-center gap-1.5 rounded-md border px-2 py-0.5 text-[11px] font-semibold uppercase tracking-wide ${meta.bg} ${meta.border} ${className}`} style={{ color: meta.color }}>
      <span className="h-1.5 w-1.5 rounded-full" style={{ background: meta.color }} />
      {meta.label}
    </span>
  );
}

export function StatusPill({ status }: { status: string }) {
  const map: Record<string, string> = {
    completed: 'border-emerald-500/30 bg-emerald-500/10 text-emerald-300',
    running: 'border-electric-400/30 bg-electric-500/10 text-electric-300',
    queued: 'border-slate-500/30 bg-slate-500/10 text-slate-300',
    cancelled: 'border-amber-500/30 bg-amber-500/10 text-amber-300',
    failed: 'border-red-500/30 bg-red-500/10 text-red-300',
  };
  return (
    <span className={`inline-flex items-center gap-1.5 rounded-full border px-2.5 py-0.5 text-[11px] font-semibold capitalize ${map[status] || map.queued}`}>
      <span className={`h-1.5 w-1.5 rounded-full ${status === 'running' ? 'animate-pulse bg-electric-400' : 'bg-current'}`} />
      {status === 'running' ? 'Scanning' : status}
    </span>
  );
}

// ── Score visuals ─────────────────────────────────────────────────────────────
export function ScoreRing({ score, size = 140, stroke = 10, label, sublabel }: { score: number | null; size?: number; stroke?: number; label?: string; sublabel?: string }) {
  const value = score ?? 0;
  const r = (size - stroke) / 2;
  const c = 2 * Math.PI * r;
  const dash = (Math.min(100, Math.max(0, value)) / 100) * c;
  const color = scoreColor(score);
  return (
    <div className="relative inline-flex items-center justify-center" style={{ width: size, height: size }}>
      <svg width={size} height={size} className="-rotate-90" aria-hidden="true">
        <circle cx={size / 2} cy={size / 2} r={r} stroke="rgba(125,160,220,0.12)" strokeWidth={stroke} fill="none" />
        <circle cx={size / 2} cy={size / 2} r={r} stroke={color} strokeWidth={stroke} fill="none" strokeLinecap="round" strokeDasharray={`${dash} ${c}`} style={{ transition: 'stroke-dasharray 700ms cubic-bezier(0.22,1,0.36,1)' }} />
      </svg>
      <div className="absolute inset-0 flex flex-col items-center justify-center">
        <span className="font-semibold tabular-nums leading-none" style={{ color, fontSize: size * 0.27 }}>
          {score == null ? '—' : Math.round(score)}
        </span>
        {label && <span className="mt-1 text-[10px] font-semibold uppercase tracking-[0.16em] text-mist-400">{label}</span>}
        {sublabel && <span className="mt-0.5 text-[11px] text-mist-400">{sublabel}</span>}
      </div>
    </div>
  );
}

export function ScoreBar({ score, height = 6, color }: { score: number; height?: number; color?: string }) {
  const c = color || scoreColor(score);
  return (
    <div className="w-full overflow-hidden rounded-full bg-ink-700/80" style={{ height }}>
      <div data-testid="score-bar-fill" className="h-full rounded-full transition-[width] duration-700" style={{ width: `${Math.min(100, Math.max(0, score))}%`, background: c }} />
    </div>
  );
}

// ── Misc ──────────────────────────────────────────────────────────────────────
export function Spinner({ className = 'h-4 w-4' }: { className?: string }) {
  return (
    <svg className={`animate-spin ${className}`} viewBox="0 0 24 24" fill="none" aria-hidden="true">
      <circle cx="12" cy="12" r="9" stroke="currentColor" strokeOpacity="0.2" strokeWidth="3" />
      <path d="M21 12a9 9 0 0 0-9-9" stroke="currentColor" strokeWidth="3" strokeLinecap="round" />
    </svg>
  );
}

export function ErrorBanner({ message, onRetry }: { message: string; onRetry?: () => void }) {
  if (!message) return null;
  return (
    <div className="flex items-start gap-3 rounded-xl border border-red-500/30 bg-red-500/10 px-4 py-3 text-sm text-red-200" role="alert">
      <Icon name="alert" className="mt-0.5 h-4 w-4 shrink-0 text-red-300" />
      <div className="flex-1">{message}</div>
      {onRetry && (
        <button onClick={onRetry} className="text-xs font-semibold text-red-200 underline underline-offset-2 hover:text-white">
          Retry
        </button>
      )}
    </div>
  );
}

export function EmptyState({ icon = 'search', title, body, children }: { icon?: string; title: string; body?: string; children?: ReactNode }) {
  return (
    <div className="flex flex-col items-center justify-center rounded-2xl border border-dashed border-ink-500/60 px-6 py-12 text-center">
      <div className="mb-3 flex h-11 w-11 items-center justify-center rounded-xl border border-ink-500/60 bg-ink-800 text-electric-300">
        <Icon name={icon} className="h-5 w-5" />
      </div>
      <h3 className="text-sm font-semibold text-white">{title}</h3>
      {body && <p className="mt-1 max-w-md text-sm text-mist-400">{body}</p>}
      {children && <div className="mt-4">{children}</div>}
    </div>
  );
}

export function CopyButton({ text, label = 'Copy' }: { text: string; label?: string }) {
  const [copied, setCopied] = useState(false);
  async function copy() {
    try {
      await navigator.clipboard.writeText(text);
    } catch {
      const ta = document.createElement('textarea');
      ta.value = text;
      document.body.appendChild(ta);
      ta.select();
      document.execCommand('copy');
      ta.remove();
    }
    setCopied(true);
    setTimeout(() => setCopied(false), 1600);
  }
  return (
    <button type="button" onClick={copy} className={buttonClass('subtle', 'sm')} aria-label={label}>
      <Icon name={copied ? 'check' : 'copy'} className="h-3.5 w-3.5" />
      {copied ? 'Copied' : label}
    </button>
  );
}

export function CodeBlock({ code, title, copy = true }: { code: string; title?: string; copy?: boolean }) {
  return (
    <div className="overflow-hidden rounded-xl border border-ink-600/60 bg-ink-950">
      {(title || copy) && (
        <div className="flex items-center justify-between border-b border-ink-700/70 px-4 py-2">
          <span className="text-[11px] font-semibold uppercase tracking-[0.14em] text-mist-400">{title || 'Snippet'}</span>
          {copy && <CopyButton text={code} />}
        </div>
      )}
      <pre className="overflow-x-auto whitespace-pre-wrap break-words p-4 font-mono text-[12.5px] leading-relaxed text-mist-200">{code}</pre>
    </div>
  );
}

export function Loading({ label = 'Loading…' }: { label?: string }) {
  return (
    <div className="flex items-center justify-center gap-3 py-16 text-sm text-mist-400">
      <Spinner /> {label}
    </div>
  );
}
