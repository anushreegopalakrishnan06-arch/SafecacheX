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
  grounding_verdict?: string | null;
  grounding_score?: number | null;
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

export interface ModelInfo {
  id?: string;
  model_name: string;
  provider: string;
  category: 'cheap' | 'powerful' | 'local';
  cost_per_1k_input_tokens: number;
  cost_per_1k_output_tokens: number;
  max_tokens: number;
  is_available: boolean;
  is_active: boolean;
  priority: number;
  capabilities: string[];
}

export interface RoutingPreview {
  selected_model: string;
  category: 'cheap' | 'powerful' | 'local';
  provider: string;
  reason: string;
  complexity_score: number;
  estimated_cost: number;
  fallback_models: string[];
}

export interface DocumentResponse {
  id: string;
  tenant_id: string;
  title: string;
  content_type: string;
  current_version: number;
  content_hash: string;
  is_active: boolean;
  total_chunks: number;
  created_at: string;
  updated_at: string;
}

export interface SecurityMetrics {
  total_events: number;
  critical_events: number;
  high_events: number;
  prompt_injections_blocked: number;
  cache_poisoning_blocked: number;
  threat_block_rate: number;
}

export interface SecurityEventItem {
  id: string;
  tenant_id?: string;
  request_id?: string;
  event_type: string;
  severity: string;
  detected_payload?: string;
  action_taken: string;
  details?: any;
  created_at: string;
}

export interface CostAnalytics {
  total_queries: number;
  cache_hits: number;
  cache_misses: number;
  cache_hit_rate: number;
  actual_operational_cost: number;
  counterfactual_cost: number;
  net_savings: number;
  savings_percentage: number;
  total_tokens_saved: number;
  cost_breakdown: {
    llm_generation_cost: number;
    vector_embedding_cost: number;
    chroma_retrieval_cost: number;
    trust_verification_cost: number;
  };
}

export interface EvictionResult {
  policy: string;
  evicted_count: number;
  evicted_entry_ids: string[];
  freed_memory_estimated_bytes: number;
}
