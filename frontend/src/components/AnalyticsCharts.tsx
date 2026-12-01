import React from 'react';
import {
  ResponsiveContainer,
  AreaChart,
  Area,
  BarChart,
  Bar,
  PieChart,
  Pie,
  Cell,
  XAxis,
  YAxis,
  CartesianGrid,
  Tooltip,
  Legend,
} from 'recharts';
import { SystemMetrics, CostAnalytics, SystemBenchmarkResult, TrustMetrics } from '../types';

const DARK_TOOLTIP_STYLE: React.CSSProperties = {
  backgroundColor: '#0F172A',
  border: '1px solid #1E293B',
  borderRadius: '0.5rem',
  fontSize: '11px',
  color: '#F1F5F9',
};

interface TrafficChartProps {
  metrics: SystemMetrics | null;
}

export const LiveTrafficChart: React.FC<TrafficChartProps> = ({ metrics }) => {
  const data = metrics?.hourly_traffic || [];
  if (data.length === 0) {
    return (
      <div className="h-56 flex items-center justify-center text-xs text-gray-500">
        Waiting for live traffic telemetry...
      </div>
    );
  }

  return (
    <div className="h-56 w-full">
      <ResponsiveContainer width="100%" height="100%">
        <AreaChart data={data} margin={{ top: 10, right: 12, left: -18, bottom: 0 }}>
          <defs>
            <linearGradient id="gradTotal" x1="0" y1="0" x2="0" y2="1">
              <stop offset="5%" stopColor="#6366F1" stopOpacity={0.45} />
              <stop offset="95%" stopColor="#6366F1" stopOpacity={0.02} />
            </linearGradient>
            <linearGradient id="gradHits" x1="0" y1="0" x2="0" y2="1">
              <stop offset="5%" stopColor="#14B8A6" stopOpacity={0.55} />
              <stop offset="95%" stopColor="#14B8A6" stopOpacity={0.02} />
            </linearGradient>
          </defs>
          <CartesianGrid strokeDasharray="3 3" stroke="#1F2937" vertical={false} />
          <XAxis dataKey="hour" tick={{ fill: '#9CA3AF', fontSize: 10 }} axisLine={false} tickLine={false} />
          <YAxis allowDecimals={false} tick={{ fill: '#9CA3AF', fontSize: 10 }} axisLine={false} tickLine={false} />
          <Tooltip contentStyle={DARK_TOOLTIP_STYLE} />
          <Legend wrapperStyle={{ fontSize: '11px', paddingTop: '6px' }} />
          <Area
            type="monotone"
            dataKey="requests"
            name="Total Requests"
            stroke="#818CF8"
            strokeWidth={2}
            fillOpacity={1}
            fill="url(#gradTotal)"
          />
          <Area
            type="monotone"
            dataKey="cache_hits"
            name="Cache Hits"
            stroke="#14B8A6"
            strokeWidth={2}
            fillOpacity={1}
            fill="url(#gradHits)"
          />
        </AreaChart>
      </ResponsiveContainer>
    </div>
  );
};

export const CacheEfficiencyDonut: React.FC<{ metrics: SystemMetrics | null }> = ({ metrics }) => {
  const hits = metrics?.cache_hits ?? 0;
  const wrongBlocked = metrics?.wrong_hits_detected ?? 0;
  const cleanMisses = Math.max(0, (metrics?.cache_misses ?? 0) - wrongBlocked);
  const total = hits + wrongBlocked + cleanMisses;

  const pieData =
    total > 0
      ? [
          { name: 'Valid Cache Hits', value: hits, color: '#14B8A6' },
          { name: 'Wrong Hits Intercepted', value: wrongBlocked, color: '#F59E0B' },
          { name: 'Fresh LLM Misses', value: cleanMisses, color: '#475569' },
        ].filter((d) => d.value > 0)
      : [{ name: 'No Queries Yet', value: 1, color: '#1E293B' }];

  return (
    <div className="relative h-56 w-full flex flex-col items-center justify-center">
      <ResponsiveContainer width="100%" height="100%">
        <PieChart>
          <Pie
            data={pieData}
            dataKey="value"
            nameKey="name"
            cx="50%"
            cy="46%"
            innerRadius={52}
            outerRadius={74}
            paddingAngle={total > 0 ? 3 : 0}
            stroke="none"
          >
            {pieData.map((entry, idx) => (
              <Cell key={idx} fill={entry.color} />
            ))}
          </Pie>
          <Tooltip contentStyle={DARK_TOOLTIP_STYLE} />
          <Legend wrapperStyle={{ fontSize: '10px' }} />
        </PieChart>
      </ResponsiveContainer>
      <div className="absolute top-[41%] left-1/2 -translate-x-1/2 -translate-y-1/2 text-center pointer-events-none">
        <p className="text-lg font-bold text-white leading-none">{metrics?.hit_rate_pct ?? 0}%</p>
        <p className="text-[9px] text-gray-400 uppercase tracking-wider mt-0.5">Hit Rate</p>
      </div>
    </div>
  );
};

export const TdoDecisionBarChart: React.FC<{ metrics: SystemMetrics | null }> = ({ metrics }) => {
  const dist = metrics?.decision_distribution || {};
  const data = [
    { name: 'SERVE', count: dist.SERVE || 0, fill: '#10B981' },
    { name: 'REVALIDATE', count: dist.REVALIDATE || 0, fill: '#F59E0B' },
    { name: 'REGENERATE', count: dist.REGENERATE || 0, fill: '#F43F5E' },
    { name: 'QUARANTINE', count: dist.QUARANTINE || 0, fill: '#A855F7' },
    { name: 'REJECT', count: dist.REJECT || 0, fill: '#EF4444' },
  ];

  return (
    <div className="h-52 w-full">
      <ResponsiveContainer width="100%" height="100%">
        <BarChart data={data} margin={{ top: 8, right: 12, left: -20, bottom: 0 }}>
          <CartesianGrid strokeDasharray="3 3" stroke="#1F2937" vertical={false} />
          <XAxis dataKey="name" tick={{ fill: '#9CA3AF', fontSize: 10 }} axisLine={false} tickLine={false} />
          <YAxis allowDecimals={false} tick={{ fill: '#9CA3AF', fontSize: 10 }} axisLine={false} tickLine={false} />
          <Tooltip contentStyle={DARK_TOOLTIP_STYLE} cursor={{ fill: 'rgba(255,255,255,0.04)' }} />
          <Bar dataKey="count" name="Decisions" radius={[6, 6, 0, 0]}>
            {data.map((entry, index) => (
              <Cell key={index} fill={entry.fill} />
            ))}
          </Bar>
        </BarChart>
      </ResponsiveContainer>
    </div>
  );
};

export const ModelRoutingVisualChart: React.FC<{ metrics: SystemMetrics | null }> = ({ metrics }) => {
  const dist = metrics?.model_routing_distribution || {};
  const entries = Object.entries(dist).map(([model, count]) => ({
    model: model.length > 20 ? model.slice(0, 18) + '..' : model,
    fullModel: model,
    count,
  }));

  if (entries.length === 0) {
    return (
      <div className="h-52 flex items-center justify-center text-xs text-gray-500">
        No model routing data yet. Run queries in AI Playground.
      </div>
    );
  }

  const COLORS = ['#14B8A6', '#6366F1', '#A855F7', '#3B82F6', '#F59E0B'];

  return (
    <div className="h-52 w-full">
      <ResponsiveContainer width="100%" height="100%">
        <BarChart data={entries} layout="vertical" margin={{ top: 6, right: 18, left: 10, bottom: 0 }}>
          <CartesianGrid strokeDasharray="3 3" stroke="#1F2937" horizontal={false} />
          <XAxis type="number" allowDecimals={false} tick={{ fill: '#9CA3AF', fontSize: 10 }} axisLine={false} tickLine={false} />
          <YAxis type="category" dataKey="model" width={120} tick={{ fill: '#D1D5DB', fontSize: 10 }} axisLine={false} tickLine={false} />
          <Tooltip
            contentStyle={DARK_TOOLTIP_STYLE}
            formatter={(value: any) => [`${value} queries`, 'Handled']}
            cursor={{ fill: 'rgba(255,255,255,0.04)' }}
          />
          <Bar dataKey="count" radius={[0, 6, 6, 0]} barSize={18}>
            {entries.map((_, i) => (
              <Cell key={i} fill={COLORS[i % COLORS.length]} />
            ))}
          </Bar>
        </BarChart>
      </ResponsiveContainer>
    </div>
  );
};

export const CostSavingsComparisonChart: React.FC<{ cost: CostAnalytics | null }> = ({ cost }) => {
  const data = [
    {
      name: 'Un-cached Baseline',
      amount: Number((cost?.counterfactual_cost ?? 0).toFixed(5)),
      fill: '#64748B',
    },
    {
      name: 'Actual SafeCache X Cost',
      amount: Number((cost?.actual_operational_cost ?? 0).toFixed(5)),
      fill: '#3B82F6',
    },
    {
      name: 'Net Dollar Savings',
      amount: Number((cost?.net_savings ?? 0).toFixed(5)),
      fill: '#10B981',
    },
  ];

  return (
    <div className="h-60 w-full">
      <ResponsiveContainer width="100%" height="100%">
        <BarChart data={data} margin={{ top: 10, right: 16, left: 0, bottom: 0 }}>
          <CartesianGrid strokeDasharray="3 3" stroke="#1F2937" vertical={false} />
          <XAxis dataKey="name" tick={{ fill: '#9CA3AF', fontSize: 10 }} axisLine={false} tickLine={false} />
          <YAxis tick={{ fill: '#9CA3AF', fontSize: 10 }} axisLine={false} tickLine={false} tickFormatter={(v) => `$${v}`} />
          <Tooltip
            contentStyle={DARK_TOOLTIP_STYLE}
            formatter={(val: any) => [`$${Number(val).toFixed(5)}`, 'USD']}
            cursor={{ fill: 'rgba(255,255,255,0.04)' }}
          />
          <Bar dataKey="amount" radius={[6, 6, 0, 0]} barSize={46}>
            {data.map((entry, idx) => (
              <Cell key={idx} fill={entry.fill} />
            ))}
          </Bar>
        </BarChart>
      </ResponsiveContainer>
    </div>
  );
};

export const ExpenseBreakdownPieChart: React.FC<{ cost: CostAnalytics | null }> = ({ cost }) => {
  const b = cost?.cost_breakdown;
  const raw = [
    { name: 'LLM Generation', value: b?.llm_generation_cost ?? 0, color: '#8B5CF6' },
    { name: 'Vector Embeddings', value: b?.vector_embedding_cost ?? 0, color: '#14B8A6' },
    { name: 'ChromaDB Retrieval', value: b?.chroma_retrieval_cost ?? 0, color: '#3B82F6' },
    { name: 'Trust Verification', value: b?.trust_verification_cost ?? 0, color: '#F59E0B' },
  ];
  const nonZero = raw.filter((r) => r.value > 0);
  const data = nonZero.length > 0 ? nonZero : [{ name: 'No Cost Records', value: 1, color: '#1E293B' }];

  return (
    <div className="h-60 w-full">
      <ResponsiveContainer width="100%" height="100%">
        <PieChart>
          <Pie
            data={data}
            dataKey="value"
            nameKey="name"
            cx="50%"
            cy="46%"
            innerRadius={48}
            outerRadius={76}
            paddingAngle={nonZero.length > 0 ? 3 : 0}
            stroke="none"
          >
            {data.map((entry, i) => (
              <Cell key={i} fill={entry.color} />
            ))}
          </Pie>
          <Tooltip
            contentStyle={DARK_TOOLTIP_STYLE}
            formatter={(val: any) => [nonZero.length > 0 ? `$${Number(val).toFixed(5)}` : '$0', 'Spend']}
          />
          <Legend wrapperStyle={{ fontSize: '10px' }} />
        </PieChart>
      </ResponsiveContainer>
    </div>
  );
};

export const BenchmarkComparisonChart: React.FC<{ comparison: SystemBenchmarkResult[] }> = ({ comparison }) => {
  const data = comparison.map((c) => ({
    system: c.system_name.includes('SafeCache')
      ? 'SafeCache X'
      : c.system_name.includes('Pure Semantic')
      ? 'Pure Semantic Cache'
      : 'No-Cache Baseline',
    accuracy: c.accuracy_pct,
    costSaved: c.cost_reduction_pct,
    wrongRate: c.incorrect_answer_rate_pct,
  }));

  return (
    <div className="h-64 w-full">
      <ResponsiveContainer width="100%" height="100%">
        <BarChart data={data} margin={{ top: 10, right: 20, left: -12, bottom: 0 }}>
          <CartesianGrid strokeDasharray="3 3" stroke="#1F2937" vertical={false} />
          <XAxis dataKey="system" tick={{ fill: '#D1D5DB', fontSize: 11 }} axisLine={false} tickLine={false} />
          <YAxis domain={[0, 100]} tick={{ fill: '#9CA3AF', fontSize: 10 }} axisLine={false} tickLine={false} unit="%" />
          <Tooltip contentStyle={DARK_TOOLTIP_STYLE} cursor={{ fill: 'rgba(255,255,255,0.04)' }} />
          <Legend wrapperStyle={{ fontSize: '11px', paddingTop: '8px' }} />
          <Bar dataKey="accuracy" name="Accuracy (%)" fill="#10B981" radius={[5, 5, 0, 0]} />
          <Bar dataKey="costSaved" name="Cost Reduction (%)" fill="#14B8A6" radius={[5, 5, 0, 0]} />
          <Bar dataKey="wrongRate" name="Wrong Answer Rate (%)" fill="#F43F5E" radius={[5, 5, 0, 0]} />
        </BarChart>
      </ResponsiveContainer>
    </div>
  );
};

export const TrustVerdictProgressBar: React.FC<{ metrics: TrustMetrics | null }> = ({ metrics }) => {
  const valid = metrics?.valid_cache_hits ?? 0;
  const wrong = metrics?.wrong_cache_candidates_detected ?? 0;
  const reval = metrics?.revalidated_candidates ?? 0;
  const quar = metrics?.quarantined_entries ?? 0;
  const total = Math.max(1, valid + wrong + reval + quar);

  const segments = [
    { label: 'Valid SERVE', value: valid, pct: (valid / total) * 100, color: 'bg-emerald-500', text: 'text-emerald-400' },
    { label: 'Revalidated', value: reval, pct: (reval / total) * 100, color: 'bg-amber-500', text: 'text-amber-400' },
    { label: 'Wrong Intercepted', value: wrong, pct: (wrong / total) * 100, color: 'bg-rose-500', text: 'text-rose-400' },
    { label: 'Quarantined', value: quar, pct: (quar / total) * 100, color: 'bg-purple-500', text: 'text-purple-400' },
  ];

  return (
    <div className="p-5 rounded-xl bg-[#111827] border border-gray-800 space-y-3">
      <div className="flex items-center justify-between">
        <span className="text-xs font-bold text-white">Trust Verification Distribution Spectrum</span>
        <span className="text-[11px] text-gray-400 font-mono">{valid + wrong + reval + quar} evaluated</span>
      </div>
      <div className="w-full h-3 bg-gray-900 rounded-full overflow-hidden flex border border-gray-800">
        {segments.map(
          (seg, i) =>
            seg.pct > 0 && (
              <div
                key={i}
                className={`${seg.color} h-full transition-all duration-500`}
                style={{ width: `${seg.pct}%` }}
                title={`${seg.label}: ${seg.value}`}
              />
            )
        )}
      </div>
      <div className="flex flex-wrap gap-4 text-[11px]">
        {segments.map((seg, i) => (
          <div key={i} className="flex items-center gap-1.5">
            <span className={`w-2.5 h-2.5 rounded-sm ${seg.color}`} />
            <span className="text-gray-400">{seg.label}:</span>
            <span className={`font-bold ${seg.text}`}>{seg.value}</span>
          </div>
        ))}
      </div>
    </div>
  );
};
