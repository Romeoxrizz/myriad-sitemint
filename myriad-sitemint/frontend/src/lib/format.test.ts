import { describe, expect, it } from 'vitest';
import { formatBytes, formatMs, gradeFor, hostOf, normalizeUrlInput, scoreColor, timeAgo } from './format';
import { clearAIConfig, getAIConfig, saveAIConfig } from './api';

describe('format helpers', () => {
  it('normalizes URL input', () => {
    expect(normalizeUrlInput('example.com')).toBe('https://example.com');
    expect(normalizeUrlInput(' http://example.com ')).toBe('http://example.com');
    expect(normalizeUrlInput('')).toBe('');
  });

  it('extracts host names', () => {
    expect(hostOf('https://www.example.com/path')).toBe('example.com');
    expect(hostOf('not a url')).toBe('not a url');
  });

  it('computes grades from the documented thresholds', () => {
    expect(gradeFor(96)).toBe('A+');
    expect(gradeFor(90)).toBe('A');
    expect(gradeFor(80)).toBe('B');
    expect(gradeFor(70)).toBe('C');
    expect(gradeFor(60)).toBe('D');
    expect(gradeFor(59)).toBe('F');
  });

  it('formats sizes and times', () => {
    expect(formatBytes(512)).toBe('512 B');
    expect(formatBytes(2048)).toBe('2.0 KB');
    expect(formatBytes(2 * 1024 * 1024)).toBe('2.00 MB');
    expect(formatMs(120)).toBe('120 ms');
    expect(formatMs(1500)).toBe('1.50 s');
  });

  it('maps scores to colors', () => {
    expect(scoreColor(95)).toBe('#5fc98d');
    expect(scoreColor(75)).toBe('#e8b04b');
    expect(scoreColor(30)).toBe('#ef6a5c');
    expect(scoreColor(null)).toBe('#6e8179');
  });

  it('formats relative times', () => {
    expect(timeAgo(new Date().toISOString())).toMatch(/just now|\dm ago/);
    expect(timeAgo(null)).toBe('—');
  });
});

describe('AI settings storage', () => {
  it('saves, reads and clears browser AI config', () => {
    expect(getAIConfig().api_key).toBe('');
    saveAIConfig({ api_base: 'https://api.example.com/v1', api_key: 'sk-test', model: 'demo', temperature: 0.3, max_tokens: 500 });
    const loaded = getAIConfig();
    expect(loaded.api_base).toBe('https://api.example.com/v1');
    expect(loaded.model).toBe('demo');
    expect(loaded.temperature).toBe(0.3);
    clearAIConfig();
    expect(getAIConfig().api_key).toBe('');
  });
});
