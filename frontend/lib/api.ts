import type { AnomalyRow, RefreshResult } from './types';

const BASE = process.env.NEXT_PUBLIC_API_URL ?? 'http://localhost:8000';

async function handle<T>(res: Response): Promise<T> {
  if (!res.ok) {
    const text = await res.text().catch(() => '');
    throw new Error(`API ${res.status}: ${text || res.statusText}`);
  }
  return res.json() as Promise<T>;
}

export async function getAnomalies(): Promise<AnomalyRow[]> {
  return handle<AnomalyRow[]>(await fetch(`${BASE}/anomalies`, { cache: 'no-store' }));
}

export async function triggerRefresh(): Promise<RefreshResult> {
  return handle<RefreshResult>(
    await fetch(`${BASE}/refresh`, { method: 'POST', cache: 'no-store' }),
  );
}
