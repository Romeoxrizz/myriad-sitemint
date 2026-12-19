import { useCallback, useEffect, useState } from 'react';
import { useParams } from 'react-router-dom';
import { api, ApiError, type Scan } from '../lib/api';
import { ErrorBanner, Loading } from '../components/ui';
import LiveScan from './LiveScan';
import Overview from './Overview';

export default function ScanGate() {
  const { id = '' } = useParams();
  const [scan, setScan] = useState<Scan | null>(null);
  const [error, setError] = useState('');

  const load = useCallback(async () => {
    setError('');
    try {
      setScan(await api.scan(id));
    } catch (e) {
      setError(e instanceof ApiError ? e.message : 'Could not load scan.');
    }
  }, [id]);

  useEffect(() => {
    load();
  }, [load]);

  if (error) return <div className="space-y-4"><ErrorBanner message={error} onRetry={load} /></div>;
  if (!scan) return <Loading label="Loading scan…" />;
  if (scan.status === 'running' || scan.status === 'queued') return <LiveScan />;
  return <Overview />;
}
