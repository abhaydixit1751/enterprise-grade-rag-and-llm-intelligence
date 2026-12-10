"use client";

import { useState } from "react";
import { useQuery } from "@tanstack/react-query";
import { analytics } from "@/lib/api";
import { useAuthStore } from "@/store/auth";
import {
  AreaChart, Area, BarChart, Bar, PieChart, Pie, Cell,
  XAxis, YAxis, Tooltip, ResponsiveContainer, CartesianGrid, Legend
} from "recharts";
import { BarChart3, DollarSign, Zap, Clock } from "lucide-react";

const COLORS = ["hsl(var(--chart-1))", "hsl(var(--chart-2))", "hsl(var(--chart-3))", "hsl(var(--chart-4))"];

export default function AnalyticsPage() {
  const { workspaceId } = useAuthStore();
  const wsId = workspaceId ?? "00000000-0000-0000-0000-000000000000";
  const [days, setDays] = useState(30);

  const { data: overview } = useQuery({
    queryKey: ["analytics-overview", wsId],
    queryFn: () => analytics.overview(wsId),
  });

  const { data: usage } = useQuery({
    queryKey: ["analytics-usage", wsId, days],
    queryFn: () => analytics.usage(wsId, days),
  });

  const { data: cost } = useQuery({
    queryKey: ["analytics-cost", wsId, days],
    queryFn: () => analytics.cost(wsId, days),
  });

  return (
    <div className="p-8">
      <div className="flex items-center justify-between mb-8">
        <div>
          <h1 className="text-2xl font-bold">Analytics</h1>
          <p className="text-muted-foreground mt-1">Usage metrics and cost breakdown</p>
        </div>
        <div className="flex gap-2">
          {[7, 14, 30, 90].map((d) => (
            <button
              key={d}
              onClick={() => setDays(d)}
              className={`px-3 py-1.5 rounded-lg text-sm transition-colors ${days === d ? "bg-primary text-primary-foreground" : "border border-border hover:bg-muted"}`}
            >
              {d}d
            </button>
          ))}
        </div>
      </div>

      {/* KPI cards */}
      <div className="grid grid-cols-2 lg:grid-cols-4 gap-4 mb-8">
        {[
          { label: "Total Tokens", value: (overview?.total_tokens ?? 0).toLocaleString(), icon: <Zap className="w-5 h-5" /> },
          { label: "Total Cost", value: `$${(overview?.total_cost_usd ?? 0).toFixed(4)}`, icon: <DollarSign className="w-5 h-5" /> },
          { label: "Avg Latency", value: `${(overview?.avg_latency_ms ?? 0).toFixed(0)}ms`, icon: <Clock className="w-5 h-5" /> },
          { label: "Conversations", value: overview?.conversation_count ?? 0, icon: <BarChart3 className="w-5 h-5" /> },
        ].map((kpi) => (
          <div key={kpi.label} className="bg-card border border-border rounded-xl p-5">
            <div className="text-muted-foreground mb-2">{kpi.icon}</div>
            <div className="text-2xl font-bold">{kpi.value}</div>
            <div className="text-sm text-muted-foreground">{kpi.label}</div>
          </div>
        ))}
      </div>

      <div className="grid lg:grid-cols-2 gap-6">
        {/* Token usage over time */}
        <div className="bg-card border border-border rounded-xl p-6">
          <h2 className="font-semibold mb-4">Token Usage</h2>
          {usage && usage.length > 0 ? (
            <ResponsiveContainer width="100%" height={200}>
              <AreaChart data={usage}>
                <defs>
                  <linearGradient id="tokGrad" x1="0" y1="0" x2="0" y2="1">
                    <stop offset="5%" stopColor="hsl(var(--chart-1))" stopOpacity={0.3} />
                    <stop offset="95%" stopColor="hsl(var(--chart-1))" stopOpacity={0} />
                  </linearGradient>
                </defs>
                <CartesianGrid strokeDasharray="3 3" stroke="hsl(var(--border))" />
                <XAxis dataKey="day" tick={{ fontSize: 10 }} tickFormatter={(v: string) => v.slice(5)} />
                <YAxis tick={{ fontSize: 10 }} />
                <Tooltip />
                <Area type="monotone" dataKey="tokens" stroke="hsl(var(--chart-1))" fill="url(#tokGrad)" strokeWidth={2} />
              </AreaChart>
            </ResponsiveContainer>
          ) : (
            <div className="h-48 flex items-center justify-center text-muted-foreground text-sm">No data yet</div>
          )}
        </div>

        {/* Cost by provider */}
        <div className="bg-card border border-border rounded-xl p-6">
          <h2 className="font-semibold mb-4">Cost by Provider</h2>
          {cost && cost.length > 0 ? (
            <ResponsiveContainer width="100%" height={200}>
              <PieChart>
                <Pie data={cost} dataKey="cost_usd" nameKey="provider" cx="50%" cy="50%" outerRadius={80} label={({ provider, percent }: { provider: string; percent: number }) => `${provider} ${(percent * 100).toFixed(0)}%`}>
                  {cost.map((_: unknown, i: number) => (
                    <Cell key={i} fill={COLORS[i % COLORS.length]} />
                  ))}
                </Pie>
                <Tooltip formatter={(v: number) => `$${v.toFixed(4)}`} />
              </PieChart>
            </ResponsiveContainer>
          ) : (
            <div className="h-48 flex items-center justify-center text-muted-foreground text-sm">No cost data yet</div>
          )}
        </div>

        {/* Request volume */}
        <div className="bg-card border border-border rounded-xl p-6">
          <h2 className="font-semibold mb-4">Request Volume</h2>
          {usage && usage.length > 0 ? (
            <ResponsiveContainer width="100%" height={200}>
              <BarChart data={usage}>
                <CartesianGrid strokeDasharray="3 3" stroke="hsl(var(--border))" />
                <XAxis dataKey="day" tick={{ fontSize: 10 }} tickFormatter={(v: string) => v.slice(5)} />
                <YAxis tick={{ fontSize: 10 }} />
                <Tooltip />
                <Bar dataKey="requests" fill="hsl(var(--chart-2))" radius={[2, 2, 0, 0]} />
              </BarChart>
            </ResponsiveContainer>
          ) : (
            <div className="h-48 flex items-center justify-center text-muted-foreground text-sm">No data yet</div>
          )}
        </div>

        {/* Daily cost */}
        <div className="bg-card border border-border rounded-xl p-6">
          <h2 className="font-semibold mb-4">Daily Cost (USD)</h2>
          {usage && usage.length > 0 ? (
            <ResponsiveContainer width="100%" height={200}>
              <AreaChart data={usage}>
                <defs>
                  <linearGradient id="costGrad" x1="0" y1="0" x2="0" y2="1">
                    <stop offset="5%" stopColor="hsl(var(--chart-3))" stopOpacity={0.3} />
                    <stop offset="95%" stopColor="hsl(var(--chart-3))" stopOpacity={0} />
                  </linearGradient>
                </defs>
                <CartesianGrid strokeDasharray="3 3" stroke="hsl(var(--border))" />
                <XAxis dataKey="day" tick={{ fontSize: 10 }} tickFormatter={(v: string) => v.slice(5)} />
                <YAxis tick={{ fontSize: 10 }} />
                <Tooltip formatter={(v: number) => `$${v.toFixed(4)}`} />
                <Area type="monotone" dataKey="cost" stroke="hsl(var(--chart-3))" fill="url(#costGrad)" strokeWidth={2} />
              </AreaChart>
            </ResponsiveContainer>
          ) : (
            <div className="h-48 flex items-center justify-center text-muted-foreground text-sm">No data yet</div>
          )}
        </div>
      </div>
    </div>
  );
}
