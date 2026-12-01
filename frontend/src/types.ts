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
  live_counts?: {
    cache_entries: number;
    source_documents: number;
    total_requests: number;
    registered_models: number;
  };
  gemini_configured?: boolean;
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

export interface SystemMetrics {
  total_requests: number;
  cache_hits: number;
  cache_misses: number;
  hit_rate_pct: number;
  avg_latency_ms: number;
  p50_latency_ms: number;
  p95_latency_ms: number;
  wrong_hits_detected: number;
  wrong_hit_rate_pct: number;
  outdated_entries_detected: number;
  security_threats_blocked: number;
  total_tokens_saved: number;
  total_cost_saved_usd: number;
  total_cache_entries: number;
  total_documents: number;
  model_routing_distribution: Record<string, number>;
  decision_distribution: Record<string, number>;
  hourly_traffic: Array<{ hour: string; requests: number; cache_hits: number }>;
  recent_requests: Array<{
    id: string;
    tenant_id: string;
    query: string;
    cache_hit: boolean;
    similarity_score?: number | null;
    tdo_decision?: string | null;
    selected_model?: string | null;
    latency_ms: number;
    estimated_cost: number;
    created_at?: string | null;
  }>;
}

export interface BenchmarkScenarioInput {
  id?: string;
  query: string;
  cached_query?: string;
  cached_answer?: string;
  cached_status?: string;
  category: string;
  expected_behavior: string;
  trap_type?: string;
  is_adversarial?: boolean;
}

export interface SystemBenchmarkResult {
  system_name: string;
  total_queries: number;
  cache_hits: number;
  cache_misses: number;
  wrong_answers_served: number;
  incorrect_answer_rate_pct: number;
  security_violations_permitted: number;
  average_latency_ms: number;
  total_cost_usd: number;
  cost_reduction_pct: number;
  accuracy_pct: number;
}

export interface BenchmarkReport {
  benchmark_id: string;
  timestamp: string;
  dataset_size: number;
  live_entries_included?: number;
  comparison: SystemBenchmarkResult[];
  item_results: Array<{
    test_id: string;
    category: string;
    query: string;
    similarity_score: number;
    pure_cache_action: string;
    pure_cache_outcome: string;
    safecache_action: string;
    safecache_outcome: string;
    safecache_latency_ms?: number;
  }>;
  executive_summary: string;
}

export interface SystemSettings {
  strong_threshold: number;
  potential_threshold: number;
  weak_threshold: number;
  semantic_weight: number;
  intent_weight: number;
  entity_weight: number;
  attribute_weight: number;
  freshness_weight: number;
  numerical_weight: number;
  default_cheap_model: string;
  default_powerful_model: string;
  default_local_model: string;
  complexity_threshold: number;
  pii_masking_enabled: boolean;
  prompt_injection_detection_enabled: boolean;
  quarantine_unverified_entries: boolean;
  default_eviction_strategy: string;
  max_cache_entries: number;
  default_ttl_hours: number;
}
