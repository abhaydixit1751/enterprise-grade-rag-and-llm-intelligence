"use client";

import { useQuery } from "@tanstack/react-query";
import { analytics } from "@/lib/api";
import { useAuthStore } from "@/store/auth";
import { AreaChart, Area, XAxis, YAxis, Tooltip, ResponsiveContainer, CartesianGrid } from "recharts";
import { BarChart3, Brain, DollarSign, FileText, Loader2, MessageSquare, Zap } from "lucide-react";
import { formatDistanceToNow } from "date-fns";

function StatCard({ label, value, icon, sub }: { label: string; value: string | number; icon: React.ReactNode; sub?: string }) {
  return (
    <div className="bg-card border border-border rounded-xl p-5">
      <div className="flex items-start justify-between mb-3">
        <div className="text-muted-foreground">{icon}</div>
        <span className="text-xs text-muted-foreground">{sub}</span>
      </div>
      <div className="text-2xl font-bold">{value}</div>
      <div className="text-sm text-muted-foreground mt-0.5">{label}</div>
    </div>
  );
}

function SkeletonCard() {
  return <div className="skeleton h-28 rounded-xl" />;
}

export default function DashboardPage() {
  const { workspaceId } = useAuthStore();
  const wsId = workspaceId ?? "00000000-0000-0000-0000-000000000000";

  const { data: overview, isLoading: loadingOverview } = useQuery({
    queryKey: ["analytics-overview", wsId],
    queryFn: () => analytics.overview(wsId),
    enabled: !!wsId,
  });

  const { data: usage, isLoading: loadingUsage } = useQuery({
    queryKey: ["analytics-usage", wsId],
    queryFn: () => analytics.usage(wsId, 30),
    enabled: !!wsId,
  });

  const stats = [
    { label: "Documents", value: overview?.document_count ?? 0, icon: <FileText className="w-5 h-5" />, sub: "total indexed" },
    { label: "Total Chunks", value: (overview?.total_chunks ?? 0).toLocaleString(), icon: <BarChart3 className="w-5 h-5" />, sub: "indexed" },
    { label: "Conversations", value: overview?.conversation_count ?? 0, icon: <MessageSquare className="w-5 h-5" />, sub: "all time" },
    { label: "Agent Executions", value: overview?.agent_execution_count ?? 0, icon: <Brain className="w-5 h-5" />, sub: "all time" },
    { label: "Total Tokens", value: (overview?.total_tokens ?? 0).toLocaleString(), icon: <Zap className="w-5 h-5" />, sub: "consumed" },
    { label: "Total Cost", value: `$${(overview?.total_cost_usd ?? 0).toFixed(2)}`, icon: <DollarSign className="w-5 h-5" />, sub: "USD" },
  ];

  return (
    <div className="p-8">
      <div className="mb-8">
        <h1 className="text-2xl font-bold">Dashboard</h1>
        <p className="text-muted-foreground mt-1">Platform overview and usage metrics</p>
      </div>

      {/* Stats grid */}
      <div className="grid grid-cols-2 lg:grid-cols-3 xl:grid-cols-6 gap-4 mb-8">
        {loadingOverview
          ? Array.from({ length: 6 }).map((_, i) => <SkeletonCard key={i} />)
          : stats.map((s) => <StatCard key={s.label} {...s} />)
        }
      </div>

      {/* Usage chart */}
      <div className="bg-card border border-border rounded-xl p-6">
        <div className="flex items-center justify-between mb-6">
          <div>
            <h2 className="font-semibold">Token Usage — 30 Days</h2>
            <p className="text-sm text-muted-foreground">Daily token consumption</p>
          </div>
        </div>

        {loadingUsage ? (
          <div className="h-48 skeleton rounded-lg" />
        ) : usage && usage.length > 0 ? (
          <ResponsiveContainer width="100%" height={200}>
            <AreaChart data={usage}>
              <defs>
                <linearGradient id="colorTokens" x1="0" y1="0" x2="0" y2="1">
                  <stop offset="5%" stopColor="hsl(var(--primary))" stopOpacity={0.3} />
                  <stop offset="95%" stopColor="hsl(var(--primary))" stopOpacity={0} />
                </linearGradient>
              </defs>
              <CartesianGrid strokeDasharray="3 3" stroke="hsl(var(--border))" />
              <XAxis dataKey="day" tick={{ fontSize: 11 }} tickFormatter={(v: string) => v.slice(5)} />
              <YAxis tick={{ fontSize: 11 }} />
              <Tooltip formatter={(v: number) => [v.toLocaleString(), "Tokens"]} />
              <Area type="monotone" dataKey="tokens" stroke="hsl(var(--primary))" fill="url(#colorTokens)" strokeWidth={2} />
            </AreaChart>
          </ResponsiveContainer>
        ) : (
          <div className="h-48 flex items-center justify-center text-muted-foreground text-sm">
            No usage data yet. Start chatting to see metrics.
          </div>
        )}
      </div>
    </div>
  );
}
