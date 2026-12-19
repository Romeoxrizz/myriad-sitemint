/** Typed API client for the MYRIAD SITEMINT backend. */

export const API_BASE: string = (import.meta.env.VITE_API_URL as string | undefined) || '';

export class ApiError extends Error {
  status: number;
  constructor(status: number, message: string) {
    super(message);
    this.status = status;
  }
}

async function request<T>(path: string, init?: RequestInit): Promise<T> {
  let res: Response;
  try {
    res = await fetch(`${API_BASE}${path}`, {
      ...init,
      headers: { 'Content-Type': 'application/json', Accept: 'application/json', ...(init?.headers || {}) },
    });
  } catch {
    throw new ApiError(0, 'Cannot reach the API server. Is the backend running on port 8000?');
  }
  if (res.status === 204) return undefined as T;
  let body: any = null;
  try {
    body = await res.json();
  } catch {
    /* non-json */
  }
  if (!res.ok) {
    const detail = typeof body?.detail === 'string' ? body.detail : `Request failed (HTTP ${res.status})`;
    throw new ApiError(res.status, detail);
  }
  return body as T;
}

export type Severity = 'critical' | 'high' | 'medium' | 'low' | 'informational';
export type CategoryKey = 'seo' | 'performance' | 'accessibility' | 'security' | 'technical';

export interface CategoryScore {
  score: number;
  grade: string;
  deduction_total: number;
  deductions: { rule_id: string; severity: Severity; count: number; deduction: number }[];
}

export interface Scores {
  overall: { score: number; grade: string; weights: Record<CategoryKey, number> };
  categories: Record<CategoryKey, CategoryScore>;
  method: string;
}

export interface Scan {
  id: string;
  url: string;
  depth: number;
  max_pages: number;
  status: 'queued' | 'running' | 'completed' | 'failed' | 'cancelled';
  created_at: string;
  started_at?: string | null;
  finished_at?: string | null;
  pages_crawled: number;
  pages_found: number;
  progress_message: string;
  overall_score: number | null;
  scores: Scores | null;
  weights: Record<CategoryKey, number> | null;
  error: string | null;
  ai_summary: string | null;
  pagespeed: Record<string, any> | null;
  issue_counts: Record<Severity, number> | null;
  category_counts: Record<CategoryKey, number> | null;
}

export interface Issue {
  id: string;
  scan_id: string;
  rule_id: string;
  category: CategoryKey;
  severity: Severity;
  title: string;
  description: string;
  why: string;
  evidence: string;
  recommendation: string;
  technical_explanation: string;
  impact: string;
  fix_difficulty: string;
  page_url: string;
  resolved: boolean;
  note: string;
  ai_explanation: string | null;
  ai_fix: string | null;
  created_at: string;
}

export interface PageInfo {
  id: number;
  url: string;
  final_url: string;
  depth: number;
  status_code: number | null;
  content_type: string;
  response_time_ms: number | null;
  size_bytes: number;
  title: string | null;
  meta_description: string | null;
  canonical: string | null;
  h1: string | null;
  words: number;
  fetch_error: string | null;
}

export interface Meta {
  name: string;
  company: string;
  version: string;
  tagline: string;
  categories: CategoryKey[];
  severities: Severity[];
  rule_count: number;
  default_weights: Record<CategoryKey, number>;
  limits: Record<string, number>;
  scoring: {
    method: string;
    severity_deduction: Record<string, number>;
    repeat_factor: number;
    grades: Record<string, string>;
  };
  features: { ai_configured: boolean; pagespeed_configured: boolean; ai_optional: boolean };
}

export interface AIConfig {
  api_base: string;
  api_key: string;
  model: string;
  temperature: number;
  max_tokens: number;
}

const AI_KEY = 'sitemint_ai_config';

export function getAIConfig(): AIConfig {
  const defaults: AIConfig = { api_base: '', api_key: '', model: '', temperature: 0.2, max_tokens: 700 };
  try {
    const raw = localStorage.getItem(AI_KEY);
    if (!raw) return defaults;
    const parsed = JSON.parse(raw);
    return { ...defaults, ...parsed };
  } catch {
    return defaults;
  }
}

export function saveAIConfig(config: AIConfig): void {
  localStorage.setItem(AI_KEY, JSON.stringify(config));
}

export function clearAIConfig(): void {
  localStorage.removeItem(AI_KEY);
}

export const api = {
  meta: () => request<Meta>('/api/meta'),
  health: () => request<{ status: string }>('/api/health'),
  scans: (limit = 50) => request<Scan[]>(`/api/scans?limit=${limit}`),
  scan: (id: string) => request<Scan>(`/api/scans/${id}`),
  createScan: (payload: { url: string; depth: number; max_pages: number; weights?: Record<string, number> }) =>
    request<Scan>('/api/scans', { method: 'POST', body: JSON.stringify(payload) }),
  cancelScan: (id: string) => request<Scan>(`/api/scans/${id}/cancel`, { method: 'POST' }),
  deleteScan: (id: string) => request<void>(`/api/scans/${id}`, { method: 'DELETE' }),
  rerunScan: (id: string) => request<Scan>(`/api/scans/${id}/rerun`, { method: 'POST' }),
  issues: (id: string, params: { category?: string; severity?: string; resolved?: boolean; q?: string } = {}) => {
    const qs = new URLSearchParams();
    for (const [k, v] of Object.entries(params)) if (v !== undefined && v !== '') qs.set(k, String(v));
    const suffix = qs.toString() ? `?${qs.toString()}` : '';
    return request<Issue[]>(`/api/scans/${id}/issues${suffix}`);
  },
  issue: (scanId: string, issueId: string) => request<Issue>(`/api/scans/${scanId}/issues/${issueId}`),
  updateIssue: (scanId: string, issueId: string, payload: { resolved?: boolean; note?: string }) =>
    request<Issue>(`/api/scans/${scanId}/issues/${issueId}`, { method: 'PATCH', body: JSON.stringify(payload) }),
  pages: (id: string) => request<PageInfo[]>(`/api/scans/${id}/pages`),
  compare: (baseId: string, toId: string) => request<any>(`/api/scans/${baseId}/compare?to=${encodeURIComponent(toId)}`),
  aiStatus: () => request<{ enabled: boolean; model: string; api_base: string; note: string }>('/api/ai/status'),
  aiTest: (config?: Partial<AIConfig>) => request<{ ok: boolean; model: string; reply: string }>('/api/ai/test', { method: 'POST', body: JSON.stringify({ config }) }),
  aiExplain: (issueId: string, config?: Partial<AIConfig>) =>
    request<{ ai_explanation: string; model: string }>('/api/ai/explain', { method: 'POST', body: JSON.stringify({ issue_id: issueId, config }) }),
  aiFix: (issueId: string, config?: Partial<AIConfig>) =>
    request<{ ai_fix: string; model: string }>('/api/ai/fix', { method: 'POST', body: JSON.stringify({ issue_id: issueId, config }) }),
  aiSummary: (scanId: string, config?: Partial<AIConfig>) =>
    request<{ ai_summary: string; model: string }>(`/api/ai/summary/${scanId}`, { method: 'POST', body: JSON.stringify({ config }) }),
  reportUrl: (id: string, fmt: 'html' | 'json' | 'csv' | 'pdf') => `${API_BASE}/api/scans/${id}/report/${fmt}`,
};
