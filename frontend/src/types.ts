export type TrustDecision = 'SERVE' | 'REVALIDATE' | 'REGENERATE' | 'REJECT' | 'QUARANTINE';

export interface MultiDimScore {
  semantic_similarity: number;
  intent_similarity: number;
  entity_matching: number;
  attribute_matching: number;
  context_compatibility: number;
  numerical_consistency: number;
  freshness_score: number;
  tenant_compatibility: number;
  overall_weighted_score: number;
  mismatch_flags: string[];
}

export interface TraceMetadata {
  request_id: string;
  cache_hit: boolean;
  similarity_score?: number | null;
  multi_dim_analysis?: MultiDimScore | null;
  tdo_decision?: TrustDecision | null;
  wrong_cache_candidate_detected: boolean;
  rejection_reason?: string | null;
  selected_model?: string | null;
  routing_category?: string | null;
  token_usage: {
    input_tokens: number;
    output_tokens: number;
    total_tokens: number;
  };
  latency_ms: number;
  estimated_cost: number;
  estimated_saved_cost: number;
  cache_admission_status?: string | null;
  source_documents: string[];
}

export interface QueryResponse {
  request_id: string;
  query: string;
  answer: string;
  source: string;
  trace: TraceMetadata;
}

export interface SystemHealth {
  status: string;
  service: string;
  version: string;
  phase: string;
  database: {
    status: string;
    engine: string;
  };
  embedding_service: {
    model: string;
    dimension: number;
    status: string;
  };
  thresholds: {
    strong: number;
    potential: number;
    weak: number;
  };
}

export interface TrustMetrics {
  total_candidates_evaluated: number;
  valid_cache_hits: number;
  wrong_cache_candidates_detected: number;
  quarantined_entries: number;
  revalidated_candidates: number;
  wrong_cache_detection_rate: number;
  total_cache_entries: number;
}

export interface VerificationLogItem {
  id: string;
  request_id: string;
  cache_entry_id: string | null;
  verification_type: string;
  verdict: TrustDecision;
  confidence_score: number;
  discrepancies: {
    flags?: string[];
    reason?: string;
  } | null;
  details: string;
  created_at: string;
}
