export interface AnomalyRow {
  symbol: string;
  company_name: string;
  today_close: number;
  prev_close: number;
  pct_change: number;
}

export interface RefreshResult {
  fetched: number;
  stored: number;
  anomalies: AnomalyRow[];
  skipped: string[];
  failed: string[];
  as_of: string;
}
