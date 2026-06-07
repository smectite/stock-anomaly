'use client';

import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query';
import { AnomalyGrid } from '@/components/AnomalyGrid';
import { getAnomalies, triggerRefresh } from '@/lib/api';

export default function Home() {
  const queryClient = useQueryClient();

  const anomalies = useQuery({
    queryKey: ['anomalies'],
    queryFn: getAnomalies,
  });

  const refresh = useMutation({
    mutationFn: triggerRefresh,
    onSuccess: () => queryClient.invalidateQueries({ queryKey: ['anomalies'] }),
  });

  return (
    <main className="mx-auto max-w-5xl px-4 py-10">
      <div className="mb-6 flex items-center justify-between">
        <div>
          <h1 className="text-2xl font-bold">Stock Anomaly Detector</h1>
          <p className="text-sm text-gray-500">
            US tickers moving ≥ 8% vs. the prior close.
          </p>
        </div>
        <button
          onClick={() => refresh.mutate()}
          disabled={refresh.isPending}
          className="rounded-md bg-blue-600 px-4 py-2 text-sm font-medium text-white hover:bg-blue-700 disabled:opacity-50"
        >
          {refresh.isPending ? 'Refreshing…' : 'Refresh'}
        </button>
      </div>

      {refresh.isError && (
        <div className="mb-4 rounded-md bg-red-50 px-4 py-3 text-sm text-red-700">
          Refresh failed: {(refresh.error as Error).message}
        </div>
      )}
      {refresh.isSuccess && (
        <div className="mb-4 rounded-md bg-blue-50 px-4 py-3 text-sm text-blue-700">
          Fetched {refresh.data.fetched} tickers (as of {refresh.data.as_of || 'n/a'});{' '}
          {refresh.data.anomalies.length} anomalies
          {refresh.data.failed.length > 0 && `, ${refresh.data.failed.length} failed`}.
        </div>
      )}

      {anomalies.isLoading && <p className="text-gray-500">Loading anomalies…</p>}
      {anomalies.isError && (
        <div className="rounded-md bg-red-50 px-4 py-3 text-sm text-red-700">
          Failed to load: {(anomalies.error as Error).message}
        </div>
      )}
      {anomalies.data && <AnomalyGrid data={anomalies.data} />}
    </main>
  );
}
