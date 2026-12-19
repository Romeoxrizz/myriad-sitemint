import type { CategoryKey, Severity } from './api';

export const CATEGORY_ORDER: CategoryKey[] = ['seo', 'performance', 'accessibility', 'security', 'technical'];

export const CATEGORY_META: Record<CategoryKey, { label: string; short: string; blurb: string; accent: string }> = {
  seo: {
    label: 'SEO',
    short: 'SEO',
    blurb: 'Titles, metadata, structure, canonicals and search visibility.',
    accent: '#38bdf8',
  },
  performance: {
    label: 'Performance',
    short: 'Perf',
    blurb: 'Response time, page weight, compression, caching and assets.',
    accent: '#22c55e',
  },
  accessibility: {
    label: 'Accessibility',
    short: 'A11y',
    blurb: 'Alt text, labels, names, contrast, landmarks and keyboard use.',
    accent: '#a78bfa',
  },
  security: {
    label: 'Security',
    short: 'Security',
    blurb: 'HTTPS, security headers, cookies and mixed content (passive checks).',
    accent: '#f97316',
  },
  technical: {
    label: 'Technical',
    short: 'Tech',
    blurb: 'HTTP errors, redirects, broken links, favicon and resources.',
    accent: '#f43f5e',
  },
};

export const SEVERITY_ORDER: Severity[] = ['critical', 'high', 'medium', 'low', 'informational'];

export const SEVERITY_META: Record<Severity, { label: string; color: string; bg: string; border: string }> = {
  critical: { label: 'Critical', color: '#f87171', bg: 'bg-red-500/10', border: 'border-red-500/30' },
  high: { label: 'High', color: '#fb923c', bg: 'bg-orange-500/10', border: 'border-orange-500/30' },
  medium: { label: 'Medium', color: '#fbbf24', bg: 'bg-amber-500/10', border: 'border-amber-500/30' },
  low: { label: 'Low', color: '#60a5fa', bg: 'bg-blue-500/10', border: 'border-blue-500/30' },
  informational: { label: 'Info', color: '#94a3b8', bg: 'bg-slate-500/10', border: 'border-slate-500/30' },
};

export function scoreColor(score: number | null | undefined): string {
  if (score == null) return '#64748b';
  if (score >= 90) return '#34d399';
  if (score >= 80) return '#38bdf8';
  if (score >= 70) return '#fbbf24';
  if (score >= 60) return '#fb923c';
  return '#f87171';
}

export function gradeFor(score: number): string {
  if (score >= 95) return 'A+';
  if (score >= 90) return 'A';
  if (score >= 80) return 'B';
  if (score >= 70) return 'C';
  if (score >= 60) return 'D';
  return 'F';
}

export function formatDate(value: string | null | undefined): string {
  if (!value) return '—';
  const d = new Date(value);
  if (Number.isNaN(d.getTime())) return value;
  return d.toLocaleString(undefined, { month: 'short', day: 'numeric', hour: '2-digit', minute: '2-digit' });
}

export function timeAgo(value: string | null | undefined): string {
  if (!value) return '—';
  const then = new Date(value).getTime();
  if (Number.isNaN(then)) return '—';
  const diff = Math.max(0, Date.now() - then);
  const mins = Math.floor(diff / 60000);
  if (mins < 1) return 'just now';
  if (mins < 60) return `${mins}m ago`;
  const hours = Math.floor(mins / 60);
  if (hours < 24) return `${hours}h ago`;
  const days = Math.floor(hours / 24);
  return `${days}d ago`;
}

export function formatBytes(bytes: number | null | undefined): string {
  if (!bytes) return '0 B';
  if (bytes < 1024) return `${bytes} B`;
  if (bytes < 1024 * 1024) return `${(bytes / 1024).toFixed(1)} KB`;
  return `${(bytes / (1024 * 1024)).toFixed(2)} MB`;
}

export function formatMs(ms: number | null | undefined): string {
  if (ms == null) return '—';
  return ms >= 1000 ? `${(ms / 1000).toFixed(2)} s` : `${Math.round(ms)} ms`;
}

export function hostOf(url: string): string {
  try {
    return new URL(url).hostname.replace(/^www\./, '');
  } catch {
    return url;
  }
}

export function normalizeUrlInput(value: string): string {
  const trimmed = value.trim();
  if (!trimmed) return '';
  if (/^https?:\/\//i.test(trimmed)) return trimmed;
  return `https://${trimmed}`;
}

export function statusLabel(status: string): string {
  switch (status) {
    case 'queued':
      return 'Queued';
    case 'running':
      return 'Scanning';
    case 'completed':
      return 'Completed';
    case 'cancelled':
      return 'Cancelled';
    case 'failed':
      return 'Failed';
    default:
      return status;
  }
}
