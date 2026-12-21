import { api, API_BASE } from './client';
import type { DebateMessage, Evidence, IndicatorTree, Report } from '../types/osint';

export const startInvestigation = (
  hypothesis: string,
  window_days: number,
  source_ids: string[],
  regenerate = false
) =>
  api<{ thread_id: string; status: string }>('/investigations/start', {
    method: 'POST',
    body: JSON.stringify({ hypothesis, window_days, source_ids, regenerate }),
  });

export const approveTree = (id: string, tree: IndicatorTree) =>
  api<{ thread_id: string; status: string }>(`/investigations/${id}/approve-tree`, {
    method: 'POST',
    body: JSON.stringify(tree),
  });

export const retryInvestigation = (id: string) =>
  api<{ thread_id: string; status: string }>(`/investigations/${id}/retry`, {
    method: 'POST',
  });

export const getState = (id: string) =>
  api<{
    stage: string;
    tree?: IndicatorTree;
    evidence?: Evidence[];
    intelligence_gaps?: string[];
    debate?: DebateMessage[];
    report?: Report;
    errors?: Array<{ message?: string }>;
  }>(`/investigations/${id}/state`);

export const streamUrl = (id: string) => `${API_BASE}/investigations/${id}/stream`;
