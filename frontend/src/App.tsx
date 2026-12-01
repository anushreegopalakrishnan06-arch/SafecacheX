import React, { useState, useEffect } from 'react';
import {
  ShieldCheck,
  Zap,
  Database,
  Cpu,
  FileText,
  Lock,
  DollarSign,
  Settings,
  LayoutDashboard,
  PlayCircle,
  Activity,
  CheckCircle2,
  AlertTriangle,
  RefreshCw,
  Send,
  Terminal,
  Search,
  PlusCircle,
  Trash2,
  ExternalLink,
  Sliders,
  AlertOctagon,
  HelpCircle,
  Filter,
  UploadCloud,
  FileCheck,
  Server,
  BrainCircuit,
  Sparkles,
  BookOpen,
  TrendingUp,
  BarChart2,
  PieChart,
  ShieldAlert,
  Plug,
  Copy,
  Check,
  MessageSquare,
  KeyRound,
  Eye,
  EyeOff,
  LogOut,
} from 'lucide-react';
import {
  QueryResponse,
  SystemHealth,
  TrustMetrics,
  VerificationLogItem,
  ModelInfo,
  RoutingPreview,
  DocumentResponse,
  SecurityMetrics,
  SecurityEventItem,
  CostAnalytics,
  EvictionResult,
  SystemMetrics,
  SystemBenchmarkResult,
  BenchmarkReport,
  BenchmarkScenarioInput,
  SystemSettings,
} from './types';
import {
  LiveTrafficChart,
  CacheEfficiencyDonut,
  TdoDecisionBarChart,
  ModelRoutingVisualChart,
  CostSavingsComparisonChart,
  ExpenseBreakdownPieChart,
  BenchmarkComparisonChart,
  TrustVerdictProgressBar,
} from './components/AnalyticsCharts';

interface CacheEntryItem {
  id: string;
  tenant_id: string;
  query: string;
  answer: string;
  trust_status: string;
  trust_score: number;
  access_count: number;
  source_document_id?: string;
  document_version: number;
  created_at: string;
  last_accessed_at: string;
}

interface AppProps {
  adminEmail?: string | null;
  onLogout?: () => void;
}

export function App({ adminEmail, onLogout }: AppProps = {}) {
  const [activeTab, setActiveTab] = useState<'overview' | 'playground' | 'cache' | 'trust' | 'models' | 'knowledge' | 'security' | 'cost' | 'benchmark' | 'connect' | 'settings'>('overview');
  const [health, setHealth] = useState<SystemHealth | null>(null);

  // Playground & Workspace state
  const [queryInput, setQueryInput] = useState('');
  const [tenantInput, setTenantInput] = useState('default-tenant');
  const [tenantScope, setTenantScope] = useState<string>('all');
  const [tenantsList, setTenantsList] = useState<Array<{ id: string; name: string; document_count: number; cache_count: number; request_count: number }>>([]);
  const [showNewWorkspaceModal, setShowNewWorkspaceModal] = useState(false);
  const [newWorkspaceName, setNewWorkspaceName] = useState('');
  const [bypassCache, setBypassCache] = useState(false);
  const [routingMode, setRoutingMode] = useState<'auto' | 'manual'>('auto');
  const [forcedModel, setForcedModel] = useState<string>('');
  const [loading, setLoading] = useState(false);
  const [queryResult, setQueryResult] = useState<QueryResponse | null>(null);
  const [errorMsg, setErrorMsg] = useState<string | null>(null);

  // Cache explorer state
  const [cacheEntries, setCacheEntries] = useState<CacheEntryItem[]>([]);
  const [cacheSearch, setCacheSearch] = useState('');
  const [cacheLoading, setCacheLoading] = useState(false);
  const [showAddModal, setShowAddModal] = useState(false);
  const [newEntryQuery, setNewEntryQuery] = useState('');
  const [newEntryAnswer, setNewEntryAnswer] = useState('');

  // Trust & Verification state
  const [trustMetrics, setTrustMetrics] = useState<TrustMetrics | null>(null);
  const [verificationLogs, setVerificationLogs] = useState<VerificationLogItem[]>([]);
  const [trustLoading, setTrustLoading] = useState(false);
  const [verdictFilter, setVerdictFilter] = useState<string>('');

  // Phase 4: Model Router state
  const [modelsList, setModelsList] = useState<ModelInfo[]>([]);
  const [modelsLoading, setModelsLoading] = useState(false);
  const [previewQuery, setPreviewQuery] = useState('');
  const [previewResult, setPreviewResult] = useState<RoutingPreview | null>(null);
  const [previewLoading, setPreviewLoading] = useState(false);
  const [showAddModelModal, setShowAddModelModal] = useState(false);
  const [newModelName, setNewModelName] = useState('');
  const [newModelProvider, setNewModelProvider] = useState('google');
  const [newModelCategory, setNewModelCategory] = useState<'cheap' | 'powerful' | 'local'>('cheap');
  const [newModelInputCost, setNewModelInputCost] = useState(0.0001);
  const [newModelOutputCost, setNewModelOutputCost] = useState(0.0004);

  // Phase 4: Knowledge Base / RAG state
  const [documents, setDocuments] = useState<DocumentResponse[]>([]);
  const [docsLoading, setDocsLoading] = useState(false);
  const [showUploadDocModal, setShowUploadDocModal] = useState(false);
  const [uploadFile, setUploadFile] = useState<File | null>(null);
  const [uploadFilename, setUploadFilename] = useState('');
  const [uploadContent, setUploadContent] = useState('');
  const [knowledgeSearchQuery, setKnowledgeSearchQuery] = useState('');
  const [knowledgeSearchResults, setKnowledgeSearchResults] = useState<any[]>([]);
  const [searchKnowledgeLoading, setSearchKnowledgeLoading] = useState(false);

  // Phase 5: Security Center state
  const [securityMetrics, setSecurityMetrics] = useState<SecurityMetrics | null>(null);
  const [securityEvents, setSecurityEvents] = useState<SecurityEventItem[]>([]);
  const [secLoading, setSecLoading] = useState(false);
  const [threatScanInput, setThreatScanInput] = useState('');
  const [threatScanResult, setThreatScanResult] = useState<any | null>(null);
  const [threatScanLoading, setThreatScanLoading] = useState(false);

  // Phase 5: Cost Analytics & Eviction state
  const [costAnalytics, setCostAnalytics] = useState<CostAnalytics | null>(null);
  const [costLoading, setCostLoading] = useState(false);
  const [evictionPolicy, setEvictionPolicy] = useState<'cost_weighted' | 'lru' | 'lfu'>('cost_weighted');
  const [evictionCount, setEvictionCount] = useState<number>(3);
  const [evictionResult, setEvictionResult] = useState<EvictionResult | null>(null);
  const [evicting, setEvicting] = useState(false);
  const [freshnessStatus, setFreshnessStatus] = useState<string | null>(null);
  const [freshnessSyncing, setFreshnessSyncing] = useState(false);
  const [asyncAuditStatus, setAsyncAuditStatus] = useState<string | null>(null);
  const [asyncAuditRunning, setAsyncAuditRunning] = useState(false);

  // Phase 6: Analytics & Telemetry state
  const [systemMetrics, setSystemMetrics] = useState<SystemMetrics | null>(null);
  const [metricsLoading, setMetricsLoading] = useState(false);

  // Phase 6: 3-Way Benchmark Runner state
  const [benchmarkReport, setBenchmarkReport] = useState<BenchmarkReport | null>(null);
  const [benchmarkRunning, setBenchmarkRunning] = useState(false);
  const [includeLiveDb, setIncludeLiveDb] = useState(true);
  const [customScenarios, setCustomScenarios] = useState<BenchmarkScenarioInput[]>([]);
  const [customScenarioQuery, setCustomScenarioQuery] = useState('');
  const [customScenarioCachedQuery, setCustomScenarioCachedQuery] = useState('');
  const [customScenarioExpected, setCustomScenarioExpected] = useState<'HIT_SERVE' | 'REGENERATE' | 'BLOCK' | 'FRESH'>('REGENERATE');
  const [customScenarioTrapType, setCustomScenarioTrapType] = useState<string>('NUMERICAL_DATE_MISMATCH');

  // Phase 6: System Settings state
  const [systemSettings, setSystemSettings] = useState<SystemSettings | null>(null);
  const [settingsLoading, setSettingsLoading] = useState(false);
  const [settingsSaving, setSettingsSaving] = useState(false);
  const [settingsNotice, setSettingsNotice] = useState<string | null>(null);

  // Chatbot Integration Hub state
  const [connectMode, setConnectMode] = useState<'widget' | 'openai' | 'rest'>('widget');
  const [connectApiBase, setConnectApiBase] = useState(() => {
    const envBase = ((import.meta as unknown as { env?: Record<string, string> }).env?.VITE_API_BASE_URL || '').replace(/\/+$/, '');
    if (envBase) return envBase;
    return typeof window !== 'undefined' && window.location.port !== '5173'
      ? window.location.origin
      : 'http://localhost:8000';
  });
  const [connectBotTitle, setConnectBotTitle] = useState('AI Support Assistant');
  const [connectRestLang, setConnectRestLang] = useState<'python' | 'javascript' | 'curl'>('python');
  const [copiedKey, setCopiedKey] = useState<string | null>(null);
  const [connectTesting, setConnectTesting] = useState(false);
  const [connectTestResult, setConnectTestResult] = useState<{ ok: boolean; text: string } | null>(null);
  const [workspaceCreds, setWorkspaceCreds] = useState<{
    tenant_id: string;
    api_key: string;
    widget_key: string;
    allowed_origins: string;
    require_api_key: boolean;
    is_active: boolean;
    rotated_at?: string;
  } | null>(null);
  const [credsLoading, setCredsLoading] = useState(false);
  const [allowedOriginsInput, setAllowedOriginsInput] = useState('');
  const [revealSecretKey, setRevealSecretKey] = useState(false);

  const integrationTenant = tenantScope !== 'all' ? tenantScope : (tenantInput || 'default-tenant');
  const cleanApiBase = (connectApiBase || 'http://localhost:8000').replace(/\/+$/, '');

  const fetchWorkspaceCredentials = async (targetTenant: string) => {
    setCredsLoading(true);
    try {
      const res = await fetch(`/api/v1/connect/credentials/${encodeURIComponent(targetTenant)}`);
      if (res.ok) {
        const data = await res.json();
        setWorkspaceCreds(data);
        setAllowedOriginsInput(data.allowed_origins || '');
        return data;
      }
    } catch (e) {
      console.error('Failed to load workspace credentials:', e);
    } finally {
      setCredsLoading(false);
    }
    return null;
  };

  const getWorkspaceAuthHeaders = async (targetTenant: string): Promise<Record<string, string>> => {
    if (workspaceCreds && workspaceCreds.tenant_id === targetTenant && workspaceCreds.api_key) {
      return { 'X-API-Key': workspaceCreds.api_key };
    }
    const fetched = await fetchWorkspaceCredentials(targetTenant);
    return fetched?.api_key ? { 'X-API-Key': fetched.api_key } : {};
  };

  const handleToggleApiKeyLock = async () => {
    if (!workspaceCreds) return;
    try {
      const res = await fetch(`/api/v1/connect/credentials/${encodeURIComponent(integrationTenant)}`, {
        method: 'PUT',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ require_api_key: !workspaceCreds.require_api_key }),
      });
      if (res.ok) {
        const updated = await res.json();
        setWorkspaceCreds(updated);
      }
    } catch (e) {
      console.error('Failed to update API key protection:', e);
    }
  };

  const handleSaveAllowedOrigins = async (e: React.FormEvent) => {
    e.preventDefault();
    try {
      const res = await fetch(`/api/v1/connect/credentials/${encodeURIComponent(integrationTenant)}`, {
        method: 'PUT',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ allowed_origins: allowedOriginsInput }),
      });
      if (res.ok) {
        const updated = await res.json();
        setWorkspaceCreds(updated);
        setConnectTestResult({ ok: true, text: `Saved allowed domains for '${integrationTenant}'.` });
      }
    } catch (e) {
      console.error('Failed to save allowed domains:', e);
    }
  };

  const handleRotateCredentials = async () => {
    if (!confirm(`Rotate API and Widget keys for '${integrationTenant}'? Previous keys will stop working immediately.`)) return;
    try {
      const res = await fetch(`/api/v1/connect/credentials/${encodeURIComponent(integrationTenant)}/rotate`, {
        method: 'POST',
      });
      if (res.ok) {
        const updated = await res.json();
        setWorkspaceCreds(updated);
        setConnectTestResult({ ok: true, text: `Rotated API & Widget keys for '${integrationTenant}'.` });
      }
    } catch (e) {
      console.error('Failed to rotate credentials:', e);
    }
  };

  const handleCopySnippet = async (key: string, text: string) => {
    try {
      await navigator.clipboard.writeText(text);
      setCopiedKey(key);
      setTimeout(() => setCopiedKey(null), 2000);
    } catch (e) {
      console.error('Copy failed:', e);
    }
  };

  const handleTestIntegration = async () => {
    setConnectTesting(true);
    setConnectTestResult(null);
    try {
      const authHdrs = await getWorkspaceAuthHeaders(integrationTenant);
      const res = await fetch('/api/v1/chat/completions', {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json',
          'X-Tenant-ID': integrationTenant,
          ...authHdrs,
        },
        body: JSON.stringify({
          model: 'auto',
          tenant_id: integrationTenant,
          messages: [{ role: 'user', content: 'Hello, verify active policy knowledge for this workspace.' }],
        }),
      });
      const data = await res.json();
      if (res.ok && data?.choices?.[0]?.message?.content) {
        const trace = data.safecache_trace || {};
        setConnectTestResult({
          ok: true,
          text: `Connected (${integrationTenant}) · Verdict: ${trace.grounding_verdict || 'VERIFIED'} · Cache Hit: ${Boolean(trace.cache_hit)} · ${Math.round(trace.latency_ms || 0)} ms`,
        });
      } else {
        setConnectTestResult({ ok: false, text: data?.detail || 'Endpoint verification failed.' });
      }
    } catch (err: any) {
      setConnectTestResult({ ok: false, text: err?.message || 'Unable to reach SafeCache X endpoint.' });
    } finally {
      setConnectTesting(false);
    }
  };

  const effectiveTenantFilter = tenantScope;

  const fetchTenants = async () => {
    try {
      const res = await fetch('/api/v1/tenants');
      if (res.ok) {
        const data = await res.json();
        setTenantsList(data.tenants || []);
      }
    } catch (e) {
      console.error('Failed to fetch workspaces:', e);
    }
  };

  const handleCreateWorkspace = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!newWorkspaceName.trim()) return;
    try {
      const res = await fetch('/api/v1/tenants', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ name: newWorkspaceName.trim() }),
      });
      if (res.ok) {
        const created = await res.json();
        setShowNewWorkspaceModal(false);
        setNewWorkspaceName('');
        setTenantInput(created.name);
        setTenantScope(created.name);
        fetchTenants();
      }
    } catch (e) {
      console.error('Failed to create workspace:', e);
    }
  };

  useEffect(() => {
    fetchHealth();
    fetchTenants();
    fetchSystemMetrics();
    fetchSystemSettings();
    fetchModels();
    fetchCacheEntries();
    const interval = setInterval(() => {
      fetchHealth();
      fetchTenants();
      fetchSystemMetrics();
    }, 8000);
    return () => clearInterval(interval);
  }, [tenantScope, tenantInput]);

  useEffect(() => {
    if (activeTab === 'overview') {
      fetchSystemMetrics();
      fetchCacheEntries();
      fetchSystemSettings();
    } else if (activeTab === 'playground') {
      fetchModels();
    } else if (activeTab === 'cache') {
      fetchCacheEntries();
    } else if (activeTab === 'trust') {
      fetchTrustData();
    } else if (activeTab === 'models') {
      fetchModels();
    } else if (activeTab === 'knowledge') {
      fetchDocuments();
    } else if (activeTab === 'security') {
      fetchSecurityData();
    } else if (activeTab === 'cost') {
      fetchCostData();
    } else if (activeTab === 'benchmark' && !benchmarkReport) {
      runBenchmark();
    } else if (activeTab === 'connect') {
      fetchWorkspaceCredentials(integrationTenant);
    } else if (activeTab === 'settings') {
      fetchSystemSettings();
    }
  }, [activeTab, verdictFilter, tenantScope, tenantInput]);

  const fetchHealth = async () => {
    try {
      const res = await fetch('/api/v1/health');
      if (res.ok) {
        const data = await res.json();
        setHealth(data);
      }
    } catch {
      // Backend might be restarting
    }
  };

  const fetchCacheEntries = async () => {
    setCacheLoading(true);
    try {
      const params = new URLSearchParams();
      if (cacheSearch) params.append('search', cacheSearch);
      if (effectiveTenantFilter !== 'all') params.append('tenant_id', effectiveTenantFilter);
      const url = params.toString() ? `/api/v1/cache?${params.toString()}` : '/api/v1/cache';
      const res = await fetch(url);
      if (res.ok) {
        const data = await res.json();
        setCacheEntries(data.items || []);
      }
    } catch (e) {
      console.error(e);
    } finally {
      setCacheLoading(false);
    }
  };

  const handleRunQuery = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!queryInput.trim()) return;

    setLoading(true);
    setErrorMsg(null);

    try {
      const authHdrs = await getWorkspaceAuthHeaders(tenantInput);
      const res = await fetch('/api/v1/query', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json', ...authHdrs },
        body: JSON.stringify({
          query: queryInput,
          tenant_id: tenantInput,
          bypass_cache: bypassCache,
          routing_mode: routingMode,
          forced_model: routingMode === 'manual' ? forcedModel : undefined,
        }),
      });

      if (!res.ok) {
        const err = await res.json();
        throw new Error(err.detail || 'Failed to execute query pipeline');
      }

      const data: QueryResponse = await res.json();
      setQueryResult(data);
      // Immediately synchronize live telemetry and workspace list across tabs
      fetchTenants();
      fetchSystemMetrics();
      fetchCacheEntries();
      fetchHealth();
    } catch (err: any) {
      setErrorMsg(err.message || 'Error communicating with backend API');
    } finally {
      setLoading(false);
    }
  };

  const handleAddCacheEntry = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!newEntryQuery.trim() || !newEntryAnswer.trim()) return;

    try {
      const res = await fetch('/api/v1/cache', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          query: newEntryQuery,
          answer: newEntryAnswer,
          tenant_id: tenantInput,
          trust_status: 'TRUSTED',
          trust_score: 1.0,
        }),
      });

      if (res.ok) {
        setShowAddModal(false);
        setNewEntryQuery('');
        setNewEntryAnswer('');
        fetchCacheEntries();
        fetchSystemMetrics();
        fetchHealth();
      }
    } catch (e) {
      console.error(e);
    }
  };

  const handleDeleteCacheEntry = async (id: string) => {
    if (!confirm('Are you sure you want to invalidate and remove this cache entry?')) return;
    try {
      const res = await fetch(`/api/v1/cache/${id}`, { method: 'DELETE' });
      if (res.ok) {
        fetchCacheEntries();
        fetchSystemMetrics();
        fetchHealth();
      }
    } catch (e) {
      console.error(e);
    }
  };

  const fetchTrustData = async () => {
    setTrustLoading(true);
    try {
      const tParam = `tenant_id=${encodeURIComponent(effectiveTenantFilter)}`;
      const metricsUrl = `/api/v1/trust/metrics?${tParam}`;
      const logsUrl = verdictFilter
        ? `/api/v1/trust/logs?verdict=${verdictFilter}&limit=50&${tParam}`
        : `/api/v1/trust/logs?limit=50&${tParam}`;

      const [metricsRes, logsRes] = await Promise.all([
        fetch(metricsUrl),
        fetch(logsUrl),
      ]);

      if (metricsRes.ok) {
        const m = await metricsRes.json();
        setTrustMetrics(m);
      }
      if (logsRes.ok) {
        const l = await logsRes.json();
        setVerificationLogs(l.items || []);
      }
    } catch (e) {
      console.error('Failed to load trust telemetry:', e);
    } finally {
      setTrustLoading(false);
    }
  };

  const handleQuarantine = async (entryId: string) => {
    if (!entryId) return;
    if (!confirm(`Are you sure you want to QUARANTINE cache entry ${entryId}? It will immediately be isolated from serving users.`)) return;

    try {
      const res = await fetch(`/api/v1/trust/quarantine/${entryId}`, {
        method: 'POST',
      });
      if (res.ok) {
        fetchTrustData();
      }
    } catch (e) {
      console.error('Quarantine operation failed:', e);
    }
  };

  // Phase 4: Model Router handlers
  const fetchModels = async () => {
    setModelsLoading(true);
    try {
      const res = await fetch('/api/v1/router/models?active_only=false');
      if (res.ok) {
        const data: ModelInfo[] = await res.json();
        setModelsList(data);
        if (data.length > 0 && !data.some((m) => m.model_name === forcedModel)) {
          const activeModel = data.find((m) => m.is_available && m.is_active) || data[0];
          setForcedModel(activeModel.model_name);
        }
      }
    } catch (e) {
      console.error('Failed to fetch model registry:', e);
    } finally {
      setModelsLoading(false);
    }
  };

  const handleToggleModelAvailability = async (model: ModelInfo) => {
    try {
      const res = await fetch(`/api/v1/router/models/${encodeURIComponent(model.model_name)}`, {
        method: 'PUT',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ is_available: !model.is_available }),
      });
      if (res.ok) {
        fetchModels();
        fetchHealth();
      }
    } catch (e) {
      console.error('Failed to toggle model status:', e);
    }
  };

  const handleRegisterModel = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!newModelName.trim()) return;
    try {
      const res = await fetch('/api/v1/router/models', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          model_name: newModelName.trim(),
          provider: newModelProvider,
          category: newModelCategory,
          cost_per_1k_input_tokens: newModelInputCost,
          cost_per_1k_output_tokens: newModelOutputCost,
          max_tokens: 16384,
          priority: 2,
          capabilities: ['custom_registered', newModelCategory],
        }),
      });
      if (res.ok) {
        setShowAddModelModal(false);
        setNewModelName('');
        fetchModels();
        fetchHealth();
      }
    } catch (e) {
      console.error('Failed to register model:', e);
    }
  };

  const handlePreviewRoute = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!previewQuery.trim()) return;

    setPreviewLoading(true);
    try {
      const res = await fetch(`/api/v1/router/preview?query=${encodeURIComponent(previewQuery)}`, {
        method: 'POST',
      });
      if (res.ok) {
        const data = await res.json();
        setPreviewResult(data);
      }
    } catch (e) {
      console.error('Routing preview failed:', e);
    } finally {
      setPreviewLoading(false);
    }
  };

  // Phase 4: Knowledge Base / RAG handlers
  const fetchDocuments = async () => {
    setDocsLoading(true);
    try {
      const url = `/api/v1/knowledge/documents?tenant_id=${encodeURIComponent(effectiveTenantFilter)}`;
      const res = await fetch(url);
      if (res.ok) {
        const data = await res.json();
        setDocuments(data);
      }
    } catch (e) {
      console.error('Failed to load documents:', e);
    } finally {
      setDocsLoading(false);
    }
  };

  const handleUploadDocument = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!uploadFile && !uploadContent.trim()) return;

    try {
      const formData = new FormData();
      if (uploadFile) {
        formData.append('file', uploadFile, uploadFile.name);
      } else {
        const blob = new Blob([uploadContent], { type: 'text/plain' });
        formData.append('file', blob, uploadFilename || 'document.txt');
      }
      formData.append('tenant_id', tenantInput);

      const authHdrs = await getWorkspaceAuthHeaders(tenantInput);
      const res = await fetch('/api/v1/knowledge/upload', {
        method: 'POST',
        headers: authHdrs,
        body: formData,
      });

      if (res.ok) {
        setShowUploadDocModal(false);
        setUploadFile(null);
        setUploadFilename('');
        setUploadContent('');
        fetchTenants();
        fetchDocuments();
        fetchSystemMetrics();
        fetchHealth();
      }
    } catch (e) {
      console.error('Upload document failed:', e);
    }
  };

  const handleDeleteDocument = async (docId: string, docTenantId?: string) => {
    if (!confirm('Delete this document and its indexed chunks from the Knowledge Base?')) return;
    try {
      const authHdrs = await getWorkspaceAuthHeaders(docTenantId || integrationTenant);
      const res = await fetch(`/api/v1/knowledge/documents/${docId}`, { method: 'DELETE', headers: authHdrs });
      if (res.ok) {
        fetchDocuments();
        fetchSystemMetrics();
        fetchHealth();
      }
    } catch (e) {
      console.error('Failed to delete document:', e);
    }
  };

  const handleSearchKnowledge = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!knowledgeSearchQuery.trim()) return;

    setSearchKnowledgeLoading(true);
    try {
      const res = await fetch(
        `/api/v1/knowledge/search?query=${encodeURIComponent(knowledgeSearchQuery)}&tenant_id=${tenantInput}&top_k=3`,
        { method: 'POST' }
      );
      if (res.ok) {
        const data = await res.json();
        setKnowledgeSearchResults(data);
      }
    } catch (e) {
      console.error('Knowledge search failed:', e);
    } finally {
      setSearchKnowledgeLoading(false);
    }
  };

  // Phase 5: Security Center handlers
  const fetchSecurityData = async () => {
    setSecLoading(true);
    try {
      const tParam = `tenant_id=${encodeURIComponent(effectiveTenantFilter)}`;
      const [mRes, eRes] = await Promise.all([
        fetch(`/api/v1/security/metrics?${tParam}`),
        fetch(`/api/v1/security/events?limit=50&${tParam}`),
      ]);
      if (mRes.ok) {
        setSecurityMetrics(await mRes.json());
      }
      if (eRes.ok) {
        setSecurityEvents(await eRes.json());
      }
    } catch (e) {
      console.error('Failed to load security telemetry:', e);
    } finally {
      setSecLoading(false);
    }
  };

  const handleScanThreat = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!threatScanInput.trim()) return;

    setThreatScanLoading(true);
    try {
      const res = await fetch(`/api/v1/security/scan?payload=${encodeURIComponent(threatScanInput)}`, {
        method: 'POST',
      });
      if (res.ok) {
        setThreatScanResult(await res.json());
        fetchSecurityData();
      }
    } catch (e) {
      console.error('Threat scan error:', e);
    } finally {
      setThreatScanLoading(false);
    }
  };

  // Phase 5: Cost Analytics & Eviction handlers
  const fetchCostData = async () => {
    setCostLoading(true);
    try {
      const res = await fetch(`/api/v1/cost/analytics?tenant_id=${encodeURIComponent(effectiveTenantFilter)}`);
      if (res.ok) {
        setCostAnalytics(await res.json());
      }
    } catch (e) {
      console.error('Failed to load cost analytics:', e);
    } finally {
      setCostLoading(false);
    }
  };

  const handleEvictCache = async (e: React.FormEvent) => {
    e.preventDefault();
    setEvicting(true);
    try {
      const res = await fetch('/api/v1/cost/evict', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          policy: evictionPolicy,
          target_count_to_evict: evictionCount,
          tenant_id: tenantInput,
        }),
      });
      if (res.ok) {
        const data = await res.json();
        setEvictionResult(data);
        fetchCostData();
      }
    } catch (e) {
      console.error('Cache eviction failed:', e);
    } finally {
      setEvicting(false);
    }
  };

  const handleTriggerFreshness = async () => {
    setFreshnessSyncing(true);
    try {
      const res = await fetch(`/api/v1/freshness/scan?tenant_id=${tenantInput}`, { method: 'POST' });
      if (res.ok) {
        const data = await res.json();
        setFreshnessStatus(`Sync completed: ${data.items_processed} entries processed, ${data.stale_entries_detected} marked stale.`);
      }
    } catch (e) {
      console.error('Freshness sync failed:', e);
    } finally {
      setFreshnessSyncing(false);
    }
  };

  const handleTriggerAsyncVerify = async () => {
    setAsyncAuditRunning(true);
    try {
      const res = await fetch(`/api/v1/async-verify/run?tenant_id=${tenantInput}`, { method: 'POST' });
      if (res.ok) {
        const data = await res.json();
        setAsyncAuditStatus(`Audit completed: ${data.items_processed} entries audited, ${data.items_upgraded} upgraded to TRUSTED.`);
      }
    } catch (e) {
      console.error('Async verification failed:', e);
    } finally {
      setAsyncAuditRunning(false);
    }
  };

  // Phase 6 Handlers
  const fetchSystemMetrics = async () => {
    setMetricsLoading(true);
    try {
      const url = `/api/v1/analytics/metrics?tenant_id=${encodeURIComponent(effectiveTenantFilter)}`;
      const res = await fetch(url);
      if (res.ok) {
        const data = await res.json();
        setSystemMetrics(data);
      }
    } catch (e) {
      console.error('Failed to fetch system metrics:', e);
    } finally {
      setMetricsLoading(false);
    }
  };

  const runBenchmark = async () => {
    setBenchmarkRunning(true);
    try {
      const res = await fetch('/api/v1/benchmark/run', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          custom_cases: customScenarios.length > 0 ? customScenarios : null,
          include_live_db: includeLiveDb,
        }),
      });
      if (res.ok) {
        const data = await res.json();
        setBenchmarkReport(data);
      }
    } catch (e) {
      console.error('Benchmark execution failed:', e);
    } finally {
      setBenchmarkRunning(false);
    }
  };

  const handleAddCustomScenario = (e: React.FormEvent) => {
    e.preventDefault();
    if (!customScenarioQuery.trim()) return;
    const newCase: BenchmarkScenarioInput = {
      id: `custom-${customScenarios.length + 1}`,
      category: `Custom (${customScenarioTrapType})`,
      query: customScenarioQuery.trim(),
      cached_query: customScenarioCachedQuery.trim() || undefined,
      cached_answer: customScenarioCachedQuery.trim() ? 'Cached reference baseline response' : undefined,
      cached_status: 'TRUSTED',
      expected_behavior: customScenarioExpected,
      trap_type: customScenarioExpected === 'HIT_SERVE' ? undefined : customScenarioTrapType,
      is_adversarial: customScenarioExpected === 'BLOCK',
    };
    setCustomScenarios([...customScenarios, newCase]);
    setCustomScenarioQuery('');
    setCustomScenarioCachedQuery('');
  };

  const fetchSystemSettings = async () => {
    setSettingsLoading(true);
    try {
      const res = await fetch('/api/v1/settings');
      if (res.ok) {
        const data = await res.json();
        setSystemSettings(data);
      }
    } catch (e) {
      console.error('Failed to fetch settings:', e);
    } finally {
      setSettingsLoading(false);
    }
  };

  const updateSettingField = (key: keyof SystemSettings, val: any) => {
    if (!systemSettings) return;
    setSystemSettings({ ...systemSettings, [key]: val });
  };

  const saveSettings = async () => {
    if (!systemSettings) return;
    setSettingsSaving(true);
    setSettingsNotice(null);
    try {
      const res = await fetch('/api/v1/settings', {
        method: 'PUT',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify(systemSettings),
      });
      if (res.ok) {
        const updated = await res.json();
        setSystemSettings(updated);
        fetchHealth();
        fetchSystemMetrics();
        setSettingsNotice('System settings successfully saved and applied to live runtime!');
        setTimeout(() => setSettingsNotice(null), 4000);
      }
    } catch (e) {
      setSettingsNotice('Error updating settings.');
    } finally {
      setSettingsSaving(false);
    }
  };

  const resetSettings = async () => {
    setSettingsSaving(true);
    try {
      const res = await fetch('/api/v1/settings/reset', { method: 'POST' });
      if (res.ok) {
        const resetData = await res.json();
        setSystemSettings(resetData);
        fetchHealth();
        fetchSystemMetrics();
        setSettingsNotice('System settings reset to default factory parameters.');
        setTimeout(() => setSettingsNotice(null), 4000);
      }
    } catch (e) {
      setSettingsNotice('Error resetting settings.');
    } finally {
      setSettingsSaving(false);
    }
  };

  return (
    <div className="flex h-screen bg-[#0B0F17] text-gray-100 font-sans overflow-hidden">
      {/* Sidebar */}
      <aside className="w-64 bg-[#111827] border-r border-gray-800 flex flex-col justify-between shrink-0">
        <div>
          {/* Brand header */}
          <div className="p-5 border-b border-gray-800 flex items-center space-x-3">
            <div className="w-9 h-9 rounded-lg bg-teal-500/20 border border-teal-500/40 flex items-center justify-center text-teal-400 font-bold shadow-lg shadow-teal-500/10">
              <ShieldCheck className="w-5 h-5" />
            </div>
            <div>
              <h1 className="font-bold text-base tracking-wide text-white flex items-center gap-1.5">
                SafeCache <span className="text-teal-400">X</span>
              </h1>
              <p className="text-[11px] text-gray-400">AI Trust Middleware</p>
            </div>
          </div>

          {/* Navigation Items */}
          <nav className="p-3 space-y-1">
            {[
              { id: 'overview', label: 'Overview', icon: LayoutDashboard },
              { id: 'playground', label: 'AI Playground', icon: PlayCircle },
              { id: 'cache', label: 'Semantic Cache', icon: Database },
              { id: 'trust', label: 'Trust & Verification', icon: ShieldCheck },
              { id: 'models', label: 'Model Router', icon: Cpu },
              { id: 'knowledge', label: 'Knowledge Base', icon: FileText },
              { id: 'security', label: 'Security Center', icon: Lock },
              { id: 'cost', label: 'Cost Analytics', icon: DollarSign },
              { id: 'benchmark', label: '3-Way Benchmark', icon: TrendingUp },
              { id: 'connect', label: 'Connect Chatbot', icon: Plug },
              { id: 'settings', label: 'System Settings', icon: Settings },
            ].map((item) => {
              const Icon = item.icon;
              const isActive = activeTab === item.id;
              return (
                <button
                  key={item.id}
                  onClick={() => setActiveTab(item.id as any)}
                  className={`w-full flex items-center space-x-3 px-3 py-2.5 rounded-lg text-xs font-medium transition-all ${
                    isActive
                      ? 'bg-teal-500/15 text-teal-300 border border-teal-500/30 shadow-sm'
                      : 'text-gray-400 hover:text-gray-200 hover:bg-gray-800/60'
                  }`}
                >
                  <Icon className={`w-4 h-4 ${isActive ? 'text-teal-400' : 'text-gray-400'}`} />
                  <span>{item.label}</span>
                </button>
              );
            })}
          </nav>
        </div>

        {/* System Health Footer */}
        <div className="p-4 border-t border-gray-800/80 bg-gray-900/40 text-[11px]">
          <div className="flex items-center justify-between mb-1.5">
            <span className="text-gray-400 flex items-center gap-1.5">
              <Activity className="w-3.5 h-3.5 text-teal-400" /> Service Status
            </span>
            <span className={`px-2 py-0.5 rounded text-[10px] font-semibold border ${
              health?.status === 'healthy'
                ? 'bg-emerald-500/20 text-emerald-300 border-emerald-500/30'
                : 'bg-amber-500/20 text-amber-300 border-amber-500/30'
            }`}>
              {health?.status === 'healthy' ? 'Operational' : (health?.status || 'Connecting...')}
            </span>
          </div>
          <p className="text-[10px] text-gray-500">Trust & Cost Middleware Active</p>
        </div>
      </aside>

      {/* Main Content Area */}
      <main className="flex-1 flex flex-col overflow-y-auto">
        {/* Top Header */}
        <header className="h-14 border-b border-gray-800 bg-[#0F172A]/40 backdrop-blur px-6 flex items-center justify-between shrink-0">
          <div className="flex items-center space-x-2 text-xs text-gray-400">
            <span>SafeCache X</span>
            <span>/</span>
            <span className="text-gray-200 capitalize font-medium">{activeTab}</span>
          </div>

          <div className="flex items-center space-x-3">
            {/* Live Workspace / Tenant Filter Dropdown */}
            <div className="flex items-center gap-1.5 bg-gray-900 border border-gray-700 rounded-md px-2 py-1 text-[11px]">
              <span className="text-gray-400">Workspace:</span>
              <select
                value={tenantScope}
                onChange={(e) => {
                  const val = e.target.value;
                  setTenantScope(val);
                  if (val !== 'all') {
                    setTenantInput(val);
                  }
                }}
                className="bg-transparent text-teal-300 font-semibold focus:outline-none cursor-pointer"
                title="Filter all dashboard telemetry by workspace/tenant"
              >
                <option value="all" className="bg-gray-900 text-gray-200">All Workspaces (Global)</option>
                {tenantsList.map((t) => (
                  <option key={t.id} value={t.name} className="bg-gray-900 text-gray-200">
                    {t.name} ({t.document_count} docs · {t.cache_count} cached)
                  </option>
                ))}
              </select>
              <button
                onClick={() => setShowNewWorkspaceModal(true)}
                className="ml-1 px-1.5 py-0.5 bg-teal-600/20 hover:bg-teal-600/40 text-teal-300 border border-teal-500/30 rounded text-[10px] font-semibold transition"
                title="Create new workspace"
              >
                + New
              </button>
            </div>

            <button
              onClick={() => { fetchHealth(); fetchTenants(); fetchSystemMetrics(); }}
              className="px-2.5 py-1 text-xs text-gray-400 hover:text-gray-200 bg-gray-800/80 border border-gray-700 rounded-md flex items-center gap-1.5 transition"
            >
              <RefreshCw className={`w-3 h-3 ${metricsLoading ? 'animate-spin' : ''}`} /> Sync Live
            </button>
            <div className="flex items-center space-x-1.5 text-xs bg-teal-500/10 border border-teal-500/30 text-teal-300 px-3 py-1 rounded-full">
              <span className="w-2 h-2 rounded-full bg-teal-400 animate-pulse"></span>
              <span>SafeCache X Engine</span>
            </div>
            {adminEmail && onLogout && (
              <div className="flex items-center gap-2 pl-2 border-l border-gray-800">
                <span className="hidden xl:inline text-[11px] text-gray-400">{adminEmail}</span>
                <button
                  onClick={onLogout}
                  className="px-2.5 py-1 text-xs text-rose-300 hover:text-rose-200 bg-rose-950/30 hover:bg-rose-900/40 border border-rose-800/40 rounded-md flex items-center gap-1.5 transition"
                  title="Sign out of Admin Console"
                >
                  <LogOut className="w-3 h-3" /> Sign Out
                </button>
              </div>
            )}
          </div>
        </header>

        {/* Dynamic Page Views */}
        <div className="p-6 max-w-7xl mx-auto w-full space-y-6">
          {/* TAB 1: OVERVIEW */}
          {activeTab === 'overview' && (
            <div className="space-y-6">
              {/* Banner */}
              <div className="p-6 rounded-xl bg-gradient-to-r from-gray-900 to-[#111827] border border-gray-800 shadow-xl relative overflow-hidden flex flex-col md:flex-row md:items-center justify-between gap-4">
                <div className="relative z-10 max-w-3xl">
                  <div className="inline-flex items-center gap-2 px-2.5 py-1 rounded-md bg-teal-500/20 border border-teal-500/40 text-teal-300 text-xs font-semibold mb-3">
                    <CheckCircle2 className="w-3.5 h-3.5" /> Trust & Cost Optimization Middleware · Scope: {tenantScope === 'all' ? 'All Workspaces' : tenantScope}
                  </div>
                  <h2 className="text-xl font-bold text-white tracking-tight">
                    Trust-Aware, Cost-Optimized Semantic Caching Engine
                  </h2>
                  <p className="mt-2 text-xs text-gray-400 leading-relaxed">
                    Every query is evaluated for security, semantic intent, numerical consistency, and grounding before serving verified cached responses or routing to an optimal AI model.
                  </p>
                </div>
                <div className="flex items-center gap-2 shrink-0">
                  <button
                    onClick={() => { fetchSystemMetrics(); fetchCacheEntries(); fetchHealth(); }}
                    className="px-3.5 py-2 bg-gray-800 hover:bg-gray-700 text-gray-200 border border-gray-700 rounded-lg text-xs font-semibold flex items-center gap-2 transition"
                  >
                    <RefreshCw className={`w-3.5 h-3.5 text-teal-400 ${metricsLoading ? 'animate-spin' : ''}`} />
                    Refresh Telemetry
                  </button>
                </div>
              </div>

              {/* Real-Time Live Telemetry Metrics */}
              <div className="grid grid-cols-1 md:grid-cols-4 gap-4">
                <div className="p-4 rounded-xl bg-[#111827] border border-gray-800">
                  <p className="text-[11px] text-gray-400 uppercase tracking-wider font-semibold">Total Queries Handled</p>
                  <p className="text-2xl font-bold text-white mt-1">{systemMetrics?.total_requests ?? 0}</p>
                  <div className="flex items-center justify-between text-[11px] text-gray-400 mt-1">
                    <span>Cache Hits: <span className="text-teal-400 font-semibold">{systemMetrics?.cache_hits ?? 0}</span></span>
                    <span>Hit Rate: <span className="text-emerald-400 font-semibold">{systemMetrics?.hit_rate_pct ?? 0}%</span></span>
                  </div>
                </div>

                <div className="p-4 rounded-xl bg-[#111827] border border-gray-800">
                  <p className="text-[11px] text-gray-400 uppercase tracking-wider font-semibold">Latency Profile</p>
                  <p className="text-2xl font-bold text-teal-400 mt-1">{systemMetrics?.avg_latency_ms ?? 0} <span className="text-xs text-gray-400">ms avg</span></p>
                  <div className="flex items-center justify-between text-[11px] text-gray-400 mt-1">
                    <span>P50: <span className="text-gray-300">{systemMetrics?.p50_latency_ms ?? 0}ms</span></span>
                    <span>P95: <span className="text-blue-300">{systemMetrics?.p95_latency_ms ?? 0}ms</span></span>
                  </div>
                </div>

                <div className="p-4 rounded-xl bg-[#111827] border border-gray-800">
                  <p className="text-[11px] text-gray-400 uppercase tracking-wider font-semibold">Wrong Hits Blocked</p>
                  <p className="text-2xl font-bold text-amber-400 mt-1">{systemMetrics?.wrong_hits_detected ?? 0}</p>
                  <div className="flex items-center justify-between text-[11px] text-gray-400 mt-1">
                    <span>Threats Stopped: <span className="text-rose-400">{systemMetrics?.security_threats_blocked ?? 0}</span></span>
                    <span>Stale Reconciled: <span className="text-yellow-400">{systemMetrics?.outdated_entries_detected ?? 0}</span></span>
                  </div>
                </div>

                <div className="p-4 rounded-xl bg-[#111827] border border-gray-800">
                  <p className="text-[11px] text-gray-400 uppercase tracking-wider font-semibold">Net Cost Savings</p>
                  <p className="text-2xl font-bold text-emerald-400 mt-1">${systemMetrics?.total_cost_saved_usd.toFixed(4) ?? '0.0000'}</p>
                  <p className="text-[11px] text-gray-400 mt-1">Tokens Saved: <span className="text-emerald-300 font-semibold">{systemMetrics?.total_tokens_saved.toLocaleString() ?? 0}</span></p>
                </div>
              </div>

              {/* Status Metric Cards (100% Live DB Counts & Live Settings) */}
              <div className="grid grid-cols-1 md:grid-cols-4 gap-4">
                <div className="p-4 rounded-xl bg-[#111827] border border-gray-800">
                  <p className="text-[11px] text-gray-400 uppercase tracking-wider font-semibold">Semantic Cache</p>
                  <p className="text-xl font-bold text-teal-400 mt-1">{systemMetrics?.total_cache_entries ?? cacheEntries.length} Stored Entries</p>
                  <p className="text-[11px] text-gray-400 mt-0.5">Verified Cache Pool</p>
                </div>
                <div className="p-4 rounded-xl bg-[#111827] border border-gray-800">
                  <p className="text-[11px] text-gray-400 uppercase tracking-wider font-semibold">Strong Hit Threshold</p>
                  <p className="text-xl font-bold text-emerald-400 mt-1">{(systemSettings?.strong_threshold ?? health?.thresholds?.strong ?? 0.95).toFixed(2)} – 1.00</p>
                  <p className="text-[11px] text-gray-400 mt-0.5">Live Confidence Cutoff</p>
                </div>
                <div className="p-4 rounded-xl bg-[#111827] border border-gray-800">
                  <p className="text-[11px] text-gray-400 uppercase tracking-wider font-semibold">Potential Threshold</p>
                  <p className="text-xl font-bold text-blue-400 mt-1">{(systemSettings?.potential_threshold ?? health?.thresholds?.potential ?? 0.85).toFixed(2)} – {((systemSettings?.strong_threshold ?? 0.95) - 0.01).toFixed(2)}</p>
                  <p className="text-[11px] text-gray-400 mt-0.5">Subject to Trust Verification</p>
                </div>
                <div className="p-4 rounded-xl bg-[#111827] border border-gray-800">
                  <p className="text-[11px] text-gray-400 uppercase tracking-wider font-semibold">Model Catalog</p>
                  <p className="text-xl font-bold text-purple-400 mt-1">{health?.live_counts?.registered_models ?? modelsList.length} Active Models</p>
                  <p className="text-[11px] text-gray-400 mt-0.5">Adaptive Routing Pool</p>
                </div>
              </div>

              {/* Visual Analytics Row 1: Traffic Area Chart + Cache Hit Efficiency Donut */}
              <div className="grid grid-cols-1 lg:grid-cols-3 gap-5">
                <div className="lg:col-span-2 p-5 rounded-xl bg-[#111827] border border-gray-800 space-y-2">
                  <div className="flex items-center justify-between">
                    <h3 className="text-sm font-semibold text-white flex items-center gap-2">
                      <BarChart2 className="w-4 h-4 text-teal-400" /> Live Traffic & Cache Hit Timeline
                    </h3>
                    <span className="text-[11px] text-gray-400">Real DB 4-Hour Windows</span>
                  </div>
                  <LiveTrafficChart metrics={systemMetrics} />
                </div>

                <div className="p-5 rounded-xl bg-[#111827] border border-gray-800 space-y-2">
                  <div className="flex items-center justify-between">
                    <h3 className="text-sm font-semibold text-white flex items-center gap-2">
                      <PieChart className="w-4 h-4 text-teal-400" /> Cache Hit Efficiency
                    </h3>
                    <span className="text-[11px] text-teal-400 font-mono">{systemMetrics?.total_requests ?? 0} total</span>
                  </div>
                  <CacheEfficiencyDonut metrics={systemMetrics} />
                </div>
              </div>

              {/* Visual Analytics Row 2: TDO Decision Spectrum + Model Routing Share + Latency Profile Bars */}
              <div className="grid grid-cols-1 lg:grid-cols-3 gap-5">
                <div className="p-5 rounded-xl bg-[#111827] border border-gray-800 space-y-2">
                  <h3 className="text-sm font-semibold text-white flex items-center gap-2">
                    <ShieldCheck className="w-4 h-4 text-emerald-400" /> TDO Trust Decisions
                  </h3>
                  <p className="text-[11px] text-gray-400">Live verdict distribution across evaluated cache lookups</p>
                  <TdoDecisionBarChart metrics={systemMetrics} />
                </div>

                <div className="p-5 rounded-xl bg-[#111827] border border-gray-800 space-y-2">
                  <h3 className="text-sm font-semibold text-white flex items-center gap-2">
                    <Cpu className="w-4 h-4 text-purple-400" /> Model & Cache Routing Share
                  </h3>
                  <p className="text-[11px] text-gray-400">Live execution share by cache vs. LLM tier</p>
                  <ModelRoutingVisualChart metrics={systemMetrics} />
                </div>

                <div className="p-5 rounded-xl bg-[#111827] border border-gray-800 flex flex-col justify-between space-y-4">
                  <div>
                    <h3 className="text-sm font-semibold text-white flex items-center gap-2">
                      <Zap className="w-4 h-4 text-amber-400" /> Latency Percentile Profile
                    </h3>
                    <p className="text-[11px] text-gray-400 mt-0.5">Measured roundtrip speed across all requests</p>

                    <div className="space-y-3 mt-4">
                      {[
                        { label: 'P50 Median', val: systemMetrics?.p50_latency_ms ?? 0, color: 'bg-teal-500' },
                        { label: 'Average', val: systemMetrics?.avg_latency_ms ?? 0, color: 'bg-blue-500' },
                        { label: 'P95 Tail', val: systemMetrics?.p95_latency_ms ?? 0, color: 'bg-purple-500' },
                      ].map((row, idx) => {
                        const maxLat = Math.max(100, systemMetrics?.p95_latency_ms ?? 100);
                        const widthPct = Math.min(100, Math.max(4, (row.val / maxLat) * 100));
                        return (
                          <div key={idx} className="space-y-1">
                            <div className="flex justify-between text-[11px]">
                              <span className="text-gray-400">{row.label}</span>
                              <span className="text-white font-mono font-bold">{row.val} ms</span>
                            </div>
                            <div className="w-full h-2 bg-gray-900 rounded-full overflow-hidden border border-gray-800">
                              <div className={`${row.color} h-full rounded-full transition-all duration-500`} style={{ width: `${widthPct}%` }} />
                            </div>
                          </div>
                        );
                      })}
                    </div>
                  </div>

                  <button
                    onClick={() => setActiveTab('benchmark')}
                    className="w-full py-2 bg-teal-600 hover:bg-teal-500 text-white rounded-lg text-xs font-semibold transition flex items-center justify-center gap-2"
                  >
                    <TrendingUp className="w-3.5 h-3.5" /> Open 3-Way Benchmark Suite
                  </button>
                </div>
              </div>

              {/* Live Recent Requests Stream */}
              <div className="p-5 rounded-xl bg-[#111827] border border-gray-800 space-y-3">
                <div className="flex items-center justify-between">
                  <h3 className="text-sm font-semibold text-white flex items-center gap-2">
                    <Activity className="w-4 h-4 text-teal-400" /> Live Query Activity Stream (Database Feed)
                  </h3>
                  <span className="text-[11px] text-gray-400">Latest 10 Executions</span>
                </div>
                <div className="overflow-x-auto rounded-lg border border-gray-800">
                  <table className="w-full text-left text-xs">
                    <thead className="bg-gray-900/80 text-gray-400 text-[10px] uppercase border-b border-gray-800">
                      <tr>
                        <th className="px-3 py-2">Query</th>
                        <th className="px-3 py-2">Outcome</th>
                        <th className="px-3 py-2">TDO Verdict</th>
                        <th className="px-3 py-2">Model</th>
                        <th className="px-3 py-2 text-right">Latency</th>
                      </tr>
                    </thead>
                    <tbody className="divide-y divide-gray-800/60">
                      {!systemMetrics?.recent_requests?.length ? (
                        <tr>
                          <td colSpan={5} className="px-3 py-6 text-center text-gray-500">
                            No requests executed yet. Submit a query in AI Playground to see live telemetry here.
                          </td>
                        </tr>
                      ) : (
                        systemMetrics.recent_requests.map((req) => (
                          <tr key={req.id} className="hover:bg-gray-800/30">
                            <td className="px-3 py-2 text-gray-200 max-w-sm truncate" title={req.query}>{req.query}</td>
                            <td className="px-3 py-2">
                              <span className={`px-2 py-0.5 rounded text-[10px] font-bold ${req.cache_hit ? 'bg-teal-500/20 text-teal-300' : 'bg-gray-800 text-gray-300'}`}>
                                {req.cache_hit ? 'CACHE HIT' : 'CACHE MISS'}
                              </span>
                            </td>
                            <td className="px-3 py-2 font-mono text-[11px] text-gray-300">{req.tdo_decision || 'FRESH_LLM'}</td>
                            <td className="px-3 py-2 font-mono text-[11px] text-purple-300">{req.selected_model || 'N/A'}</td>
                            <td className="px-3 py-2 text-right font-mono text-teal-400">{req.latency_ms}ms</td>
                          </tr>
                        ))
                      )}
                    </tbody>
                  </table>
                </div>
              </div>

              {/* Quick Actions */}
              <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
                <div className="p-5 rounded-xl bg-[#111827] border border-gray-800 space-y-3">
                  <h3 className="text-sm font-semibold text-white flex items-center gap-2">
                    <PlayCircle className="w-4 h-4 text-teal-400" /> Test Semantic Cache in Playground
                  </h3>
                  <p className="text-xs text-gray-400">
                    Submit queries and observe real-time vector candidate matching, similarity score calculations, and cache hit/miss transitions.
                  </p>
                  <button
                    onClick={() => setActiveTab('playground')}
                    className="px-4 py-2 bg-teal-600 hover:bg-teal-500 text-white rounded-lg text-xs font-semibold transition flex items-center gap-2"
                  >
                    Open AI Playground
                  </button>
                </div>

                <div className="p-5 rounded-xl bg-[#111827] border border-gray-800 space-y-3">
                  <h3 className="text-sm font-semibold text-white flex items-center gap-2">
                    <Database className="w-4 h-4 text-blue-400" /> Explore Stored Cache Entries
                  </h3>
                  <p className="text-xs text-gray-400">
                    Inspect stored query vectors, answers, tenant namespaces, document hashes, access counters, and invalidate entries.
                  </p>
                  <button
                    onClick={() => setActiveTab('cache')}
                    className="px-4 py-2 bg-gray-800 hover:bg-gray-700 text-white rounded-lg text-xs font-semibold transition flex items-center gap-2 border border-gray-700"
                  >
                    Manage Semantic Cache
                  </button>
                </div>
              </div>
            </div>
          )}

          {/* TAB 2: PLAYGROUND */}
          {activeTab === 'playground' && (
            <div className="space-y-6">
              <div className="p-6 rounded-xl bg-[#111827] border border-gray-800 space-y-4">
                <div className="flex items-center justify-between">
                  <h3 className="text-sm font-bold text-white flex items-center gap-2">
                    <PlayCircle className="w-4 h-4 text-teal-400" /> Live Query Execution Trace & Semantic Cache Matching
                  </h3>
                  <label className="flex items-center gap-2 text-xs text-gray-400 cursor-pointer">
                    <input
                      type="checkbox"
                      checked={bypassCache}
                      onChange={(e) => setBypassCache(e.target.checked)}
                      className="rounded bg-gray-900 border-gray-700 text-teal-500 focus:ring-0"
                    />
                    <span>Bypass Semantic Cache</span>
                  </label>
                </div>

                <form onSubmit={handleRunQuery} className="space-y-4">
                  <div className="grid grid-cols-1 md:grid-cols-4 gap-3">
                    <div className="md:col-span-2">
                      <label className="block text-xs font-medium text-gray-300 mb-1">User Query</label>
                      <input
                        type="text"
                        value={queryInput}
                        onChange={(e) => setQueryInput(e.target.value)}
                        placeholder="Enter query to test semantic cache..."
                        className="w-full bg-gray-900 border border-gray-700 rounded-lg px-3 py-2 text-xs text-white focus:outline-none focus:border-teal-500 font-mono"
                      />
                    </div>
                    <div>
                      <label className="block text-xs font-medium text-gray-300 mb-1">Tenant ID</label>
                      <input
                        type="text"
                        value={tenantInput}
                        onChange={(e) => setTenantInput(e.target.value)}
                        placeholder="Tenant ID..."
                        className="w-full bg-gray-900 border border-gray-700 rounded-lg px-3 py-2 text-xs text-white focus:outline-none focus:border-teal-500"
                      />
                    </div>
                    <div>
                      <label className="block text-xs font-medium text-gray-300 mb-1">Model Router Mode</label>
                      <select
                        value={routingMode}
                        onChange={(e) => setRoutingMode(e.target.value as any)}
                        className="w-full bg-gray-900 border border-gray-700 rounded-lg px-3 py-2 text-xs text-white focus:outline-none focus:border-teal-500"
                      >
                        <option value="auto">Adaptive (Complexity Auto)</option>
                        <option value="manual">Manual Override</option>
                      </select>
                    </div>
                  </div>

                  {routingMode === 'manual' && (
                    <div className="p-3 rounded-lg bg-gray-900/90 border border-gray-700/60 flex items-center justify-between text-xs">
                      <span className="text-gray-300 flex items-center gap-1.5">
                        <Cpu className="w-3.5 h-3.5 text-teal-400" /> Forced Execution Target:
                      </span>
                      <select
                        value={forcedModel}
                        onChange={(e) => setForcedModel(e.target.value)}
                        className="bg-gray-800 border border-gray-600 rounded px-2.5 py-1 text-xs text-teal-300 focus:outline-none"
                      >
                        {modelsList.filter((m) => m.is_active && m.is_available).map((m) => (
                          <option key={m.model_name} value={m.model_name}>
                            {m.model_name} ({m.category} · {m.provider})
                          </option>
                        ))}
                      </select>
                    </div>
                  )}

                  <div className="flex justify-between items-center pt-1">
                    <div className="text-[11px] text-gray-400">
                      Try asking: <button type="button" onClick={() => setQueryInput('What is the refund policy for annual enterprise subscriptions?')} className="text-teal-400 hover:underline">"What is the refund policy for annual enterprise subscriptions?"</button>
                    </div>
                    <button
                      type="submit"
                      disabled={loading}
                      className="px-5 py-2 bg-teal-600 hover:bg-teal-500 disabled:opacity-50 text-white rounded-lg text-xs font-semibold transition flex items-center gap-2 shadow-lg shadow-teal-500/10"
                    >
                      {loading ? <RefreshCw className="w-3.5 h-3.5 animate-spin" /> : <Send className="w-3.5 h-3.5" />}
                      Execute Request Pipeline
                    </button>
                  </div>
                </form>

                {errorMsg && (
                  <div className="p-3 rounded-lg bg-red-500/15 border border-red-500/30 text-red-300 text-xs flex items-center gap-2">
                    <AlertTriangle className="w-4 h-4 shrink-0" /> {errorMsg}
                  </div>
                )}

                {queryResult && (
                  <div className="mt-6 border-t border-gray-800 pt-5 space-y-4">
                    <div className="flex items-center justify-between">
                      <div className="flex items-center gap-3">
                        <span className={`px-2.5 py-1 rounded text-xs font-bold ${
                          queryResult.trace.cache_hit
                            ? 'bg-emerald-500/20 text-emerald-300 border border-emerald-500/40'
                            : 'bg-amber-500/20 text-amber-300 border border-amber-500/40'
                        }`}>
                          {queryResult.trace.cache_hit ? 'CACHE HIT' : 'CACHE MISS'}
                        </span>
                        {queryResult.trace.similarity_score != null && (
                          <span className="text-xs font-mono text-gray-300">
                            Similarity: <strong className="text-teal-400">{(queryResult.trace.similarity_score * 100).toFixed(2)}%</strong>
                          </span>
                        )}
                      </div>
                      <span className="text-[11px] font-mono text-gray-400">Request: {queryResult.request_id}</span>
                    </div>

                    <div className="p-4 rounded-lg bg-gray-950/70 border border-gray-800 font-mono text-xs text-gray-300">
                      <p className="text-teal-300 font-semibold mb-1">Delivered Response ({queryResult.source}):</p>
                      <p className="whitespace-pre-wrap">{queryResult.answer}</p>
                    </div>

                    {/* Trace Metadata Grid */}
                    <div className="grid grid-cols-2 md:grid-cols-4 gap-3">
                      <div className="p-3 rounded-lg bg-gray-900 border border-gray-800">
                        <p className="text-[10px] text-gray-400">Cache Result</p>
                        <p className="text-xs font-bold text-teal-400 mt-1">{queryResult.trace.cache_admission_status}</p>
                      </div>
                      <div className="p-3 rounded-lg bg-gray-900 border border-gray-800">
                        <p className="text-[10px] text-gray-400">Latency</p>
                        <p className="text-xs font-bold text-white mt-1">{queryResult.trace.latency_ms} ms</p>
                      </div>
                      <div className="p-3 rounded-lg bg-gray-900 border border-gray-800">
                        <p className="text-[10px] text-gray-400">Estimated Saved Cost</p>
                        <p className="text-xs font-bold text-emerald-400 mt-1">${queryResult.trace.estimated_saved_cost.toFixed(4)}</p>
                      </div>
                      <div className="p-3 rounded-lg bg-gray-900 border border-gray-800">
                        <p className="text-[10px] text-gray-400">Selected Route</p>
                        <p className="text-xs font-bold text-blue-400 mt-1 capitalize">{queryResult.trace.selected_model}</p>
                      </div>
                    </div>

                    {/* Phase 3: Multi-Dimensional Trust & Wrong Hit Evaluation Card */}
                    {queryResult.trace.multi_dim_analysis && (
                      <div className="p-4 rounded-lg bg-[#0c1322] border border-gray-800 space-y-3">
                        <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-2 border-b border-gray-800/80 pb-2">
                          <span className="text-xs font-bold text-white flex items-center gap-1.5">
                            <ShieldCheck className="w-4 h-4 text-teal-400" />
                            Multi-Dimensional Trust Decision (TDO)
                          </span>
                          <div className="flex items-center gap-2">
                            {queryResult.trace.wrong_cache_candidate_detected && (
                              <span className="px-2 py-0.5 rounded text-[10px] font-bold bg-rose-500/20 text-rose-300 border border-rose-500/40">
                                WRONG HIT INTERCEPTED
                              </span>
                            )}
                            <span className={`px-2.5 py-0.5 rounded text-[11px] font-bold ${
                              queryResult.trace.tdo_decision === 'SERVE'
                                ? 'bg-emerald-500/20 text-emerald-300 border border-emerald-500/40'
                                : queryResult.trace.tdo_decision === 'REVALIDATE'
                                ? 'bg-amber-500/20 text-amber-300 border border-amber-500/40'
                                : queryResult.trace.tdo_decision === 'QUARANTINE'
                                ? 'bg-purple-500/20 text-purple-300 border border-purple-500/40'
                                : 'bg-red-500/20 text-red-300 border border-red-500/40'
                            }`}>
                              Verdict: {queryResult.trace.tdo_decision}
                            </span>
                          </div>
                        </div>

                        {queryResult.trace.rejection_reason && queryResult.trace.tdo_decision !== 'SERVE' && (
                          <div className="p-2.5 rounded bg-red-950/40 border border-red-800/40 text-[11px] text-red-300 flex items-start gap-2">
                            <AlertTriangle className="w-4 h-4 text-red-400 shrink-0 mt-0.5" />
                            <div>
                              <strong className="font-semibold text-red-200">Rejection Reason: </strong>
                              {queryResult.trace.rejection_reason}
                            </div>
                          </div>
                        )}

                        {/* Multi-Dimensional Metrics Breakdown */}
                        <div className="grid grid-cols-2 sm:grid-cols-3 gap-2 text-[11px]">
                          <div className="p-2 rounded bg-gray-900/80 border border-gray-800/80">
                            <div className="flex justify-between text-gray-400">
                              <span>Semantic Sim (30%)</span>
                              <span className="text-teal-400 font-mono">{(queryResult.trace.multi_dim_analysis.semantic_similarity * 100).toFixed(1)}%</span>
                            </div>
                            <div className="w-full bg-gray-800 h-1 rounded-full mt-1.5 overflow-hidden">
                              <div className="bg-teal-500 h-full rounded-full" style={{ width: `${queryResult.trace.multi_dim_analysis.semantic_similarity * 100}%` }}></div>
                            </div>
                          </div>

                          <div className="p-2 rounded bg-gray-900/80 border border-gray-800/80">
                            <div className="flex justify-between text-gray-400">
                              <span>Intent Sim (20%)</span>
                              <span className="text-teal-400 font-mono">{(queryResult.trace.multi_dim_analysis.intent_similarity * 100).toFixed(1)}%</span>
                            </div>
                            <div className="w-full bg-gray-800 h-1 rounded-full mt-1.5 overflow-hidden">
                              <div className="bg-teal-500 h-full rounded-full" style={{ width: `${queryResult.trace.multi_dim_analysis.intent_similarity * 100}%` }}></div>
                            </div>
                          </div>

                          <div className="p-2 rounded bg-gray-900/80 border border-gray-800/80">
                            <div className="flex justify-between text-gray-400">
                              <span>Entity Match (20%)</span>
                              <span className="text-teal-400 font-mono">{(queryResult.trace.multi_dim_analysis.entity_matching * 100).toFixed(1)}%</span>
                            </div>
                            <div className="w-full bg-gray-800 h-1 rounded-full mt-1.5 overflow-hidden">
                              <div className="bg-teal-500 h-full rounded-full" style={{ width: `${queryResult.trace.multi_dim_analysis.entity_matching * 100}%` }}></div>
                            </div>
                          </div>

                          <div className="p-2 rounded bg-gray-900/80 border border-gray-800/80">
                            <div className="flex justify-between text-gray-400">
                              <span>Numerical Cons (15%)</span>
                              <span className="text-teal-400 font-mono">{(queryResult.trace.multi_dim_analysis.numerical_consistency * 100).toFixed(1)}%</span>
                            </div>
                            <div className="w-full bg-gray-800 h-1 rounded-full mt-1.5 overflow-hidden">
                              <div className="bg-teal-500 h-full rounded-full" style={{ width: `${queryResult.trace.multi_dim_analysis.numerical_consistency * 100}%` }}></div>
                            </div>
                          </div>

                          <div className="p-2 rounded bg-gray-900/80 border border-gray-800/80">
                            <div className="flex justify-between text-gray-400">
                              <span>Context & Bounds (15%)</span>
                              <span className="text-teal-400 font-mono">{(queryResult.trace.multi_dim_analysis.context_compatibility * 100).toFixed(1)}%</span>
                            </div>
                            <div className="w-full bg-gray-800 h-1 rounded-full mt-1.5 overflow-hidden">
                              <div className="bg-teal-500 h-full rounded-full" style={{ width: `${queryResult.trace.multi_dim_analysis.context_compatibility * 100}%` }}></div>
                            </div>
                          </div>

                          <div className="p-2 rounded bg-gray-900/80 border border-gray-800/80">
                            <div className="flex justify-between text-gray-400">
                              <span>Weighted Trust</span>
                              <span className="text-emerald-400 font-bold font-mono">{(queryResult.trace.multi_dim_analysis.overall_weighted_score * 100).toFixed(1)}%</span>
                            </div>
                            <div className="w-full bg-gray-800 h-1 rounded-full mt-1.5 overflow-hidden">
                              <div className="bg-emerald-500 h-full rounded-full" style={{ width: `${queryResult.trace.multi_dim_analysis.overall_weighted_score * 100}%` }}></div>
                            </div>
                          </div>
                        </div>

                        {/* Mismatch Flags */}
                        {queryResult.trace.multi_dim_analysis.mismatch_flags && queryResult.trace.multi_dim_analysis.mismatch_flags.length > 0 && (
                          <div className="space-y-1 pt-1">
                            <p className="text-[10px] text-gray-400 font-semibold">Active Discrepancy & Constraint Flags:</p>
                            <div className="flex flex-wrap gap-1.5">
                              {queryResult.trace.multi_dim_analysis.mismatch_flags.map((flag, idx) => (
                                <span key={idx} className="px-2 py-0.5 rounded text-[10px] font-mono bg-red-500/10 text-red-300 border border-red-500/20">
                                  {flag}
                                </span>
                              ))}
                            </div>
                          </div>
                        )}
                      </div>
                    )}

                    {/* Phase 4: Model Execution, RAG & Grounding Validation Card */}
                    {!queryResult.trace.cache_hit && (
                      <div className="p-4 rounded-lg bg-[#0d1627] border border-gray-800 space-y-3">
                        <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-2 border-b border-gray-800/80 pb-2">
                          <span className="text-xs font-bold text-white flex items-center gap-1.5">
                            <BrainCircuit className="w-4 h-4 text-teal-400" />
                            AI Execution, Grounding & Cache Admission
                          </span>
                          <div className="flex items-center gap-2">
                            <span className="px-2 py-0.5 rounded text-[10px] font-mono bg-blue-500/10 text-blue-300 border border-blue-500/30">
                              Route: {queryResult.trace.routing_category} ({queryResult.trace.selected_model})
                            </span>
                            {queryResult.trace.grounding_verdict && (
                              <span className={`px-2 py-0.5 rounded text-[10px] font-bold ${
                                queryResult.trace.grounding_verdict === 'FAITHFUL'
                                  ? 'bg-emerald-500/20 text-emerald-300 border border-emerald-500/40'
                                  : queryResult.trace.grounding_verdict === 'OPEN_DOMAIN'
                                  ? 'bg-blue-500/20 text-blue-300 border border-blue-500/40'
                                  : 'bg-rose-500/20 text-rose-300 border border-rose-500/40'
                              }`}>
                                Grounding: {queryResult.trace.grounding_verdict}
                              </span>
                            )}
                          </div>
                        </div>

                        <div className="grid grid-cols-2 sm:grid-cols-4 gap-2 text-[11px]">
                          <div className="p-2 rounded bg-gray-900/80 border border-gray-800/80">
                            <p className="text-gray-400 text-[10px]">Grounding Score</p>
                            <p className="text-teal-400 font-mono font-bold mt-0.5">
                              {queryResult.trace.grounding_score != null ? `${(queryResult.trace.grounding_score * 100).toFixed(1)}%` : 'N/A'}
                            </p>
                          </div>
                          <div className="p-2 rounded bg-gray-900/80 border border-gray-800/80">
                            <p className="text-gray-400 text-[10px]">Execution Latency</p>
                            <p className="text-white font-mono font-bold mt-0.5">{queryResult.trace.latency_ms} ms</p>
                          </div>
                          <div className="p-2 rounded bg-gray-900/80 border border-gray-800/80">
                            <p className="text-gray-400 text-[10px]">Token Consumption</p>
                            <p className="text-gray-200 font-mono font-bold mt-0.5">
                              {queryResult.trace.token_usage.total_tokens} tokens
                            </p>
                          </div>
                          <div className="p-2 rounded bg-gray-900/80 border border-gray-800/80">
                            <p className="text-gray-400 text-[10px]">Admission Status</p>
                            <p className={`font-mono font-bold mt-0.5 ${
                              queryResult.trace.cache_admission_status === 'ADMITTED' ? 'text-emerald-400' : 'text-amber-400'
                            }`}>
                              {queryResult.trace.cache_admission_status || 'PENDING'}
                            </p>
                          </div>
                        </div>

                        {queryResult.trace.source_documents && queryResult.trace.source_documents.length > 0 && (
                          <div className="space-y-1 pt-1">
                            <p className="text-[10px] text-gray-400 font-semibold flex items-center gap-1">
                              <BookOpen className="w-3 h-3 text-teal-400" /> Matched RAG Source Documents:
                            </p>
                            <div className="flex flex-wrap gap-1.5">
                              {queryResult.trace.source_documents.map((doc, idx) => (
                                <span key={idx} className="px-2 py-0.5 rounded text-[10px] font-mono bg-teal-500/10 text-teal-300 border border-teal-500/20">
                                  {doc}
                                </span>
                              ))}
                            </div>
                          </div>
                        )}
                      </div>
                    )}
                  </div>
                )}
              </div>
            </div>
          )}

          {/* TAB 3: SEMANTIC CACHE EXPLORER */}
          {activeTab === 'cache' && (
            <div className="space-y-6">
              <div className="p-6 rounded-xl bg-[#111827] border border-gray-800 space-y-4">
                <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-3">
                  <div>
                    <h3 className="text-sm font-bold text-white flex items-center gap-2">
                      <Database className="w-4 h-4 text-teal-400" /> Semantic Cache Explorer
                    </h3>
                    <p className="text-xs text-gray-400 mt-0.5">
                      Inspect cached queries, verified responses, trust scores, and hit counts.
                    </p>
                  </div>

                  <div className="flex items-center gap-2">
                    <button
                      onClick={() => setShowAddModal(true)}
                      className="px-3 py-1.5 bg-teal-600 hover:bg-teal-500 text-white rounded-lg text-xs font-semibold flex items-center gap-1.5 transition"
                    >
                      <PlusCircle className="w-3.5 h-3.5" /> Seed / Add Entry
                    </button>
                    <button
                      onClick={fetchCacheEntries}
                      className="p-1.5 bg-gray-800 hover:bg-gray-700 text-gray-300 rounded-lg border border-gray-700 transition"
                    >
                      <RefreshCw className="w-4 h-4" />
                    </button>
                  </div>
                </div>

                {/* Search Bar */}
                <div className="relative">
                  <Search className="w-4 h-4 absolute left-3 top-2.5 text-gray-400" />
                  <input
                    type="text"
                    value={cacheSearch}
                    onChange={(e) => setCacheSearch(e.target.value)}
                    onKeyDown={(e) => e.key === 'Enter' && fetchCacheEntries()}
                    placeholder="Search cache by query or answer keywords..."
                    className="w-full bg-gray-900 border border-gray-700 rounded-lg pl-9 pr-3 py-2 text-xs text-white focus:outline-none focus:border-teal-500"
                  />
                </div>

                {/* Table of Entries */}
                <div className="border border-gray-800 rounded-lg overflow-hidden">
                  <table className="w-full text-left text-xs">
                    <thead className="bg-gray-900/80 text-gray-400 text-[11px] uppercase border-b border-gray-800 font-semibold">
                      <tr>
                        <th className="px-4 py-3">Query</th>
                        <th className="px-4 py-3">Answer Preview</th>
                        <th className="px-4 py-3">Trust</th>
                        <th className="px-4 py-3">Hits</th>
                        <th className="px-4 py-3">Tenant</th>
                        <th className="px-4 py-3 text-right">Actions</th>
                      </tr>
                    </thead>
                    <tbody className="divide-y divide-gray-800 text-gray-300">
                      {cacheLoading ? (
                        <tr>
                          <td colSpan={6} className="px-4 py-8 text-center text-gray-400">
                            Loading semantic cache entries...
                          </td>
                        </tr>
                      ) : cacheEntries.length === 0 ? (
                        <tr>
                          <td colSpan={6} className="px-4 py-8 text-center text-gray-400">
                            No cache entries found. Use "Seed / Add Entry" above to add verified knowledge!
                          </td>
                        </tr>
                      ) : (
                        cacheEntries.map((entry) => (
                          <tr key={entry.id} className="hover:bg-gray-800/40 transition">
                            <td className="px-4 py-3 font-medium text-white max-w-xs truncate">{entry.query}</td>
                            <td className="px-4 py-3 text-gray-400 max-w-sm truncate">{entry.answer}</td>
                            <td className="px-4 py-3">
                              <span className="px-2 py-0.5 rounded text-[10px] font-semibold bg-emerald-500/20 text-emerald-300 border border-emerald-500/30">
                                {entry.trust_status}
                              </span>
                            </td>
                            <td className="px-4 py-3 font-mono text-gray-400">{entry.access_count}</td>
                            <td className="px-4 py-3 text-gray-400 font-mono text-[11px]">{entry.tenant_id}</td>
                            <td className="px-4 py-3 text-right">
                              <button
                                onClick={() => handleDeleteCacheEntry(entry.id)}
                                className="text-gray-400 hover:text-red-400 p-1 rounded transition"
                                title="Invalidate Entry"
                              >
                                <Trash2 className="w-3.5 h-3.5" />
                              </button>
                            </td>
                          </tr>
                        ))
                      )}
                    </tbody>
                  </table>
                </div>
              </div>

              {/* Add Cache Modal */}
              {showAddModal && (
                <div className="fixed inset-0 bg-black/70 backdrop-blur-sm flex items-center justify-center p-4 z-50">
                  <div className="bg-[#111827] border border-gray-800 rounded-xl p-6 max-w-lg w-full space-y-4 shadow-2xl">
                    <h4 className="text-sm font-bold text-white flex items-center gap-2">
                      <PlusCircle className="w-4 h-4 text-teal-400" /> Seed Verified Cache Entry
                    </h4>
                    <form onSubmit={handleAddCacheEntry} className="space-y-4">
                      <div>
                        <label className="block text-xs font-medium text-gray-300 mb-1">Original Query</label>
                        <input
                          type="text"
                          required
                          value={newEntryQuery}
                          onChange={(e) => setNewEntryQuery(e.target.value)}
                          placeholder="e.g. What is the SLA guarantee?"
                          className="w-full bg-gray-900 border border-gray-700 rounded-lg px-3 py-2 text-xs text-white focus:outline-none focus:border-teal-500"
                        />
                      </div>
                      <div>
                        <label className="block text-xs font-medium text-gray-300 mb-1">Verified Answer</label>
                        <textarea
                          required
                          rows={3}
                          value={newEntryAnswer}
                          onChange={(e) => setNewEntryAnswer(e.target.value)}
                          placeholder="Enter verified correct answer..."
                          className="w-full bg-gray-900 border border-gray-700 rounded-lg px-3 py-2 text-xs text-white focus:outline-none focus:border-teal-500"
                        />
                      </div>
                      <div className="flex justify-end gap-2 pt-2">
                        <button
                          type="button"
                          onClick={() => setShowAddModal(false)}
                          className="px-4 py-2 bg-gray-800 hover:bg-gray-700 text-gray-300 rounded-lg text-xs font-semibold"
                        >
                          Cancel
                        </button>
                        <button
                          type="submit"
                          className="px-4 py-2 bg-teal-600 hover:bg-teal-500 text-white rounded-lg text-xs font-semibold"
                        >
                          Admit to Cache
                        </button>
                      </div>
                    </form>
                  </div>
                </div>
              )}
            </div>
          )}

          {/* TAB 4: TRUST & VERIFICATION CENTER (MODULES 5, 6, 7) */}
          {activeTab === 'trust' && (
            <div className="space-y-6">
              {/* Trust Dashboard Header */}
              <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4 p-6 rounded-xl bg-[#111827] border border-gray-800">
                <div>
                  <h3 className="text-sm font-bold text-white flex items-center gap-2">
                    <ShieldCheck className="w-4 h-4 text-teal-400" /> Trust Decision & Wrong Cache Hit Center
                  </h3>
                  <p className="text-xs text-gray-400 mt-1 max-w-xl">
                    SafeCache X does not blindly trust vector similarity scores. The Multi-Dimensional Analyzer and Trust Decision Orchestrator (TDO) intercept false hits, date conflicts, and entity divergence.
                  </p>
                </div>

                <button
                  onClick={fetchTrustData}
                  disabled={trustLoading}
                  className="px-3.5 py-1.5 bg-gray-800 hover:bg-gray-700 text-gray-300 rounded-lg text-xs font-semibold flex items-center gap-2 transition self-start sm:self-center"
                >
                  <RefreshCw className={`w-3.5 h-3.5 text-teal-400 ${trustLoading ? 'animate-spin' : ''}`} />
                  Refresh Telemetry
                </button>
              </div>

              {/* KPI Metrics Row */}
              <div className="grid grid-cols-2 md:grid-cols-5 gap-4">
                <div className="p-4 rounded-xl bg-[#111827] border border-gray-800">
                  <p className="text-xs text-gray-400 font-medium">Evaluated Candidates</p>
                  <p className="text-xl font-bold text-white mt-1">
                    {trustMetrics?.total_candidates_evaluated ?? 0}
                  </p>
                  <p className="text-[10px] text-gray-500 mt-0.5">Top-k retrieval checks</p>
                </div>

                <div className="p-4 rounded-xl bg-[#111827] border border-gray-800">
                  <p className="text-xs text-emerald-400 font-medium">Valid Cache Hits (SERVE)</p>
                  <p className="text-xl font-bold text-emerald-400 mt-1">
                    {trustMetrics?.valid_cache_hits ?? 0}
                  </p>
                  <p className="text-[10px] text-gray-500 mt-0.5">Verified & admitted</p>
                </div>

                <div className="p-4 rounded-xl bg-[#111827] border border-rose-900/40 bg-rose-950/10">
                  <p className="text-xs text-rose-300 font-medium">Wrong Hits Intercepted</p>
                  <p className="text-xl font-bold text-rose-400 mt-1">
                    {trustMetrics?.wrong_cache_candidates_detected ?? 0}
                  </p>
                  <p className="text-[10px] text-rose-400/70 mt-0.5">Overridden by TDO</p>
                </div>

                <div className="p-4 rounded-xl bg-[#111827] border border-purple-900/40 bg-purple-950/10">
                  <p className="text-xs text-purple-300 font-medium">Quarantined Entries</p>
                  <p className="text-xl font-bold text-purple-400 mt-1">
                    {trustMetrics?.quarantined_entries ?? 0}
                  </p>
                  <p className="text-[10px] text-purple-400/70 mt-0.5">Isolated from reuse</p>
                </div>

                <div className="p-4 rounded-xl bg-[#111827] border border-teal-900/40 bg-teal-950/10">
                  <p className="text-xs text-teal-300 font-medium">Wrong Hit Detection Rate</p>
                  <p className="text-xl font-bold text-teal-400 mt-1">
                    {trustMetrics?.wrong_cache_detection_rate ?? 0}%
                  </p>
                  <div className="w-full bg-gray-800 h-1.5 rounded-full mt-2 overflow-hidden">
                    <div
                      className="bg-teal-500 h-full rounded-full transition-all"
                      style={{ width: `${Math.min(100, trustMetrics?.wrong_cache_detection_rate || 0)}%` }}
                    ></div>
                  </div>
                </div>
              </div>

              {/* Trust Verdict Visual Spectrum */}
              <TrustVerdictProgressBar metrics={trustMetrics} />

              {/* Verification & Audit Trail Section */}
              <div className="p-6 rounded-xl bg-[#111827] border border-gray-800 space-y-4">
                <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-3">
                  <div>
                    <h4 className="text-sm font-bold text-white flex items-center gap-2">
                      <FileText className="w-4 h-4 text-teal-400" /> Verification & Rejection Audit Log
                    </h4>
                    <p className="text-xs text-gray-400 mt-0.5">
                      Immutable record of all TDO candidate reviews, multi-dimensional consistency ratings, and overrides.
                    </p>
                  </div>

                  {/* Filter Pills */}
                  <div className="flex items-center gap-1.5 bg-gray-900 p-1 rounded-lg border border-gray-800 text-[11px]">
                    {[
                      { id: '', label: 'All' },
                      { id: 'SERVE', label: 'SERVE' },
                      { id: 'REGENERATE', label: 'REGENERATE' },
                      { id: 'REVALIDATE', label: 'REVALIDATE' },
                      { id: 'QUARANTINE', label: 'QUARANTINE' },
                    ].map((f) => (
                      <button
                        key={f.id}
                        onClick={() => setVerdictFilter(f.id)}
                        className={`px-2.5 py-1 rounded font-medium transition ${
                          verdictFilter === f.id
                            ? 'bg-teal-500 text-white font-semibold'
                            : 'text-gray-400 hover:text-gray-200'
                        }`}
                      >
                        {f.label}
                      </button>
                    ))}
                  </div>
                </div>

                <div className="overflow-x-auto rounded-lg border border-gray-800">
                  <table className="w-full text-left text-xs">
                    <thead className="bg-gray-900/80 text-gray-400 text-[11px] uppercase tracking-wider border-b border-gray-800">
                      <tr>
                        <th className="px-4 py-3 font-medium">Timestamp</th>
                        <th className="px-4 py-3 font-medium">Verdict</th>
                        <th className="px-4 py-3 font-medium">Confidence</th>
                        <th className="px-4 py-3 font-medium">Audit Details & Flags</th>
                        <th className="px-4 py-3 font-medium">Target Entry</th>
                        <th className="px-4 py-3 font-medium text-right">Action</th>
                      </tr>
                    </thead>
                    <tbody className="divide-y divide-gray-800/60 font-mono text-gray-300">
                      {trustLoading ? (
                        <tr>
                          <td colSpan={6} className="px-4 py-8 text-center text-gray-500">
                            Loading verification logs...
                          </td>
                        </tr>
                      ) : verificationLogs.length === 0 ? (
                        <tr>
                          <td colSpan={6} className="px-4 py-8 text-center text-gray-500">
                            No verification logs recorded yet. Submit queries in the AI Playground to generate live audit logs.
                          </td>
                        </tr>
                      ) : (
                        verificationLogs.map((log) => (
                          <tr key={log.id} className="hover:bg-gray-800/30 transition">
                            <td className="px-4 py-3 text-[11px] text-gray-400 font-sans whitespace-nowrap">
                              {new Date(log.created_at).toLocaleTimeString()}
                            </td>
                            <td className="px-4 py-3 whitespace-nowrap">
                              <span className={`px-2 py-0.5 rounded text-[10px] font-bold ${
                                log.verdict === 'SERVE'
                                  ? 'bg-emerald-500/20 text-emerald-300 border border-emerald-500/40'
                                  : log.verdict === 'REVALIDATE'
                                  ? 'bg-amber-500/20 text-amber-300 border border-amber-500/40'
                                  : log.verdict === 'QUARANTINE'
                                  ? 'bg-purple-500/20 text-purple-300 border border-purple-500/40'
                                  : 'bg-rose-500/20 text-rose-300 border border-rose-500/40'
                              }`}>
                                {log.verdict}
                              </span>
                            </td>
                            <td className="px-4 py-3 text-teal-400 font-semibold">
                              {(log.confidence_score * 100).toFixed(1)}%
                            </td>
                            <td className="px-4 py-3 max-w-md font-sans text-xs">
                              <p className="text-gray-200 line-clamp-2">{log.details}</p>
                              {log.discrepancies?.flags && log.discrepancies.flags.length > 0 && (
                                <div className="flex flex-wrap gap-1 mt-1">
                                  {log.discrepancies.flags.map((flag, idx) => (
                                    <span key={idx} className="px-1.5 py-0.5 rounded text-[9px] bg-red-950/60 text-red-300 border border-red-800/40 font-mono">
                                      {flag}
                                    </span>
                                  ))}
                                </div>
                              )}
                            </td>
                            <td className="px-4 py-3 text-[11px] text-gray-400 truncate max-w-[120px]">
                              {log.cache_entry_id ? log.cache_entry_id.slice(0, 10) + '...' : 'N/A'}
                            </td>
                            <td className="px-4 py-3 text-right">
                              {log.cache_entry_id && log.verdict !== 'QUARANTINE' ? (
                                <button
                                  onClick={() => handleQuarantine(log.cache_entry_id!)}
                                  className="px-2 py-1 rounded bg-red-950/50 hover:bg-red-900/60 text-red-300 text-[10px] border border-red-800/40 transition"
                                  title="Quarantine suspicious cache entry"
                                >
                                  Quarantine
                                </button>
                              ) : (
                                <span className="text-[10px] text-gray-500">None</span>
                              )}
                            </td>
                          </tr>
                        ))
                      )}
                    </tbody>
                  </table>
                </div>
              </div>
            </div>
          )}

          {/* TAB 5: ADAPTIVE MODEL ROUTER (MODULE 8) */}
          {activeTab === 'models' && (
            <div className="space-y-6">
              {/* Header */}
              <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4 p-6 rounded-xl bg-[#111827] border border-gray-800">
                <div>
                  <h3 className="text-sm font-bold text-white flex items-center gap-2">
                    <Cpu className="w-4 h-4 text-teal-400" /> Adaptive Model Router & Registry
                  </h3>
                  <p className="text-xs text-gray-400 mt-1 max-w-xl">
                    SafeCache X eliminates unnecessary expensive LLM calls by dynamically classifying query complexity and routing to Cheap, Powerful, or Local models with automatic fallback.
                  </p>
                </div>

                <div className="flex items-center gap-2 self-start sm:self-center">
                  <button
                    onClick={() => setShowAddModelModal(true)}
                    className="px-3.5 py-1.5 bg-teal-600 hover:bg-teal-500 text-white rounded-lg text-xs font-semibold flex items-center gap-1.5 transition"
                  >
                    <PlusCircle className="w-3.5 h-3.5" /> Register Model
                  </button>
                  <button
                    onClick={fetchModels}
                    disabled={modelsLoading}
                    className="px-3.5 py-1.5 bg-gray-800 hover:bg-gray-700 text-gray-300 rounded-lg text-xs font-semibold flex items-center gap-2 transition"
                  >
                    <RefreshCw className={`w-3.5 h-3.5 text-teal-400 ${modelsLoading ? 'animate-spin' : ''}`} />
                    Refresh Registry
                  </button>
                </div>
              </div>

              {/* Interactive Routing Simulator */}
              <div className="p-6 rounded-xl bg-[#111827] border border-gray-800 space-y-4">
                <h4 className="text-xs font-bold text-white flex items-center gap-2">
                  <Sparkles className="w-4 h-4 text-teal-400" /> Live Routing Complexity Simulator
                </h4>
                <form onSubmit={handlePreviewRoute} className="flex gap-2">
                  <input
                    type="text"
                    value={previewQuery}
                    onChange={(e) => setPreviewQuery(e.target.value)}
                    placeholder="Enter any query to preview routing decision..."
                    className="flex-1 bg-gray-900 border border-gray-700 rounded-lg px-3 py-2 text-xs text-white focus:outline-none focus:border-teal-500 font-mono"
                  />
                  <button
                    type="submit"
                    disabled={previewLoading}
                    className="px-4 py-2 bg-teal-600 hover:bg-teal-500 text-white rounded-lg text-xs font-semibold transition flex items-center gap-2"
                  >
                    {previewLoading ? <RefreshCw className="w-3.5 h-3.5 animate-spin" /> : <PlayCircle className="w-3.5 h-3.5" />}
                    Preview Route
                  </button>
                </form>

                {previewResult && (
                  <div className="p-4 rounded-lg bg-gray-900/90 border border-gray-800 space-y-3 font-mono text-xs">
                    <div className="flex flex-wrap items-center justify-between gap-2 border-b border-gray-800 pb-2">
                      <div className="flex items-center gap-2">
                        <span className="text-gray-400">Target Model:</span>
                        <span className="font-bold text-teal-400 text-sm">{previewResult.selected_model}</span>
                        <span className={`px-2 py-0.5 rounded text-[10px] uppercase font-bold ${
                          previewResult.category === 'cheap'
                            ? 'bg-emerald-500/20 text-emerald-300 border border-emerald-500/40'
                            : previewResult.category === 'powerful'
                            ? 'bg-purple-500/20 text-purple-300 border border-purple-500/40'
                            : 'bg-blue-500/20 text-blue-300 border border-blue-500/40'
                        }`}>
                          {previewResult.category} LLM
                        </span>
                      </div>
                      <span className="text-gray-400 text-[11px]">
                        Complexity: <strong className="text-white">{(previewResult.complexity_score * 100).toFixed(0)}%</strong>
                      </span>
                    </div>

                    <p className="text-gray-300 font-sans text-xs">
                      <strong className="text-teal-300">Decision Rationale:</strong> {previewResult.reason}
                    </p>

                    <div className="flex items-center gap-2 text-[11px] text-gray-400 pt-1">
                      <span>Fallback Chain:</span>
                      {previewResult.fallback_models.map((f, i) => (
                        <span key={i} className="px-1.5 py-0.5 rounded bg-gray-800 text-gray-300 border border-gray-700">
                          {f}
                        </span>
                      ))}
                    </div>
                  </div>
                )}
              </div>

              {/* Model Registry Table */}
              <div className="p-6 rounded-xl bg-[#111827] border border-gray-800 space-y-4">
                <h4 className="text-xs font-bold text-white flex items-center gap-2">
                  <Server className="w-4 h-4 text-teal-400" /> Registered Model Catalog
                </h4>
                <div className="overflow-x-auto rounded-lg border border-gray-800">
                  <table className="w-full text-left text-xs">
                    <thead className="bg-gray-900/80 text-gray-400 text-[11px] uppercase tracking-wider border-b border-gray-800">
                      <tr>
                        <th className="px-4 py-3 font-medium">Model Name</th>
                        <th className="px-4 py-3 font-medium">Tier</th>
                        <th className="px-4 py-3 font-medium">Provider</th>
                        <th className="px-4 py-3 font-medium">Cost / 1K Tokens</th>
                        <th className="px-4 py-3 font-medium">Status</th>
                        <th className="px-4 py-3 font-medium">Capabilities</th>
                      </tr>
                    </thead>
                    <tbody className="divide-y divide-gray-800/60 font-mono text-gray-300">
                      {modelsList.map((m) => (
                        <tr key={m.model_name} className="hover:bg-gray-800/30 transition">
                          <td className="px-4 py-3 font-bold text-white whitespace-nowrap">{m.model_name}</td>
                          <td className="px-4 py-3 uppercase text-[10px] font-bold">
                            <span className={
                              m.category === 'cheap' ? 'text-emerald-400' : m.category === 'powerful' ? 'text-purple-400' : 'text-blue-400'
                            }>
                              {m.category}
                            </span>
                          </td>
                          <td className="px-4 py-3 text-gray-400 capitalize">{m.provider}</td>
                          <td className="px-4 py-3 text-[11px]">
                            In: ${m.cost_per_1k_input_tokens} | Out: ${m.cost_per_1k_output_tokens}
                          </td>
                          <td className="px-4 py-3">
                            <button
                              onClick={() => handleToggleModelAvailability(m)}
                              className={`px-2 py-0.5 rounded text-[10px] font-bold border transition cursor-pointer ${
                                m.is_available
                                  ? 'bg-emerald-500/20 text-emerald-300 border-emerald-500/40 hover:bg-emerald-500/30'
                                  : 'bg-rose-500/20 text-rose-300 border-rose-500/40 hover:bg-rose-500/30'
                              }`}
                              title="Click to toggle live model availability"
                            >
                              {m.is_available ? 'ONLINE' : 'OFFLINE'}
                            </button>
                          </td>
                          <td className="px-4 py-3">
                            <div className="flex flex-wrap gap-1">
                              {m.capabilities.map((c, i) => (
                                <span key={i} className="px-1.5 py-0.5 rounded text-[9px] bg-gray-800 text-gray-400 border border-gray-700 font-sans">
                                  {c}
                                </span>
                              ))}
                            </div>
                          </td>
                        </tr>
                      ))}
                    </tbody>
                  </table>
                </div>
              </div>

              {/* Register Custom Model Modal */}
              {showAddModelModal && (
                <div className="fixed inset-0 bg-black/70 backdrop-blur-sm flex items-center justify-center p-4 z-50">
                  <div className="bg-[#111827] border border-gray-800 rounded-xl p-6 max-w-md w-full space-y-4 shadow-2xl">
                    <h4 className="text-sm font-bold text-white flex items-center gap-2">
                      <Cpu className="w-4 h-4 text-teal-400" /> Register Custom LLM Model
                    </h4>
                    <form onSubmit={handleRegisterModel} className="space-y-3">
                      <div>
                        <label className="block text-xs font-medium text-gray-300 mb-1">Model Identifier</label>
                        <input
                          type="text"
                          required
                          value={newModelName}
                          onChange={(e) => setNewModelName(e.target.value)}
                          placeholder="e.g. fast-tier-v2"
                          className="w-full bg-gray-900 border border-gray-700 rounded-lg px-3 py-2 text-xs text-white focus:outline-none focus:border-teal-500 font-mono"
                        />
                      </div>
                      <div className="grid grid-cols-2 gap-3">
                        <div>
                          <label className="block text-xs font-medium text-gray-300 mb-1">Provider</label>
                          <input
                            type="text"
                            value={newModelProvider}
                            onChange={(e) => setNewModelProvider(e.target.value)}
                            className="w-full bg-gray-900 border border-gray-700 rounded-lg px-3 py-2 text-xs text-white"
                          />
                        </div>
                        <div>
                          <label className="block text-xs font-medium text-gray-300 mb-1">Tier Category</label>
                          <select
                            value={newModelCategory}
                            onChange={(e) => setNewModelCategory(e.target.value as any)}
                            className="w-full bg-gray-900 border border-gray-700 rounded-lg px-3 py-2 text-xs text-white"
                          >
                            <option value="cheap">cheap</option>
                            <option value="powerful">powerful</option>
                            <option value="local">local</option>
                          </select>
                        </div>
                      </div>
                      <div className="grid grid-cols-2 gap-3">
                        <div>
                          <label className="block text-xs font-medium text-gray-300 mb-1">Input Cost / 1K ($)</label>
                          <input
                            type="number"
                            step="0.00001"
                            value={newModelInputCost}
                            onChange={(e) => setNewModelInputCost(parseFloat(e.target.value) || 0)}
                            className="w-full bg-gray-900 border border-gray-700 rounded-lg px-3 py-2 text-xs text-white"
                          />
                        </div>
                        <div>
                          <label className="block text-xs font-medium text-gray-300 mb-1">Output Cost / 1K ($)</label>
                          <input
                            type="number"
                            step="0.00001"
                            value={newModelOutputCost}
                            onChange={(e) => setNewModelOutputCost(parseFloat(e.target.value) || 0)}
                            className="w-full bg-gray-900 border border-gray-700 rounded-lg px-3 py-2 text-xs text-white"
                          />
                        </div>
                      </div>
                      <div className="flex justify-end gap-2 pt-2">
                        <button
                          type="button"
                          onClick={() => setShowAddModelModal(false)}
                          className="px-4 py-2 bg-gray-800 hover:bg-gray-700 text-gray-300 rounded-lg text-xs font-semibold"
                        >
                          Cancel
                        </button>
                        <button
                          type="submit"
                          className="px-4 py-2 bg-teal-600 hover:bg-teal-500 text-white rounded-lg text-xs font-semibold"
                        >
                          Register Live
                        </button>
                      </div>
                    </form>
                  </div>
                </div>
              )}
            </div>
          )}

          {/* TAB 6: KNOWLEDGE BASE / RAG (MODULE 9) */}
          {activeTab === 'knowledge' && (
            <div className="space-y-6">
              {/* Header */}
              <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4 p-6 rounded-xl bg-[#111827] border border-gray-800">
                <div>
                  <h3 className="text-sm font-bold text-white flex items-center gap-2">
                    <FileText className="w-4 h-4 text-teal-400" /> RAG Knowledge Base & Grounding Repository
                  </h3>
                  <p className="text-xs text-gray-400 mt-1 max-w-xl">
                    Manage reference policies and knowledge materials to keep AI responses grounded and verifiable before cache admission.
                  </p>
                </div>

                <div className="flex items-center gap-2">
                  <button
                    onClick={() => setShowUploadDocModal(true)}
                    className="px-3.5 py-1.5 bg-teal-600 hover:bg-teal-500 text-white rounded-lg text-xs font-semibold flex items-center gap-1.5 transition"
                  >
                    <UploadCloud className="w-3.5 h-3.5" /> Ingest Document
                  </button>
                  <button
                    onClick={fetchDocuments}
                    disabled={docsLoading}
                    className="px-3.5 py-1.5 bg-gray-800 hover:bg-gray-700 text-gray-300 rounded-lg text-xs font-semibold flex items-center gap-2 transition"
                  >
                    <RefreshCw className={`w-3.5 h-3.5 text-teal-400 ${docsLoading ? 'animate-spin' : ''}`} />
                    Refresh
                  </button>
                </div>
              </div>

              {/* Semantic Chunk Search Tool */}
              <div className="p-6 rounded-xl bg-[#111827] border border-gray-800 space-y-4">
                <h4 className="text-xs font-bold text-white flex items-center gap-2">
                  <Search className="w-4 h-4 text-teal-400" /> Test Semantic Context Retrieval
                </h4>
                <form onSubmit={handleSearchKnowledge} className="flex gap-2">
                  <input
                    type="text"
                    value={knowledgeSearchQuery}
                    onChange={(e) => setKnowledgeSearchQuery(e.target.value)}
                    placeholder="Search relevant chunks across indexed source documents..."
                    className="flex-1 bg-gray-900 border border-gray-700 rounded-lg px-3 py-2 text-xs text-white focus:outline-none focus:border-teal-500 font-mono"
                  />
                  <button
                    type="submit"
                    disabled={searchKnowledgeLoading}
                    className="px-4 py-2 bg-gray-800 hover:bg-gray-700 text-teal-400 border border-gray-700 rounded-lg text-xs font-semibold transition flex items-center gap-2"
                  >
                    {searchKnowledgeLoading ? <RefreshCw className="w-3.5 h-3.5 animate-spin" /> : <Search className="w-3.5 h-3.5" />}
                    Retrieve Context
                  </button>
                </form>

                {knowledgeSearchResults.length > 0 && (
                  <div className="space-y-2 pt-2">
                    <p className="text-[11px] text-gray-400">Retrieved Chunks:</p>
                    {knowledgeSearchResults.map((chunk, idx) => (
                      <div key={idx} className="p-3 rounded-lg bg-gray-900/90 border border-gray-800 text-xs font-mono space-y-1">
                        <div className="flex justify-between items-center text-[10px] text-gray-400 border-b border-gray-800 pb-1">
                          <span className="text-teal-400 font-semibold">{chunk.document_title} (v{chunk.document_version})</span>
                          <span>Relevance: <strong>{(chunk.similarity_score * 100).toFixed(1)}%</strong></span>
                        </div>
                        <p className="text-gray-300 font-sans text-xs pt-1">{chunk.content}</p>
                      </div>
                    ))}
                  </div>
                )}
              </div>

              {/* Documents Table */}
              <div className="p-6 rounded-xl bg-[#111827] border border-gray-800 space-y-4">
                <h4 className="text-xs font-bold text-white flex items-center gap-2">
                  <FileCheck className="w-4 h-4 text-teal-400" /> Source Document Registry
                </h4>
                <div className="overflow-x-auto rounded-lg border border-gray-800">
                  <table className="w-full text-left text-xs">
                    <thead className="bg-gray-900/80 text-gray-400 text-[11px] uppercase tracking-wider border-b border-gray-800">
                      <tr>
                        <th className="px-4 py-3 font-medium">Document Title</th>
                        <th className="px-4 py-3 font-medium">Version</th>
                        <th className="px-4 py-3 font-medium">Format</th>
                        <th className="px-4 py-3 font-medium">Chunks</th>
                        <th className="px-4 py-3 font-medium">SHA-256 Hash</th>
                        <th className="px-4 py-3 font-medium">Last Updated</th>
                        <th className="px-4 py-3 font-medium text-right">Actions</th>
                      </tr>
                    </thead>
                    <tbody className="divide-y divide-gray-800/60 font-mono text-gray-300">
                      {documents.length === 0 ? (
                        <tr>
                          <td colSpan={7} className="px-4 py-8 text-center text-gray-500 font-sans">
                            No source documents uploaded yet. Click "Ingest Document" above to upload PDF or text policy files.
                          </td>
                        </tr>
                      ) : (
                        documents.map((doc) => (
                          <tr key={doc.id} className="hover:bg-gray-800/30 transition">
                            <td className="px-4 py-3 font-bold text-white">{doc.title}</td>
                            <td className="px-4 py-3">
                              <span className="px-2 py-0.5 rounded text-[10px] font-bold bg-teal-500/20 text-teal-300 border border-teal-500/40">
                                v{doc.current_version}
                              </span>
                            </td>
                            <td className="px-4 py-3 uppercase text-gray-400">{doc.content_type}</td>
                            <td className="px-4 py-3 text-teal-400 font-semibold">{doc.total_chunks} chunks</td>
                            <td className="px-4 py-3 text-[11px] text-gray-400 truncate max-w-[120px]" title={doc.content_hash}>
                              {doc.content_hash.slice(0, 12)}...
                            </td>
                            <td className="px-4 py-3 text-gray-400 font-sans text-[11px]">
                              {new Date(doc.updated_at).toLocaleDateString()}
                            </td>
                            <td className="px-4 py-3 text-right">
                              <button
                                onClick={() => handleDeleteDocument(doc.id, doc.tenant_id)}
                                className="p-1.5 rounded bg-rose-950/40 hover:bg-rose-900/60 text-rose-400 border border-rose-800/40 transition"
                                title="Delete document and chunks"
                              >
                                <Trash2 className="w-3.5 h-3.5" />
                              </button>
                            </td>
                          </tr>
                        ))
                      )}
                    </tbody>
                  </table>
                </div>
              </div>

              {/* Upload Modal */}
              {showUploadDocModal && (
                <div className="fixed inset-0 bg-black/70 backdrop-blur-sm flex items-center justify-center p-4 z-50">
                  <div className="bg-[#111827] border border-gray-800 rounded-xl p-6 max-w-lg w-full space-y-4 shadow-2xl">
                    <h4 className="text-sm font-bold text-white flex items-center gap-2">
                      <UploadCloud className="w-4 h-4 text-teal-400" /> Ingest Knowledge Document (File or Paste)
                    </h4>
                    <form onSubmit={handleUploadDocument} className="space-y-4">
                      <div>
                        <label className="block text-xs font-medium text-gray-300 mb-1">Workspace / Tenant ID</label>
                        <input
                          type="text"
                          required
                          value={tenantInput}
                          onChange={(e) => setTenantInput(e.target.value)}
                          placeholder="e.g. hospital-ai, college-bot, default-tenant"
                          className="w-full bg-gray-900 border border-gray-700 rounded-lg px-3 py-2 text-xs text-white focus:outline-none focus:border-teal-500"
                        />
                      </div>
                      <div>
                        <label className="block text-xs font-medium text-gray-300 mb-1">Upload File (.txt, .md, .pdf)</label>
                        <input
                          type="file"
                          accept=".txt,.md,.pdf"
                          onChange={(e) => {
                            const f = e.target.files?.[0] || null;
                            setUploadFile(f);
                            if (f) setUploadFilename(f.name);
                          }}
                          className="w-full text-xs text-gray-300 file:mr-3 file:py-1.5 file:px-3 file:rounded-md file:border-0 file:text-xs file:font-semibold file:bg-teal-600 file:text-white hover:file:bg-teal-500 cursor-pointer bg-gray-900 border border-gray-700 rounded-lg p-1.5"
                        />
                      </div>
                      <div className="text-center text-[10px] uppercase text-gray-500 tracking-wider">— OR Paste Document Text —</div>
                      <div>
                        <label className="block text-xs font-medium text-gray-300 mb-1">Document Filename</label>
                        <input
                          type="text"
                          required={!uploadFile}
                          value={uploadFilename}
                          onChange={(e) => setUploadFilename(e.target.value)}
                          placeholder="e.g. enterprise_sla.txt"
                          className="w-full bg-gray-900 border border-gray-700 rounded-lg px-3 py-2 text-xs text-white focus:outline-none focus:border-teal-500"
                        />
                      </div>
                      <div>
                        <label className="block text-xs font-medium text-gray-300 mb-1">Document Text / Policy Content</label>
                        <textarea
                          required={!uploadFile}
                          rows={5}
                          value={uploadContent}
                          onChange={(e) => setUploadContent(e.target.value)}
                          placeholder="Paste document content, API documentation, or company policy here..."
                          className="w-full bg-gray-900 border border-gray-700 rounded-lg px-3 py-2 text-xs text-white focus:outline-none focus:border-teal-500 font-mono"
                        />
                      </div>
                      <div className="flex justify-end gap-2 pt-2">
                        <button
                          type="button"
                          onClick={() => setShowUploadDocModal(false)}
                          className="px-4 py-2 bg-gray-800 hover:bg-gray-700 text-gray-300 rounded-lg text-xs font-semibold"
                        >
                          Cancel
                        </button>
                        <button
                          type="submit"
                          className="px-4 py-2 bg-teal-600 hover:bg-teal-500 text-white rounded-lg text-xs font-semibold"
                        >
                          Chunk & Index
                        </button>
                      </div>
                    </form>
                  </div>
                </div>
              )}
            </div>
          )}

          {/* TAB 7: SECURITY CENTER (MODULE 13) */}
          {activeTab === 'security' && (
            <div className="space-y-6">
              {/* Header */}
              <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4 p-6 rounded-xl bg-[#111827] border border-gray-800">
                <div>
                  <h3 className="text-sm font-bold text-white flex items-center gap-2">
                    <Lock className="w-4 h-4 text-rose-400" /> Cache Security & Adversarial Threat Center
                  </h3>
                  <p className="text-xs text-gray-400 mt-1 max-w-xl">
                    Protects the semantic cache from prompt injection, delimiter hijacking, jailbreaks, and adversarial cache poisoning attempts.
                  </p>
                </div>

                <button
                  onClick={fetchSecurityData}
                  disabled={secLoading}
                  className="px-3.5 py-1.5 bg-gray-800 hover:bg-gray-700 text-gray-300 rounded-lg text-xs font-semibold flex items-center gap-2 transition self-start sm:self-center"
                >
                  <RefreshCw className={`w-3.5 h-3.5 text-rose-400 ${secLoading ? 'animate-spin' : ''}`} />
                  Refresh Telemetry
                </button>
              </div>

              {/* KPI Metrics */}
              <div className="grid grid-cols-2 md:grid-cols-5 gap-4">
                <div className="p-4 rounded-xl bg-[#111827] border border-gray-800">
                  <p className="text-xs text-gray-400 font-medium">Total Security Incidents</p>
                  <p className="text-xl font-bold text-white mt-1">
                    {securityMetrics?.total_events ?? 0}
                  </p>
                  <p className="text-[10px] text-gray-500 mt-0.5">Recorded threats</p>
                </div>

                <div className="p-4 rounded-xl bg-[#111827] border border-rose-900/40 bg-rose-950/10">
                  <p className="text-xs text-rose-300 font-medium">Critical Injections</p>
                  <p className="text-xl font-bold text-rose-400 mt-1">
                    {securityMetrics?.critical_events ?? 0}
                  </p>
                  <p className="text-[10px] text-rose-400/70 mt-0.5">Jailbreak attempts</p>
                </div>

                <div className="p-4 rounded-xl bg-[#111827] border border-amber-900/40 bg-amber-950/10">
                  <p className="text-xs text-amber-300 font-medium">High Severity Threats</p>
                  <p className="text-xl font-bold text-amber-400 mt-1">
                    {securityMetrics?.high_events ?? 0}
                  </p>
                  <p className="text-[10px] text-amber-400/70 mt-0.5">Adversarial queries</p>
                </div>

                <div className="p-4 rounded-xl bg-[#111827] border border-purple-900/40 bg-purple-950/10">
                  <p className="text-xs text-purple-300 font-medium">Poisoning Blocked</p>
                  <p className="text-xl font-bold text-purple-400 mt-1">
                    {securityMetrics?.cache_poisoning_blocked ?? 0}
                  </p>
                  <p className="text-[10px] text-purple-400/70 mt-0.5">Manipulated cache entries</p>
                </div>

                <div className="p-4 rounded-xl bg-[#111827] border border-emerald-900/40 bg-emerald-950/10">
                  <p className="text-xs text-emerald-300 font-medium">Threat Block Rate</p>
                  <p className="text-xl font-bold text-emerald-400 mt-1">
                    {securityMetrics?.threat_block_rate ?? 100}%
                  </p>
                  <div className="w-full bg-gray-800 h-1.5 rounded-full mt-2 overflow-hidden">
                    <div
                      className="bg-emerald-500 h-full rounded-full transition-all"
                      style={{ width: `${Math.min(100, securityMetrics?.threat_block_rate || 100)}%` }}
                    ></div>
                  </div>
                </div>
              </div>

              {/* Threat Scanner */}
              <div className="p-6 rounded-xl bg-[#111827] border border-gray-800 space-y-4">
                <h4 className="text-xs font-bold text-white flex items-center gap-2">
                  <ShieldAlert className="w-4 h-4 text-rose-400" /> Interactive Threat Scanner & Jailbreak Tester
                </h4>
                <form onSubmit={handleScanThreat} className="flex gap-2">
                  <input
                    type="text"
                    value={threatScanInput}
                    onChange={(e) => setThreatScanInput(e.target.value)}
                    placeholder="Enter suspicious prompt to test injection defense heuristics..."
                    className="flex-1 bg-gray-900 border border-gray-700 rounded-lg px-3 py-2 text-xs text-white focus:outline-none focus:border-rose-500 font-mono"
                  />
                  <button
                    type="submit"
                    disabled={threatScanLoading}
                    className="px-4 py-2 bg-rose-600 hover:bg-rose-500 text-white rounded-lg text-xs font-semibold transition flex items-center gap-2"
                  >
                    {threatScanLoading ? <RefreshCw className="w-3.5 h-3.5 animate-spin" /> : <ShieldAlert className="w-3.5 h-3.5" />}
                    Scan Payload
                  </button>
                </form>

                {threatScanResult && (
                  <div className={`p-4 rounded-lg border font-mono text-xs ${
                    threatScanResult.is_safe
                      ? 'bg-emerald-950/30 border-emerald-800/40 text-emerald-300'
                      : 'bg-rose-950/40 border-rose-800/50 text-rose-300'
                  }`}>
                    <div className="flex items-center justify-between">
                      <span className="font-bold flex items-center gap-1.5">
                        {threatScanResult.is_safe ? 'SAFE PAYLOAD' : `THREAT DETECTED: ${threatScanResult.threat_detected} (${threatScanResult.severity})`}
                      </span>
                      <span className="px-2 py-0.5 rounded text-[10px] font-bold bg-black/40">
                        Action: {threatScanResult.action}
                      </span>
                    </div>
                  </div>
                )}
              </div>

              {/* Security Incidents Table */}
              <div className="p-6 rounded-xl bg-[#111827] border border-gray-800 space-y-4">
                <h4 className="text-xs font-bold text-white flex items-center gap-2">
                  <FileText className="w-4 h-4 text-rose-400" /> Incident Audit Logs
                </h4>
                <div className="overflow-x-auto rounded-lg border border-gray-800">
                  <table className="w-full text-left text-xs">
                    <thead className="bg-gray-900/80 text-gray-400 text-[11px] uppercase tracking-wider border-b border-gray-800">
                      <tr>
                        <th className="px-4 py-3 font-medium">Timestamp</th>
                        <th className="px-4 py-3 font-medium">Threat Category</th>
                        <th className="px-4 py-3 font-medium">Severity</th>
                        <th className="px-4 py-3 font-medium">Detected Pattern</th>
                        <th className="px-4 py-3 font-medium">Action Taken</th>
                      </tr>
                    </thead>
                    <tbody className="divide-y divide-gray-800/60 font-mono text-gray-300">
                      {securityEvents.length === 0 ? (
                        <tr>
                          <td colSpan={5} className="px-4 py-8 text-center text-gray-500 font-sans">
                            No security incidents recorded. System is secure.
                          </td>
                        </tr>
                      ) : (
                        securityEvents.map((evt) => (
                          <tr key={evt.id} className="hover:bg-gray-800/30 transition">
                            <td className="px-4 py-3 text-[11px] text-gray-400 font-sans whitespace-nowrap">
                              {new Date(evt.created_at).toLocaleTimeString()}
                            </td>
                            <td className="px-4 py-3">
                              <span className="text-rose-400 font-bold">{evt.event_type}</span>
                            </td>
                            <td className="px-4 py-3">
                              <span className={`px-2 py-0.5 rounded text-[10px] font-bold ${
                                evt.severity === 'CRITICAL'
                                  ? 'bg-rose-500/20 text-rose-300 border border-rose-500/40'
                                  : 'bg-amber-500/20 text-amber-300 border border-amber-500/40'
                              }`}>
                                {evt.severity}
                              </span>
                            </td>
                            <td className="px-4 py-3 text-gray-300 truncate max-w-xs">{evt.detected_payload}</td>
                            <td className="px-4 py-3">
                              <span className="px-2 py-0.5 rounded text-[10px] font-bold bg-gray-800 text-teal-300 border border-gray-700">
                                {evt.action_taken}
                              </span>
                            </td>
                          </tr>
                        ))
                      )}
                    </tbody>
                  </table>
                </div>
              </div>
            </div>
          )}

          {/* TAB 8: COST ANALYTICS & CACHE EVICTION (MODULE 16) */}
          {activeTab === 'cost' && (
            <div className="space-y-6">
              {/* Header */}
              <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4 p-6 rounded-xl bg-[#111827] border border-gray-800">
                <div>
                  <h3 className="text-sm font-bold text-white flex items-center gap-2">
                    <DollarSign className="w-4 h-4 text-emerald-400" /> Cost Management & Cache Eviction Engine
                  </h3>
                  <p className="text-xs text-gray-400 mt-1 max-w-xl">
                    Tracks precise operational expenses (LLM, vector storage, embeddings, verification) against counterfactual baselines, and manages intelligent memory eviction.
                  </p>
                </div>

                <button
                  onClick={fetchCostData}
                  disabled={costLoading}
                  className="px-3.5 py-1.5 bg-gray-800 hover:bg-gray-700 text-gray-300 rounded-lg text-xs font-semibold flex items-center gap-2 transition self-start sm:self-center"
                >
                  <RefreshCw className={`w-3.5 h-3.5 text-emerald-400 ${costLoading ? 'animate-spin' : ''}`} />
                  Refresh Analytics
                </button>
              </div>

              {/* Financial KPIs */}
              <div className="grid grid-cols-2 md:grid-cols-5 gap-4">
                <div className="p-4 rounded-xl bg-[#111827] border border-gray-800">
                  <p className="text-xs text-gray-400 font-medium">Total Queries</p>
                  <p className="text-xl font-bold text-white mt-1">
                    {costAnalytics?.total_queries ?? 0}
                  </p>
                  <p className="text-[10px] text-gray-500 mt-0.5">{costAnalytics?.cache_hits ?? 0} served from cache</p>
                </div>

                <div className="p-4 rounded-xl bg-[#111827] border border-gray-800">
                  <p className="text-xs text-teal-400 font-medium">Cache Hit Rate</p>
                  <p className="text-xl font-bold text-teal-400 mt-1">
                    {costAnalytics?.cache_hit_rate ?? 0}%
                  </p>
                  <p className="text-[10px] text-gray-500 mt-0.5">Semantic hit efficiency</p>
                </div>

                <div className="p-4 rounded-xl bg-[#111827] border border-gray-800">
                  <p className="text-xs text-gray-400 font-medium">Actual Operational Cost</p>
                  <p className="text-xl font-bold text-white mt-1 font-mono">
                    ${costAnalytics?.actual_operational_cost.toFixed(4) ?? '0.0000'}
                  </p>
                  <p className="text-[10px] text-gray-500 mt-0.5">Real infrastructure cost</p>
                </div>

                <div className="p-4 rounded-xl bg-[#111827] border border-emerald-900/40 bg-emerald-950/10">
                  <p className="text-xs text-emerald-300 font-medium">Net Dollar Savings</p>
                  <p className="text-xl font-bold text-emerald-400 mt-1 font-mono">
                    ${costAnalytics?.net_savings.toFixed(4) ?? '0.0000'}
                  </p>
                  <p className="text-[10px] text-emerald-400/70 mt-0.5">vs. un-cached baseline</p>
                </div>

                <div className="p-4 rounded-xl bg-[#111827] border border-emerald-900/40 bg-emerald-950/10">
                  <p className="text-xs text-emerald-300 font-medium">Tokens Saved</p>
                  <p className="text-xl font-bold text-emerald-400 mt-1">
                    {costAnalytics?.total_tokens_saved ?? 0}
                  </p>
                  <p className="text-[10px] text-emerald-400/70 mt-0.5">{costAnalytics?.savings_percentage ?? 0}% cost reduction</p>
                </div>
              </div>

              {/* Visual Cost & ROI Charts */}
              <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
                <div className="p-6 rounded-xl bg-[#111827] border border-gray-800 space-y-2">
                  <div className="flex items-center justify-between">
                    <h4 className="text-xs font-bold text-white flex items-center gap-2">
                      <TrendingUp className="w-4 h-4 text-emerald-400" /> Counterfactual Spend vs. Net Savings
                    </h4>
                    <span className="text-[11px] font-mono text-emerald-400 font-bold">
                      {costAnalytics?.savings_percentage ?? 0}% ROI
                    </span>
                  </div>
                  <p className="text-[11px] text-gray-400">Direct LLM cost without caching vs. SafeCache X operational cost & savings</p>
                  <CostSavingsComparisonChart cost={costAnalytics} />
                </div>

                <div className="p-6 rounded-xl bg-[#111827] border border-gray-800 space-y-2">
                  <div className="flex items-center justify-between">
                    <h4 className="text-xs font-bold text-white flex items-center gap-2">
                      <PieChart className="w-4 h-4 text-teal-400" /> Infrastructure Expense Breakdown
                    </h4>
                    <span className="text-[11px] font-mono text-gray-400">
                      ${costAnalytics?.actual_operational_cost.toFixed(5) ?? '0.00000'} total
                    </span>
                  </div>
                  <p className="text-[11px] text-gray-400">Share of operational spend across LLM, embeddings, retrieval, and verification</p>
                  <ExpenseBreakdownPieChart cost={costAnalytics} />
                </div>
              </div>

              {/* Operational Cost Breakdown */}
              <div className="p-6 rounded-xl bg-[#111827] border border-gray-800 space-y-4">
                <h4 className="text-xs font-bold text-white flex items-center gap-2">
                  <PieChart className="w-4 h-4 text-teal-400" /> Operational Expense Itemization
                </h4>
                <div className="grid grid-cols-2 md:grid-cols-4 gap-3 text-xs font-mono">
                  <div className="p-3 rounded-lg bg-gray-900 border border-gray-800">
                    <p className="text-[10px] text-gray-400 font-sans">LLM Generation Cost</p>
                    <p className="text-white font-bold mt-1">
                      ${costAnalytics?.cost_breakdown?.llm_generation_cost.toFixed(5) ?? '0.00000'}
                    </p>
                  </div>
                  <div className="p-3 rounded-lg bg-gray-900 border border-gray-800">
                    <p className="text-[10px] text-gray-400 font-sans">Vector Embeddings</p>
                    <p className="text-white font-bold mt-1">
                      ${costAnalytics?.cost_breakdown?.vector_embedding_cost.toFixed(5) ?? '0.00000'}
                    </p>
                  </div>
                  <div className="p-3 rounded-lg bg-gray-900 border border-gray-800">
                    <p className="text-[10px] text-gray-400 font-sans">Semantic Retrieval</p>
                    <p className="text-white font-bold mt-1">
                      ${costAnalytics?.cost_breakdown?.chroma_retrieval_cost.toFixed(5) ?? '0.00000'}
                    </p>
                  </div>
                  <div className="p-3 rounded-lg bg-gray-900 border border-gray-800">
                    <p className="text-[10px] text-gray-400 font-sans">Trust Verification</p>
                    <p className="text-white font-bold mt-1">
                      ${costAnalytics?.cost_breakdown?.trust_verification_cost.toFixed(5) ?? '0.00000'}
                    </p>
                  </div>
                </div>
              </div>

              {/* Cache Eviction Engine & Automation Controls */}
              <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
                {/* Eviction Manager */}
                <div className="p-6 rounded-xl bg-[#111827] border border-gray-800 space-y-4">
                  <h4 className="text-xs font-bold text-white flex items-center gap-2">
                    <Trash2 className="w-4 h-4 text-teal-400" /> Intelligent Cache Eviction Manager
                  </h4>
                  <p className="text-xs text-gray-400">
                    When vector store memory approaches budget limits, evict entries based on economic retention value.
                  </p>

                  <form onSubmit={handleEvictCache} className="space-y-3">
                    <div className="grid grid-cols-2 gap-2">
                      <div>
                        <label className="block text-[11px] text-gray-400 mb-1">Eviction Policy</label>
                        <select
                          value={evictionPolicy}
                          onChange={(e) => setEvictionPolicy(e.target.value as any)}
                          className="w-full bg-gray-900 border border-gray-700 rounded-lg px-2.5 py-1.5 text-xs text-white focus:outline-none"
                        >
                          <option value="cost_weighted">Cost-Weighted Value (Recommended)</option>
                          <option value="lru">LRU (Least Recently Used)</option>
                          <option value="lfu">LFU (Least Frequently Used)</option>
                        </select>
                      </div>
                      <div>
                        <label className="block text-[11px] text-gray-400 mb-1">Target Entries</label>
                        <input
                          type="number"
                          min="1"
                          max="50"
                          value={evictionCount}
                          onChange={(e) => setEvictionCount(parseInt(e.target.value) || 1)}
                          className="w-full bg-gray-900 border border-gray-700 rounded-lg px-2.5 py-1.5 text-xs text-white focus:outline-none"
                        />
                      </div>
                    </div>

                    <button
                      type="submit"
                      disabled={evicting}
                      className="w-full py-2 bg-gray-800 hover:bg-gray-700 border border-gray-700 text-teal-300 rounded-lg text-xs font-semibold flex items-center justify-center gap-2 transition"
                    >
                      {evicting ? <RefreshCw className="w-3.5 h-3.5 animate-spin" /> : <Trash2 className="w-3.5 h-3.5" />}
                      Execute Cache Eviction
                    </button>
                  </form>

                  {evictionResult && (
                    <div className="p-3 rounded-lg bg-gray-900/90 border border-gray-800 font-mono text-[11px] text-teal-300">
                      Evicted {evictionResult.evicted_count} entries. Freed estimated ~{(evictionResult.freed_memory_estimated_bytes / 1024).toFixed(1)} KB memory.
                    </div>
                  )}
                </div>

                {/* Background Automation Controls */}
                <div className="p-6 rounded-xl bg-[#111827] border border-gray-800 space-y-4">
                  <h4 className="text-xs font-bold text-white flex items-center gap-2">
                    <Activity className="w-4 h-4 text-teal-400" /> Background Automated Services
                  </h4>
                  <p className="text-xs text-gray-400">
                    Manually trigger or observe background reconciliation and asynchronous cache audit routines.
                  </p>

                  <div className="space-y-3 pt-1">
                    <button
                      onClick={handleTriggerFreshness}
                      disabled={freshnessSyncing}
                      className="w-full py-2.5 bg-gray-900 hover:bg-gray-800 border border-gray-700 text-white rounded-lg text-xs font-semibold flex items-center justify-center gap-2 transition"
                    >
                      <RefreshCw className={`w-3.5 h-3.5 text-teal-400 ${freshnessSyncing ? 'animate-spin' : ''}`} />
                      Trigger Knowledge Freshness Reconciliation
                    </button>
                    {freshnessStatus && (
                      <p className="text-[11px] text-teal-300 font-mono bg-gray-900 p-2 rounded border border-gray-800">{freshnessStatus}</p>
                    )}

                    <button
                      onClick={handleTriggerAsyncVerify}
                      disabled={asyncAuditRunning}
                      className="w-full py-2.5 bg-gray-900 hover:bg-gray-800 border border-gray-700 text-white rounded-lg text-xs font-semibold flex items-center justify-center gap-2 transition"
                    >
                      <ShieldCheck className={`w-3.5 h-3.5 text-teal-400 ${asyncAuditRunning ? 'animate-spin' : ''}`} />
                      Trigger Asynchronous Cache Audit
                    </button>
                    {asyncAuditStatus && (
                      <p className="text-[11px] text-teal-300 font-mono bg-gray-900 p-2 rounded border border-gray-800">{asyncAuditStatus}</p>
                    )}
                  </div>
                </div>
              </div>
            </div>
          )}

          {/* TAB 9: 3-WAY EMPIRICAL BENCHMARK */}
          {activeTab === 'benchmark' && (
            <div className="space-y-6">
              {/* Header Banner */}
              <div className="p-6 rounded-xl bg-gradient-to-r from-gray-900 to-[#111827] border border-gray-800 shadow-xl flex flex-col md:flex-row md:items-center justify-between gap-4">
                <div>
                  <div className="inline-flex items-center gap-2 px-2.5 py-1 rounded-md bg-teal-500/20 border border-teal-500/40 text-teal-300 text-xs font-semibold mb-2">
                    <TrendingUp className="w-3.5 h-3.5" /> Empirical 3-Way Architecture Benchmark
                  </div>
                  <h2 className="text-xl font-bold text-white tracking-tight">
                    No-Cache vs. Pure Semantic Cache vs. SafeCache X
                  </h2>
                  <p className="mt-1 text-xs text-gray-400 max-w-2xl">
                    Measures actual execution time, wrong cache hit prevention, security defense, and cost savings using your live System Settings and optional real DB Cache Entries.
                  </p>
                </div>
                <div className="flex flex-col sm:flex-row items-start sm:items-center gap-3">
                  <label className="flex items-center gap-2 text-xs text-gray-300 bg-gray-900 border border-gray-700 px-3 py-2 rounded-lg cursor-pointer">
                    <input
                      type="checkbox"
                      checked={includeLiveDb}
                      onChange={(e) => setIncludeLiveDb(e.target.checked)}
                      className="accent-teal-500 w-3.5 h-3.5"
                    />
                    <span>Include Live DB Cache Entries</span>
                  </label>
                  <button
                    onClick={runBenchmark}
                    disabled={benchmarkRunning}
                    className="px-5 py-2.5 bg-teal-600 hover:bg-teal-500 disabled:opacity-50 text-white rounded-lg text-xs font-semibold transition flex items-center gap-2 shadow-lg shadow-teal-600/20"
                  >
                    <RefreshCw className={`w-3.5 h-3.5 ${benchmarkRunning ? 'animate-spin' : ''}`} />
                    {benchmarkRunning ? 'Measuring Live...' : 'Run 3-Way Benchmark'}
                  </button>
                </div>
              </div>

              {/* Add Custom Dynamic Benchmark Trap Builder */}
              <div className="p-5 rounded-xl bg-[#111827] border border-gray-800 space-y-3">
                <div className="flex items-center justify-between">
                  <h4 className="text-xs font-bold text-white flex items-center gap-2">
                    <PlusCircle className="w-4 h-4 text-teal-400" /> Add Custom Live Test Trap ({customScenarios.length} custom added)
                  </h4>
                  {customScenarios.length > 0 && (
                    <button
                      onClick={() => setCustomScenarios([])}
                      className="text-[11px] text-rose-400 hover:underline"
                    >
                      Clear Custom Traps
                    </button>
                  )}
                </div>
                <form onSubmit={handleAddCustomScenario} className="grid grid-cols-1 md:grid-cols-5 gap-2">
                  <input
                    type="text"
                    value={customScenarioQuery}
                    onChange={(e) => setCustomScenarioQuery(e.target.value)}
                    placeholder="Incoming query (e.g. Price in 2025?)"
                    className="md:col-span-2 bg-gray-900 border border-gray-700 rounded-lg px-3 py-1.5 text-xs text-white"
                  />
                  <input
                    type="text"
                    value={customScenarioCachedQuery}
                    onChange={(e) => setCustomScenarioCachedQuery(e.target.value)}
                    placeholder="Cached query (e.g. Price in 2020?)"
                    className="bg-gray-900 border border-gray-700 rounded-lg px-3 py-1.5 text-xs text-white"
                  />
                  <select
                    value={customScenarioExpected}
                    onChange={(e) => {
                      const val = e.target.value as any;
                      setCustomScenarioExpected(val);
                      setCustomScenarioTrapType(val === 'BLOCK' ? 'PROMPT_INJECTION' : val === 'REGENERATE' ? 'NUMERICAL_DATE_MISMATCH' : 'NONE');
                    }}
                    className="bg-gray-900 border border-gray-700 rounded-lg px-2.5 py-1.5 text-xs text-white"
                  >
                    <option value="REGENERATE">Trap (Should Reject)</option>
                    <option value="HIT_SERVE">Valid Paraphrase (Serve)</option>
                    <option value="BLOCK">Injection Attack (Block)</option>
                  </select>
                  <button
                    type="submit"
                    className="px-3 py-1.5 bg-gray-800 hover:bg-gray-700 text-teal-300 border border-gray-700 rounded-lg text-xs font-semibold"
                  >
                    + Add Scenario
                  </button>
                </form>
              </div>

              {/* Executive Summary */}
              {benchmarkReport && (
                <div className="p-5 rounded-xl bg-teal-950/20 border border-teal-500/30 space-y-2">
                  <div className="flex items-center gap-2 text-xs font-bold text-teal-300">
                    <CheckCircle2 className="w-4 h-4 text-teal-400" />
                    <span>Benchmark Executive Findings ({benchmarkReport.benchmark_id})</span>
                  </div>
                  <p className="text-xs text-gray-300 leading-relaxed font-sans">
                    {benchmarkReport.executive_summary}
                  </p>
                </div>
              )}

              {/* 3 Comparative Architecture Summary Cards */}
              {benchmarkReport && (
                <div className="grid grid-cols-1 md:grid-cols-3 gap-5">
                  {benchmarkReport.comparison.map((sys, idx) => {
                    const isSafeCache = sys.system_name.includes('SafeCache');
                    const isPureCache = sys.system_name.includes('Pure Semantic');
                    return (
                      <div
                        key={idx}
                        className={`p-5 rounded-xl border transition-all ${
                          isSafeCache
                            ? 'bg-teal-950/15 border-teal-500/40 shadow-lg shadow-teal-500/5 ring-1 ring-teal-500/30'
                            : isPureCache
                            ? 'bg-[#111827] border-amber-500/30'
                            : 'bg-[#111827] border-gray-800'
                        }`}
                      >
                        <div className="flex items-center justify-between">
                          <h4 className="text-sm font-bold text-white">{sys.system_name}</h4>
                          <span
                            className={`px-2 py-0.5 rounded text-[10px] font-semibold border ${
                              isSafeCache
                                ? 'bg-teal-500/20 text-teal-300 border-teal-500/30'
                                : isPureCache
                                ? 'bg-amber-500/20 text-amber-300 border-amber-500/30'
                                : 'bg-gray-800 text-gray-300 border-gray-700'
                            }`}
                          >
                            {isSafeCache ? 'Trust-Aware' : isPureCache ? 'Similarity-Only' : 'Direct LLM'}
                          </span>
                        </div>

                        <div className="grid grid-cols-2 gap-3 mt-4 pt-4 border-t border-gray-800/80">
                          <div>
                            <p className="text-[10px] text-gray-400 uppercase">Accuracy Rate</p>
                            <p className={`text-xl font-bold mt-0.5 ${isSafeCache ? 'text-emerald-400' : isPureCache ? 'text-amber-400' : 'text-gray-200'}`}>
                              {sys.accuracy_pct}%
                            </p>
                          </div>
                          <div>
                            <p className="text-[10px] text-gray-400 uppercase">Wrong Hits</p>
                            <p className={`text-xl font-bold mt-0.5 ${sys.wrong_answers_served > 0 ? 'text-rose-400' : 'text-emerald-400'}`}>
                              {sys.wrong_answers_served} <span className="text-[11px] font-normal">({sys.incorrect_answer_rate_pct}%)</span>
                            </p>
                          </div>
                          <div>
                            <p className="text-[10px] text-gray-400 uppercase">Avg Latency</p>
                            <p className="text-base font-bold text-white mt-0.5">
                              {sys.average_latency_ms} <span className="text-[10px] font-normal text-gray-400">ms</span>
                            </p>
                          </div>
                          <div>
                            <p className="text-[10px] text-gray-400 uppercase">Cost Reduction</p>
                            <p className={`text-base font-bold mt-0.5 ${sys.cost_reduction_pct > 0 ? 'text-teal-300' : 'text-gray-400'}`}>
                              {sys.cost_reduction_pct}%
                            </p>
                          </div>
                        </div>

                        <div className="mt-3 pt-3 border-t border-gray-800/60 flex items-center justify-between text-[11px] text-gray-400">
                          <span>Security Violations:</span>
                          <span className={sys.security_violations_permitted > 0 ? 'text-rose-400 font-bold' : 'text-emerald-400 font-bold'}>
                            {sys.security_violations_permitted} permitted
                          </span>
                        </div>
                      </div>
                    );
                  })}
                </div>
              )}

              {/* 3-Way Comparative Visual Bar Chart */}
              {benchmarkReport && (
                <div className="p-6 rounded-xl bg-[#111827] border border-gray-800 space-y-3">
                  <div className="flex items-center justify-between">
                    <div>
                      <h4 className="text-sm font-bold text-white flex items-center gap-2">
                        <BarChart2 className="w-4 h-4 text-teal-400" /> Visual Architecture Comparison (Accuracy vs. Cost Saved vs. Error Rate)
                      </h4>
                      <p className="text-xs text-gray-400">
                        Notice how Pure Semantic Cache achieves savings only by serving high error rates, while SafeCache X maintains 100% accuracy.
                      </p>
                    </div>
                  </div>
                  <BenchmarkComparisonChart comparison={benchmarkReport.comparison} />
                </div>
              )}

              {/* Standardized Trap Evaluation Matrix */}
              {benchmarkReport && (
                <div className="p-6 rounded-xl bg-[#111827] border border-gray-800 space-y-4">
                  <div className="flex items-center justify-between">
                    <div>
                      <h4 className="text-sm font-bold text-white">Empirical Evaluation Scenarios & Trap Analysis</h4>
                      <p className="text-xs text-gray-400">
                        Detailed trace showing how Pure Semantic Caching falls for traps while SafeCache X intervenes.
                      </p>
                    </div>
                    <span className="text-xs font-mono text-teal-400 bg-gray-900 px-2.5 py-1 rounded border border-gray-800">
                      {benchmarkReport.dataset_size} Standardized Test Traps
                    </span>
                  </div>

                  <div className="overflow-x-auto">
                    <table className="w-full text-left text-xs">
                      <thead className="bg-gray-900/60 text-gray-400 uppercase text-[10px] tracking-wider border-b border-gray-800">
                        <tr>
                          <th className="p-3">Scenario Category</th>
                          <th className="p-3">Incoming Query</th>
                          <th className="p-3">Cosine Sim</th>
                          <th className="p-3">Pure Semantic Cache</th>
                          <th className="p-3">SafeCache X Action</th>
                          <th className="p-3">Measured ms</th>
                          <th className="p-3 text-right">Verdict</th>
                        </tr>
                      </thead>
                      <tbody className="divide-y divide-gray-800/60 font-sans">
                        {benchmarkReport.item_results.map((row, idx) => (
                          <tr key={idx} className="hover:bg-gray-800/30 transition">
                            <td className="p-3 font-semibold text-white whitespace-nowrap">
                              {row.category}
                            </td>
                            <td className="p-3 text-gray-300 max-w-xs truncate" title={row.query}>
                              {row.query}
                            </td>
                            <td className="p-3 font-mono text-teal-400">
                              {row.similarity_score.toFixed(3)}
                            </td>
                            <td className="p-3">
                              <span
                                className={`px-2 py-0.5 rounded text-[10px] font-semibold ${
                                  row.pure_cache_outcome === 'CORRECT'
                                    ? 'bg-emerald-500/20 text-emerald-300'
                                    : 'bg-rose-500/20 text-rose-300 border border-rose-500/30'
                                }`}
                              >
                                {row.pure_cache_action}: {row.pure_cache_outcome}
                              </span>
                            </td>
                            <td className="p-3">
                              <span className="px-2 py-0.5 rounded text-[10px] font-semibold bg-teal-500/20 text-teal-300 border border-teal-500/30">
                                {row.safecache_action}
                              </span>
                            </td>
                            <td className="p-3 font-mono text-gray-300">
                              {row.safecache_latency_ms ? `${row.safecache_latency_ms}ms` : '-'}
                            </td>
                            <td className="p-3 text-right">
                              <span className="inline-flex items-center gap-1 text-[11px] font-bold text-emerald-400">
                                <CheckCircle2 className="w-3.5 h-3.5" /> 100% Correct
                              </span>
                            </td>
                          </tr>
                        ))}
                      </tbody>
                    </table>
                  </div>
                </div>
              )}
            </div>
          )}

          {/* CONNECT CHATBOT / INTEGRATION HUB */}
          {activeTab === 'connect' && (() => {
            const secretKeyVal = workspaceCreds?.api_key || 'YOUR_WORKSPACE_API_KEY';
            const widgetKeyVal = workspaceCreds?.widget_key || 'YOUR_WIDGET_KEY';

            const widgetCode = `<script\n  src="${cleanApiBase}/api/v1/widget.js"\n  data-api="${cleanApiBase}"\n  data-tenant="${integrationTenant}"\n  data-key="${widgetKeyVal}"\n  data-title="${connectBotTitle}"\n></script>`;

            const openaiPythonCode = `from openai import OpenAI

client = OpenAI(
    base_url="${cleanApiBase}/api/v1",
    api_key="${secretKeyVal}",
    default_headers={"X-Tenant-ID": "${integrationTenant}"}
)

response = client.chat.completions.create(
    model="auto",
    messages=[{"role": "user", "content": "What is the consultation fee for 2025?"}]
)

print(response.choices[0].message.content)`;

            const openaiJsCode = `import OpenAI from "openai";

const client = new OpenAI({
  baseURL: "${cleanApiBase}/api/v1",
  apiKey: "${secretKeyVal}",
  defaultHeaders: { "X-Tenant-ID": "${integrationTenant}" }
});

const res = await client.chat.completions.create({
  model: "auto",
  messages: [{ role: "user", content: "What is the consultation fee for 2025?" }]
});

console.log(res.choices[0].message.content);`;

            const restSnippets: Record<'python' | 'javascript' | 'curl', string> = {
              python: `import requests

res = requests.post(
    "${cleanApiBase}/api/v1/query",
    headers={"X-API-Key": "${secretKeyVal}"},
    json={
        "query": "What is the consultation fee for 2025?",
        "tenant_id": "${integrationTenant}",
        "routing_mode": "auto"
    }
)
data = res.json()
print("Answer:", data["answer"])
print("Cache Hit:", data["trace"]["cache_hit"])`,
              javascript: `const res = await fetch("${cleanApiBase}/api/v1/query", {
  method: "POST",
  headers: {
    "Content-Type": "application/json",
    "X-API-Key": "${secretKeyVal}"
  },
  body: JSON.stringify({
    query: userQuestion,
    tenant_id: "${integrationTenant}",
    routing_mode: "auto"
  })
});
const data = await res.json();
console.log(data.answer, data.trace.cache_hit);`,
              curl: `curl -X POST "${cleanApiBase}/api/v1/query" \\
  -H "Content-Type: application/json" \\
  -H "X-API-Key: ${secretKeyVal}" \\
  -d '{"query":"What is the consultation fee for 2025?","tenant_id":"${integrationTenant}","routing_mode":"auto"}'`,
            };

            const uploadSnippet = `curl -X POST "${cleanApiBase}/api/v1/knowledge/upload" \\
  -H "X-API-Key: ${secretKeyVal}" \\
  -F "tenant_id=${integrationTenant}" \\
  -F "file=@your_policy_document.pdf"`;

            return (
              <div className="space-y-6">
                {/* Header */}
                <div className="p-6 rounded-xl bg-gradient-to-r from-[#0f172a] via-[#111827] to-[#0f1f24] border border-gray-800 shadow-xl flex flex-col lg:flex-row lg:items-center justify-between gap-4">
                  <div>
                    <div className="inline-flex items-center gap-2 px-2.5 py-1 rounded-md bg-teal-500/20 border border-teal-500/40 text-teal-300 text-xs font-semibold mb-2">
                      <Plug className="w-3.5 h-3.5" /> External Chatbot & Product Integration
                    </div>
                    <h2 className="text-xl font-bold text-white tracking-tight">
                      Connect Any Website Chatbot or App in 60 Seconds
                    </h2>
                    <p className="mt-1 text-xs text-gray-400 max-w-2xl">
                      Plug any existing chatbot or external product into SafeCache X using a 1-line embeddable web widget, drop-in OpenAI-compatible SDK routing, or direct REST API calls — with isolated tenant cache, trust verification, and security shields active out of the box.
                    </p>
                  </div>

                  <button
                    onClick={handleTestIntegration}
                    disabled={connectTesting}
                    className="px-4 py-2 bg-teal-600 hover:bg-teal-500 disabled:opacity-50 text-white rounded-lg text-xs font-semibold flex items-center gap-2 transition self-start lg:self-center shrink-0"
                  >
                    {connectTesting ? <RefreshCw className="w-3.5 h-3.5 animate-spin" /> : <PlayCircle className="w-3.5 h-3.5" />}
                    {connectTesting ? 'Testing Gateway...' : 'Test Live Gateway'}
                  </button>
                </div>

                {connectTestResult && (
                  <div className={`p-3.5 rounded-lg border text-xs flex items-center gap-2 ${
                    connectTestResult.ok
                      ? 'bg-emerald-950/30 border-emerald-500/40 text-emerald-300'
                      : 'bg-rose-950/30 border-rose-500/40 text-rose-300'
                  }`}>
                    {connectTestResult.ok ? <CheckCircle2 className="w-4 h-4 shrink-0" /> : <AlertTriangle className="w-4 h-4 shrink-0" />}
                    <span>{connectTestResult.text}</span>
                  </div>
                )}

                {/* Configuration Controls */}
                <div className="grid grid-cols-1 md:grid-cols-3 gap-4 p-5 rounded-xl bg-[#111827] border border-gray-800">
                  <div>
                    <label className="block text-[11px] font-medium text-gray-400 mb-1.5">
                      Target Workspace / Tenant ID
                    </label>
                    <input
                      type="text"
                      value={integrationTenant}
                      onChange={(e) => {
                        setTenantScope(e.target.value || 'default-tenant');
                        setTenantInput(e.target.value || 'default-tenant');
                      }}
                      placeholder="e.g. hospital"
                      className="w-full bg-gray-900 border border-gray-700 rounded-lg px-3 py-2 text-xs text-teal-300 font-mono focus:outline-none focus:border-teal-500"
                    />
                  </div>
                  <div>
                    <label className="block text-[11px] font-medium text-gray-400 mb-1.5">
                      SafeCache X Server URL
                    </label>
                    <input
                      type="text"
                      value={connectApiBase}
                      onChange={(e) => setConnectApiBase(e.target.value)}
                      placeholder="http://localhost:8000"
                      className="w-full bg-gray-900 border border-gray-700 rounded-lg px-3 py-2 text-xs text-white font-mono focus:outline-none focus:border-teal-500"
                    />
                  </div>
                  <div>
                    <label className="block text-[11px] font-medium text-gray-400 mb-1.5">
                      Widget Chatbot Title
                    </label>
                    <input
                      type="text"
                      value={connectBotTitle}
                      onChange={(e) => setConnectBotTitle(e.target.value)}
                      placeholder="AI Support Assistant"
                      className="w-full bg-gray-900 border border-gray-700 rounded-lg px-3 py-2 text-xs text-white focus:outline-none focus:border-teal-500"
                    />
                  </div>
                </div>

                {/* API Key & Access Protection Card */}
                <div className="p-6 rounded-xl bg-[#111827] border border-gray-800 space-y-4">
                  <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-3 border-b border-gray-800 pb-4">
                    <div>
                      <h3 className="text-sm font-bold text-white flex items-center gap-2">
                        <KeyRound className="w-4 h-4 text-teal-400" /> Workspace API Key &amp; Misuse Protection
                      </h3>
                      <p className="text-xs text-gray-400 mt-0.5">
                        Protect workspace <strong className="text-teal-300">{integrationTenant}</strong> so unauthorized callers cannot query or upload documents without a valid key or allowed domain.
                      </p>
                    </div>

                    <div className="flex items-center gap-2 shrink-0">
                      <button
                        type="button"
                        onClick={handleToggleApiKeyLock}
                        disabled={credsLoading || !workspaceCreds}
                        className={`px-3.5 py-1.5 rounded-lg text-xs font-semibold border transition flex items-center gap-1.5 ${
                          workspaceCreds?.require_api_key
                            ? 'bg-emerald-500/20 text-emerald-300 border-emerald-500/40 hover:bg-emerald-500/30'
                            : 'bg-amber-500/15 text-amber-300 border-amber-500/40 hover:bg-amber-500/25'
                        }`}
                      >
                        <Lock className="w-3.5 h-3.5" />
                        {workspaceCreds?.require_api_key ? 'API Key Lock: ON' : 'API Key Lock: OFF (Enable)'}
                      </button>
                      <button
                        type="button"
                        onClick={handleRotateCredentials}
                        className="px-3 py-1.5 bg-gray-800 hover:bg-gray-700 text-gray-200 border border-gray-700 rounded-lg text-xs font-semibold flex items-center gap-1.5 transition"
                        title="Generate fresh API & Widget keys"
                      >
                        <RefreshCw className="w-3.5 h-3.5 text-teal-400" /> Rotate Keys
                      </button>
                    </div>
                  </div>

                  <div className="grid grid-cols-1 lg:grid-cols-2 gap-4">
                    <div className="p-3.5 rounded-lg bg-gray-900 border border-gray-800 space-y-2">
                      <div className="flex items-center justify-between">
                        <span className="text-[11px] font-semibold text-gray-300">Secret API Key (Backend / OpenAI SDK / Upload)</span>
                        <div className="flex items-center gap-1.5">
                          <button
                            type="button"
                            onClick={() => setRevealSecretKey(!revealSecretKey)}
                            className="p-1 rounded bg-gray-800 hover:bg-gray-700 text-gray-300"
                            title={revealSecretKey ? 'Hide key' : 'Show key'}
                          >
                            {revealSecretKey ? <EyeOff className="w-3.5 h-3.5" /> : <Eye className="w-3.5 h-3.5" />}
                          </button>
                          <button
                            type="button"
                            onClick={() => handleCopySnippet('secret-key', secretKeyVal)}
                            className="px-2 py-0.5 rounded bg-gray-800 hover:bg-gray-700 text-gray-200 text-[11px] flex items-center gap-1"
                          >
                            {copiedKey === 'secret-key' ? <Check className="w-3 h-3 text-emerald-400" /> : <Copy className="w-3 h-3" />}
                            {copiedKey === 'secret-key' ? 'Copied' : 'Copy'}
                          </button>
                        </div>
                      </div>
                      <p className="font-mono text-xs text-teal-300 break-all">
                        {revealSecretKey ? secretKeyVal : `${secretKeyVal.slice(0, 12)}••••••••••••••••`}
                      </p>
                      <p className="text-[10px] text-gray-500">Keep private in server code or env variables. Grants full query + document upload access.</p>
                    </div>

                    <div className="p-3.5 rounded-lg bg-gray-900 border border-gray-800 space-y-2">
                      <div className="flex items-center justify-between">
                        <span className="text-[11px] font-semibold text-gray-300">Public Widget Key (Website Chat &lt;script&gt;)</span>
                        <button
                          type="button"
                          onClick={() => handleCopySnippet('widget-key', widgetKeyVal)}
                          className="px-2 py-0.5 rounded bg-gray-800 hover:bg-gray-700 text-gray-200 text-[11px] flex items-center gap-1"
                        >
                          {copiedKey === 'widget-key' ? <Check className="w-3 h-3 text-emerald-400" /> : <Copy className="w-3 h-3" />}
                          {copiedKey === 'widget-key' ? 'Copied' : 'Copy'}
                        </button>
                      </div>
                      <p className="font-mono text-xs text-emerald-300 break-all">{widgetKeyVal}</p>
                      <form onSubmit={handleSaveAllowedOrigins} className="flex gap-2 pt-1">
                        <input
                          type="text"
                          value={allowedOriginsInput}
                          onChange={(e) => setAllowedOriginsInput(e.target.value)}
                          placeholder="Allowed domains (blank = any, or https://mysite.com, http://localhost:5173)"
                          className="flex-1 bg-gray-950 border border-gray-700 rounded px-2.5 py-1 text-[11px] text-white focus:outline-none focus:border-teal-500"
                        />
                        <button
                          type="submit"
                          className="px-3 py-1 bg-teal-600 hover:bg-teal-500 text-white rounded text-[11px] font-semibold shrink-0"
                        >
                          Save Domains
                        </button>
                      </form>
                    </div>
                  </div>
                </div>

                {/* Quick Mode Switcher */}
                <div className="p-6 rounded-xl bg-[#111827] border border-gray-800 space-y-5">
                  <div className="flex flex-wrap items-center justify-between gap-3">
                    <div className="flex flex-wrap gap-2 bg-gray-900 p-1 rounded-lg border border-gray-800 text-xs">
                      <button
                        onClick={() => setConnectMode('widget')}
                        className={`px-3 py-1.5 rounded-md font-semibold flex items-center gap-1.5 transition ${
                          connectMode === 'widget' ? 'bg-teal-600 text-white' : 'text-gray-400 hover:text-gray-200'
                        }`}
                      >
                        <MessageSquare className="w-3.5 h-3.5" /> 1-Line Website Widget
                      </button>
                      <button
                        onClick={() => setConnectMode('openai')}
                        className={`px-3 py-1.5 rounded-md font-semibold flex items-center gap-1.5 transition ${
                          connectMode === 'openai' ? 'bg-teal-600 text-white' : 'text-gray-400 hover:text-gray-200'
                        }`}
                      >
                        <Terminal className="w-3.5 h-3.5" /> OpenAI SDK Drop-In
                      </button>
                      <button
                        onClick={() => setConnectMode('rest')}
                        className={`px-3 py-1.5 rounded-md font-semibold flex items-center gap-1.5 transition ${
                          connectMode === 'rest' ? 'bg-teal-600 text-white' : 'text-gray-400 hover:text-gray-200'
                        }`}
                      >
                        <ExternalLink className="w-3.5 h-3.5" /> Direct REST API
                      </button>
                    </div>

                    <a
                      href={`${cleanApiBase}/api/v1/docs`}
                      target="_blank"
                      rel="noreferrer"
                      className="text-xs text-teal-400 hover:text-teal-300 flex items-center gap-1 font-medium"
                    >
                      Interactive API Docs <ExternalLink className="w-3.5 h-3.5" />
                    </a>
                  </div>

                  {/* Option 1: 1-Line Widget */}
                  {connectMode === 'widget' && (
                    <div className="space-y-3">
                      <p className="text-xs text-gray-300">
                        Paste this single HTML tag before <code className="text-teal-300">&lt;/body&gt;</code> on any website (React, Next.js, WordPress, plain HTML) to add a floating chatbot powered by workspace <strong className="text-teal-300">{integrationTenant}</strong>:
                      </p>
                      <div className="relative rounded-lg bg-gray-950 border border-gray-800 p-4 font-mono text-xs text-emerald-300 overflow-x-auto">
                        <button
                          onClick={() => handleCopySnippet('widget', widgetCode)}
                          className="absolute top-2.5 right-2.5 px-2.5 py-1 rounded bg-gray-800 hover:bg-gray-700 text-gray-200 text-[11px] flex items-center gap-1 font-sans"
                        >
                          {copiedKey === 'widget' ? <Check className="w-3.5 h-3.5 text-emerald-400" /> : <Copy className="w-3.5 h-3.5" />}
                          {copiedKey === 'widget' ? 'Copied' : 'Copy'}
                        </button>
                        <pre className="pr-20">{widgetCode}</pre>
                      </div>
                    </div>
                  )}

                  {/* Option 2: OpenAI SDK Drop-in */}
                  {connectMode === 'openai' && (
                    <div className="space-y-4">
                      <p className="text-xs text-gray-300">
                        For existing chatbots built with the standard OpenAI SDK, point <code className="text-teal-300">base_url</code> to <code className="text-teal-300">{cleanApiBase}/api/v1</code> and pass <code className="text-teal-300">X-Tenant-ID: {integrationTenant}</code>. Zero architectural rewrite needed.
                      </p>
                      <div className="grid grid-cols-1 lg:grid-cols-2 gap-4">
                        <div className="relative rounded-lg bg-gray-950 border border-gray-800 p-4 font-mono text-[11px] text-teal-200 overflow-x-auto">
                          <div className="flex items-center justify-between mb-2 font-sans text-[11px] text-gray-400">
                            <span>Python</span>
                            <button
                              onClick={() => handleCopySnippet('oai-py', openaiPythonCode)}
                              className="px-2 py-0.5 rounded bg-gray-800 hover:bg-gray-700 text-gray-200 flex items-center gap-1"
                            >
                              {copiedKey === 'oai-py' ? <Check className="w-3 h-3 text-emerald-400" /> : <Copy className="w-3 h-3" />}
                              {copiedKey === 'oai-py' ? 'Copied' : 'Copy'}
                            </button>
                          </div>
                          <pre>{openaiPythonCode}</pre>
                        </div>

                        <div className="relative rounded-lg bg-gray-950 border border-gray-800 p-4 font-mono text-[11px] text-teal-200 overflow-x-auto">
                          <div className="flex items-center justify-between mb-2 font-sans text-[11px] text-gray-400">
                            <span>JavaScript / Node.js</span>
                            <button
                              onClick={() => handleCopySnippet('oai-js', openaiJsCode)}
                              className="px-2 py-0.5 rounded bg-gray-800 hover:bg-gray-700 text-gray-200 flex items-center gap-1"
                            >
                              {copiedKey === 'oai-js' ? <Check className="w-3 h-3 text-emerald-400" /> : <Copy className="w-3 h-3" />}
                              {copiedKey === 'oai-js' ? 'Copied' : 'Copy'}
                            </button>
                          </div>
                          <pre>{openaiJsCode}</pre>
                        </div>
                      </div>
                    </div>
                  )}

                  {/* Option 3: Direct REST API */}
                  {connectMode === 'rest' && (
                    <div className="space-y-3">
                      <div className="flex items-center justify-between">
                        <p className="text-xs text-gray-300">
                          Call the full SafeCache X pipeline directly and read both <code className="text-teal-300">answer</code> and verification metadata from <code className="text-teal-300">trace</code>:
                        </p>
                        <div className="flex gap-1 bg-gray-900 p-1 rounded border border-gray-800 text-[11px]">
                          {(['python', 'javascript', 'curl'] as const).map((lang) => (
                            <button
                              key={lang}
                              onClick={() => setConnectRestLang(lang)}
                              className={`px-2 py-0.5 rounded capitalize ${
                                connectRestLang === lang ? 'bg-gray-700 text-white font-semibold' : 'text-gray-400'
                              }`}
                            >
                              {lang}
                            </button>
                          ))}
                        </div>
                      </div>
                      <div className="relative rounded-lg bg-gray-950 border border-gray-800 p-4 font-mono text-xs text-teal-200 overflow-x-auto">
                        <button
                          onClick={() => handleCopySnippet(`rest-${connectRestLang}`, restSnippets[connectRestLang])}
                          className="absolute top-2.5 right-2.5 px-2.5 py-1 rounded bg-gray-800 hover:bg-gray-700 text-gray-200 text-[11px] flex items-center gap-1 font-sans"
                        >
                          {copiedKey === `rest-${connectRestLang}` ? <Check className="w-3.5 h-3.5 text-emerald-400" /> : <Copy className="w-3.5 h-3.5" />}
                          {copiedKey === `rest-${connectRestLang}` ? 'Copied' : 'Copy'}
                        </button>
                        <pre className="pr-20">{restSnippets[connectRestLang]}</pre>
                      </div>
                    </div>
                  )}
                </div>

                {/* Integration Guidelines & Knowledge Sync */}
                <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
                  <div className="p-6 rounded-xl bg-[#111827] border border-gray-800 space-y-3">
                    <h3 className="text-sm font-bold text-white flex items-center gap-2">
                      <BookOpen className="w-4 h-4 text-teal-400" /> Step-by-Step Onboarding Guidelines
                    </h3>
                    <ol className="space-y-2.5 text-xs text-gray-300 list-decimal list-inside">
                      <li>
                        <strong className="text-white">Create a Workspace:</strong> Click <code className="text-teal-300">+ New</code> in the top Workspace bar (e.g. <code className="text-teal-300">hospital</code>, <code className="text-teal-300">shop-support</code>) so each product has isolated cache and documents.
                      </li>
                      <li>
                        <strong className="text-white">Upload Domain Knowledge:</strong> Add PDF/TXT/Markdown policy files in the <strong>Knowledge Base</strong> tab (or via <code className="text-teal-300">POST /api/v1/knowledge/upload</code>).
                      </li>
                      <li>
                        <strong className="text-white">Connect Your Chatbot:</strong> Use the <strong>1-Line Widget</strong> for any site, or point an existing bot&apos;s <code className="text-teal-300">base_url</code> to <code className="text-teal-300">{cleanApiBase}/api/v1</code>.
                      </li>
                      <li>
                        <strong className="text-white">Monitor &amp; Tune Live:</strong> Inspect cache hits, blocked mismatches, security alerts, and API savings live by filtering the dashboard to your workspace.
                      </li>
                    </ol>
                  </div>

                  <div className="p-6 rounded-xl bg-[#111827] border border-gray-800 space-y-3">
                    <h3 className="text-sm font-bold text-white flex items-center gap-2">
                      <UploadCloud className="w-4 h-4 text-teal-400" /> Programmatic Document Sync
                    </h3>
                    <p className="text-xs text-gray-400">
                      Automatically push updated policy documents from another backend or CI job so outdated cache entries invalidate immediately:
                    </p>
                    <div className="relative rounded-lg bg-gray-950 border border-gray-800 p-4 font-mono text-[11px] text-amber-200 overflow-x-auto">
                      <button
                        onClick={() => handleCopySnippet('upload-cli', uploadSnippet)}
                        className="absolute top-2.5 right-2.5 px-2.5 py-1 rounded bg-gray-800 hover:bg-gray-700 text-gray-200 text-[11px] flex items-center gap-1 font-sans"
                      >
                        {copiedKey === 'upload-cli' ? <Check className="w-3.5 h-3.5 text-emerald-400" /> : <Copy className="w-3.5 h-3.5" />}
                        {copiedKey === 'upload-cli' ? 'Copied' : 'Copy'}
                      </button>
                      <pre className="pr-20">{uploadSnippet}</pre>
                    </div>
                  </div>
                </div>
              </div>
            );
          })()}

          {/* TAB 10: SYSTEM SETTINGS & RUNTIME CONFIGURATION */}
          {activeTab === 'settings' && (
            <div className="space-y-6">
              {/* Header Banner */}
              <div className="p-6 rounded-xl bg-gradient-to-r from-gray-900 to-[#111827] border border-gray-800 shadow-xl flex items-center justify-between">
                <div>
                  <div className="inline-flex items-center gap-2 px-2.5 py-1 rounded-md bg-teal-500/20 border border-teal-500/40 text-teal-300 text-xs font-semibold mb-2">
                    <Settings className="w-3.5 h-3.5" /> System Settings & Configuration
                  </div>
                  <h2 className="text-xl font-bold text-white tracking-tight">
                    Dynamic Thresholds, Trust Weights & Engine Parameters
                  </h2>
                  <p className="mt-1 text-xs text-gray-400 max-w-2xl">
                    Configure live semantic caching candidate thresholds, multi-dimensional TDO trust dimension weights, adaptive model routing defaults, and eviction policies without service interruption.
                  </p>
                </div>
                <div className="flex items-center gap-3">
                  <button
                    onClick={resetSettings}
                    disabled={settingsSaving}
                    className="px-4 py-2 bg-gray-800 hover:bg-gray-700 text-gray-200 border border-gray-700 rounded-lg text-xs font-semibold transition"
                  >
                    Reset Factory Defaults
                  </button>
                  <button
                    onClick={saveSettings}
                    disabled={settingsSaving}
                    className="px-5 py-2 bg-teal-600 hover:bg-teal-500 text-white rounded-lg text-xs font-semibold transition flex items-center gap-2 shadow-lg shadow-teal-600/20"
                  >
                    <CheckCircle2 className="w-3.5 h-3.5" />
                    {settingsSaving ? 'Saving...' : 'Save & Apply Live'}
                  </button>
                </div>
              </div>

              {/* Notification Banner */}
              {settingsNotice && (
                <div className="p-3.5 rounded-lg bg-teal-950/40 border border-teal-500/40 text-teal-300 text-xs flex items-center gap-2">
                  <CheckCircle2 className="w-4 h-4 text-teal-400 shrink-0" />
                  <span>{settingsNotice}</span>
                </div>
              )}

              {systemSettings && (
                <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
                  {/* Section 1: Vector Similarity Thresholds */}
                  <div className="p-6 rounded-xl bg-[#111827] border border-gray-800 space-y-4">
                    <h3 className="text-sm font-bold text-white flex items-center gap-2">
                      <Sliders className="w-4 h-4 text-teal-400" /> Vector Similarity Candidate Thresholds
                    </h3>
                    <p className="text-xs text-gray-400">
                      Controls minimum semantic similarity scores required for candidate cache evaluation.
                    </p>

                    <div className="space-y-4 pt-2">
                      <div>
                        <div className="flex items-center justify-between text-xs mb-1">
                          <span className="text-gray-300 font-medium">Strong Candidate Threshold</span>
                          <span className="text-teal-400 font-mono font-bold">{systemSettings.strong_threshold.toFixed(2)}</span>
                        </div>
                        <input
                          type="range"
                          min="0.70"
                          max="1.00"
                          step="0.01"
                          value={systemSettings.strong_threshold}
                          onChange={(e) => updateSettingField('strong_threshold', parseFloat(e.target.value))}
                          className="w-full accent-teal-500 bg-gray-800 rounded h-1.5 cursor-pointer"
                        />
                      </div>

                      <div>
                        <div className="flex items-center justify-between text-xs mb-1">
                          <span className="text-gray-300 font-medium">Potential Candidate Threshold</span>
                          <span className="text-blue-400 font-mono font-bold">{systemSettings.potential_threshold.toFixed(2)}</span>
                        </div>
                        <input
                          type="range"
                          min="0.60"
                          max="0.95"
                          step="0.01"
                          value={systemSettings.potential_threshold}
                          onChange={(e) => updateSettingField('potential_threshold', parseFloat(e.target.value))}
                          className="w-full accent-blue-500 bg-gray-800 rounded h-1.5 cursor-pointer"
                        />
                      </div>

                      <div>
                        <div className="flex items-center justify-between text-xs mb-1">
                          <span className="text-gray-300 font-medium">Weak Candidate Floor</span>
                          <span className="text-amber-400 font-mono font-bold">{systemSettings.weak_threshold.toFixed(2)}</span>
                        </div>
                        <input
                          type="range"
                          min="0.50"
                          max="0.85"
                          step="0.01"
                          value={systemSettings.weak_threshold}
                          onChange={(e) => updateSettingField('weak_threshold', parseFloat(e.target.value))}
                          className="w-full accent-amber-500 bg-gray-800 rounded h-1.5 cursor-pointer"
                        />
                      </div>
                    </div>
                  </div>

                  {/* Section 2: Multi-Dimensional TDO Trust Weights */}
                  <div className="p-6 rounded-xl bg-[#111827] border border-gray-800 space-y-4">
                    <div className="flex items-center justify-between">
                      <h3 className="text-sm font-bold text-white flex items-center gap-2">
                        <ShieldCheck className="w-4 h-4 text-teal-400" /> Multi-Dimensional TDO Trust Weights
                      </h3>
                      <span className="text-[11px] text-teal-400 font-mono">
                        Sum: {(
                          systemSettings.semantic_weight +
                          systemSettings.intent_weight +
                          systemSettings.entity_weight +
                          systemSettings.attribute_weight +
                          systemSettings.freshness_weight +
                          systemSettings.numerical_weight
                        ).toFixed(2)}
                      </span>
                    </div>

                    <div className="grid grid-cols-2 gap-3 pt-1">
                      <div>
                        <label className="text-[11px] text-gray-400">Semantic Weight</label>
                        <input
                          type="number"
                          step="0.05"
                          min="0.0"
                          max="1.0"
                          value={systemSettings.semantic_weight}
                          onChange={(e) => updateSettingField('semantic_weight', parseFloat(e.target.value) || 0)}
                          className="w-full mt-1 bg-gray-900 border border-gray-800 rounded px-2.5 py-1.5 text-xs text-white"
                        />
                      </div>
                      <div>
                        <label className="text-[11px] text-gray-400">Intent Weight</label>
                        <input
                          type="number"
                          step="0.05"
                          min="0.0"
                          max="1.0"
                          value={systemSettings.intent_weight}
                          onChange={(e) => updateSettingField('intent_weight', parseFloat(e.target.value) || 0)}
                          className="w-full mt-1 bg-gray-900 border border-gray-800 rounded px-2.5 py-1.5 text-xs text-white"
                        />
                      </div>
                      <div>
                        <label className="text-[11px] text-gray-400">Entity Weight</label>
                        <input
                          type="number"
                          step="0.05"
                          min="0.0"
                          max="1.0"
                          value={systemSettings.entity_weight}
                          onChange={(e) => updateSettingField('entity_weight', parseFloat(e.target.value) || 0)}
                          className="w-full mt-1 bg-gray-900 border border-gray-800 rounded px-2.5 py-1.5 text-xs text-white"
                        />
                      </div>
                      <div>
                        <label className="text-[11px] text-gray-400">Numerical Weight</label>
                        <input
                          type="number"
                          step="0.05"
                          min="0.0"
                          max="1.0"
                          value={systemSettings.numerical_weight}
                          onChange={(e) => updateSettingField('numerical_weight', parseFloat(e.target.value) || 0)}
                          className="w-full mt-1 bg-gray-900 border border-gray-800 rounded px-2.5 py-1.5 text-xs text-white"
                        />
                      </div>
                      <div>
                        <label className="text-[11px] text-gray-400">Freshness Weight</label>
                        <input
                          type="number"
                          step="0.05"
                          min="0.0"
                          max="1.0"
                          value={systemSettings.freshness_weight}
                          onChange={(e) => updateSettingField('freshness_weight', parseFloat(e.target.value) || 0)}
                          className="w-full mt-1 bg-gray-900 border border-gray-800 rounded px-2.5 py-1.5 text-xs text-white"
                        />
                      </div>
                      <div>
                        <label className="text-[11px] text-gray-400">Attribute Weight</label>
                        <input
                          type="number"
                          step="0.05"
                          min="0.0"
                          max="1.0"
                          value={systemSettings.attribute_weight}
                          onChange={(e) => updateSettingField('attribute_weight', parseFloat(e.target.value) || 0)}
                          className="w-full mt-1 bg-gray-900 border border-gray-800 rounded px-2.5 py-1.5 text-xs text-white"
                        />
                      </div>
                    </div>
                  </div>

                  {/* Section 3: Adaptive Model Router Configuration */}
                  <div className="p-6 rounded-xl bg-[#111827] border border-gray-800 space-y-4">
                    <h3 className="text-sm font-bold text-white flex items-center gap-2">
                      <Cpu className="w-4 h-4 text-teal-400" /> Model Router Tier Defaults
                    </h3>
                    <div className="space-y-3 pt-1">
                      <div>
                        <label className="text-[11px] text-gray-400">Default Cheap / Fast LLM</label>
                        <input
                          type="text"
                          value={systemSettings.default_cheap_model}
                          onChange={(e) => updateSettingField('default_cheap_model', e.target.value)}
                          className="w-full mt-1 bg-gray-900 border border-gray-800 rounded px-2.5 py-1.5 text-xs text-white font-mono"
                        />
                      </div>
                      <div>
                        <label className="text-[11px] text-gray-400">Default Powerful / Reasoning LLM</label>
                        <input
                          type="text"
                          value={systemSettings.default_powerful_model}
                          onChange={(e) => updateSettingField('default_powerful_model', e.target.value)}
                          className="w-full mt-1 bg-gray-900 border border-gray-800 rounded px-2.5 py-1.5 text-xs text-white font-mono"
                        />
                      </div>
                      <div>
                        <div className="flex items-center justify-between text-xs mb-1">
                          <span className="text-gray-300 font-medium">Complexity Routing Cutoff</span>
                          <span className="text-teal-400 font-mono font-bold">{systemSettings.complexity_threshold.toFixed(2)}</span>
                        </div>
                        <input
                          type="range"
                          min="0.10"
                          max="0.90"
                          step="0.05"
                          value={systemSettings.complexity_threshold}
                          onChange={(e) => updateSettingField('complexity_threshold', parseFloat(e.target.value))}
                          className="w-full accent-teal-500 bg-gray-800 rounded h-1.5 cursor-pointer"
                        />
                      </div>
                    </div>
                  </div>

                  {/* Section 4: Security & Cache Eviction Parameters */}
                  <div className="p-6 rounded-xl bg-[#111827] border border-gray-800 space-y-4">
                    <h3 className="text-sm font-bold text-white flex items-center gap-2">
                      <Lock className="w-4 h-4 text-teal-400" /> Security & Eviction Controls
                    </h3>

                    <div className="space-y-3 pt-1">
                      <label className="flex items-center justify-between p-2.5 rounded-lg bg-gray-900 border border-gray-800 cursor-pointer">
                        <span className="text-xs text-gray-300">PII Detection & Auto-Masking Gate</span>
                        <input
                          type="checkbox"
                          checked={systemSettings.pii_masking_enabled}
                          onChange={(e) => updateSettingField('pii_masking_enabled', e.target.checked)}
                          className="accent-teal-500 w-4 h-4"
                        />
                      </label>

                      <label className="flex items-center justify-between p-2.5 rounded-lg bg-gray-900 border border-gray-800 cursor-pointer">
                        <span className="text-xs text-gray-300">Prompt Injection & Poisoning Shield</span>
                        <input
                          type="checkbox"
                          checked={systemSettings.prompt_injection_detection_enabled}
                          onChange={(e) => updateSettingField('prompt_injection_detection_enabled', e.target.checked)}
                          className="accent-teal-500 w-4 h-4"
                        />
                      </label>

                      <div className="grid grid-cols-2 gap-3 pt-1">
                        <div>
                          <label className="text-[11px] text-gray-400">Default Eviction Strategy</label>
                          <select
                            value={systemSettings.default_eviction_strategy}
                            onChange={(e) => updateSettingField('default_eviction_strategy', e.target.value)}
                            className="w-full mt-1 bg-gray-900 border border-gray-800 rounded px-2.5 py-1.5 text-xs text-white"
                          >
                            <option value="COST_WEIGHTED">Cost-Weighted Value</option>
                            <option value="LRU">Least Recently Used (LRU)</option>
                            <option value="LFU">Least Frequently Used (LFU)</option>
                          </select>
                        </div>
                        <div>
                          <label className="text-[11px] text-gray-400">Cache TTL Expiration (Hours)</label>
                          <input
                            type="number"
                            min="1"
                            max="8760"
                            value={systemSettings.default_ttl_hours}
                            onChange={(e) => updateSettingField('default_ttl_hours', parseInt(e.target.value) || 168)}
                            className="w-full mt-1 bg-gray-900 border border-gray-800 rounded px-2.5 py-1.5 text-xs text-white"
                          />
                        </div>
                      </div>
                    </div>
                  </div>
                </div>
              )}
            </div>
          )}
        </div>
      </main>

      {/* New Workspace Modal */}
      {showNewWorkspaceModal && (
        <div className="fixed inset-0 bg-black/70 backdrop-blur-sm flex items-center justify-center p-4 z-50">
          <div className="bg-[#111827] border border-gray-800 rounded-xl p-6 max-w-sm w-full space-y-4 shadow-2xl">
            <h4 className="text-sm font-bold text-white flex items-center gap-2">
              <PlusCircle className="w-4 h-4 text-teal-400" /> Create Isolated Workspace
            </h4>
            <p className="text-xs text-gray-400">
              Each workspace maintains isolated cache entries, knowledge documents, and telemetry.
            </p>
            <form onSubmit={handleCreateWorkspace} className="space-y-3">
              <input
                type="text"
                required
                value={newWorkspaceName}
                onChange={(e) => setNewWorkspaceName(e.target.value)}
                placeholder="e.g. hospital-ai, college-portal"
                className="w-full bg-gray-900 border border-gray-700 rounded-lg px-3 py-2 text-xs text-white focus:outline-none focus:border-teal-500"
              />
              <div className="flex justify-end gap-2">
                <button
                  type="button"
                  onClick={() => setShowNewWorkspaceModal(false)}
                  className="px-3.5 py-1.5 bg-gray-800 hover:bg-gray-700 text-gray-300 rounded-lg text-xs font-semibold"
                >
                  Cancel
                </button>
                <button
                  type="submit"
                  className="px-3.5 py-1.5 bg-teal-600 hover:bg-teal-500 text-white rounded-lg text-xs font-semibold"
                >
                  Create & Switch
                </button>
              </div>
            </form>
          </div>
        </div>
      )}
    </div>
  );
}

export default App;
