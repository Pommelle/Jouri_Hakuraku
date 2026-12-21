export type ModelRole = 'worker' | 'master';
export type SourceKind =
  | 'social_feed'
  | 'gis_sensor'
  | 'market_l2'
  | 'url'
  | 'rss'
  | 'api'
  | 'file'
  | 'webhook'
  | 'script';
export type Modality =
  | 'HARD_STOCK_SHOW'
  | 'HARD_CONSUMABLE_TRIGGER'
  | 'PEACE_HARD_BRAKE'
  | 'NARRATIVE_SOFT';

export interface ProviderConfig {
  provider_id: string;
  endpoint: string;
  model_name: string;
  role: ModelRole;
  api_key?: string;
  api_key_ref?: string;
  timeout_seconds: number;
  enabled: boolean;
}

export interface ProviderProbeResult {
  ok: boolean;
  provider_id: string;
  role: ModelRole;
  model_name: string;
  latency_ms?: number;
  message: string;
}

export interface ProviderStatus {
  provider_id: string;
  endpoint: string;
  model_name: string;
  role: ModelRole;
  enabled: boolean;
  configured: boolean;
  probe_status: string;
  error?: string;
}

export interface SourceConfig {
  source_id: string;
  name: string;
  kind: SourceKind;
  endpoint?: string;
  payload?: string;
  method: 'GET' | 'POST';
  headers: Record<string, string>;
  api_key?: string;
  parser?: string;
  enabled: boolean;
  metadata: any;
}

export interface SourceStatus {
  source_id: string;
  name: string;
  kind: SourceKind;
  enabled: boolean;
  configured: boolean;
  probe_status: string;
  message?: string;
}

export interface RawObservation {
  observation_id: string;
  source_id: string;
  source_kind: SourceKind;
  captured_at: string;
  observed_at?: string;
  title?: string;
  content?: string;
  content_type: string;
  parse_confidence: number;
  needs_review: boolean;
  metadata: any;
}

export interface SourceProbeResult {
  ok: boolean;
  source: SourceStatus;
  observations: RawObservation[];
  message: string;
}

export interface Indicator {
  id: string;
  title: string;
  description: string;
  dimension: string;
  modality: Modality;
  selected: boolean;
  days_active: number;
  source_ids: string[];
}

export interface IndicatorTree {
  hypothesis: string;
  window_days: number;
  indicators: Indicator[];
}

export interface Evidence {
  id: string;
  indicator_id: string;
  title: string;
  excerpt: string;
  source: string;
  reliability: string;
  accuracy: number;
  modality: Modality;
  days_active: number;
  silence_flip: boolean;
  captured_at: string;
}

export interface DebateMessage {
  team: 'RED' | 'BLUE';
  round: number;
  text: string;
  evidence_ids: string[];
}

export interface Report {
  verdict: 'IMMINENT_STRIKE' | 'COERCIVE_STACKING' | 'ROUTINE_FRICTION';
  confidence: number;
  stock_ratio: number;
  trigger_count: number;
  brake_count: number;
  say_do_gap: number;
  fatigue: boolean;
  evidence: Evidence[];
  debate: DebateMessage[];
  watchlist: string[];
  rule_version: string;
  markdown: string;
}

export interface ApiEvent {
  event_id: string;
  thread_id: string;
  event: string;
  stage: string;
  created_at: string;
  data: any;
}
