"use client";

import { useState } from "react";
import { useQuery } from "@tanstack/react-query";
import { agents } from "@/lib/api";
import { useAuthStore } from "@/store/auth";
import { Brain, CheckCircle2, ChevronDown, ChevronRight, Clock, Loader2, XCircle } from "lucide-react";
import { formatDistanceToNow } from "date-fns";

function StatusIcon({ status }: { status: string }) {
  switch (status) {
    case "COMPLETED": return <CheckCircle2 className="w-4 h-4 text-green-500" />;
    case "RUNNING":   return <Loader2 className="w-4 h-4 text-yellow-500 animate-spin" />;
    case "FAILED":    return <XCircle className="w-4 h-4 text-red-500" />;
    default:          return <Clock className="w-4 h-4 text-muted-foreground" />;
  }
}

function ExecutionDetail({ executionId }: { executionId: string }) {
  const { data, isLoading } = useQuery({
    queryKey: ["agent-execution", executionId],
    queryFn: () => agents.getExecution(executionId),
  });

  if (isLoading) return <div className="p-4"><Loader2 className="w-4 h-4 animate-spin" /></div>;
  if (!data) return null;

  return (
    <div className="border-t border-border p-4 bg-muted/20">
      <div className="mb-3">
        <p className="text-xs text-muted-foreground">Final Answer</p>
        <p className="text-sm mt-1">{data.final_answer ?? "—"}</p>
      </div>
      <div>
        <p className="text-xs font-medium text-muted-foreground mb-2">EXECUTION STEPS</p>
        <div className="space-y-2">
          {data.steps?.map((step: {
            step_index: number; node_name: string; duration_ms?: number;
            tokens_used?: number; error?: string; output_summary?: string;
          }) => (
            <div key={step.step_index} className="flex gap-3 text-xs">
              <div className="w-5 h-5 rounded-full bg-primary/10 flex items-center justify-center text-primary font-mono flex-shrink-0">
                {step.step_index + 1}
              </div>
              <div className="flex-1">
                <div className="flex items-center gap-2">
                  <span className="font-medium font-mono">{step.node_name}</span>
                  {step.duration_ms && <span className="text-muted-foreground">{step.duration_ms}ms</span>}
                  {step.tokens_used && <span className="text-muted-foreground">{step.tokens_used} tok</span>}
                </div>
                {step.output_summary && (
                  <p className="text-muted-foreground mt-0.5 truncate">{step.output_summary}</p>
                )}
                {step.error && (
                  <p className="text-destructive mt-0.5">{step.error}</p>
                )}
              </div>
            </div>
          ))}
        </div>
      </div>
    </div>
  );
}

export default function AgentsPage() {
  const { workspaceId } = useAuthStore();
  const wsId = workspaceId ?? "00000000-0000-0000-0000-000000000000";
  const [expanded, setExpanded] = useState<string | null>(null);

  const { data: executions, isLoading } = useQuery({
    queryKey: ["agent-executions", wsId],
    queryFn: () => agents.listExecutions(wsId),
    refetchInterval: 10000,
  });

  return (
    <div className="p-8">
      <div className="mb-8">
        <h1 className="text-2xl font-bold">Agent Traces</h1>
        <p className="text-muted-foreground mt-1">Inspect LangGraph execution traces for every query</p>
      </div>

      <div className="bg-card border border-border rounded-xl overflow-hidden">
        {isLoading ? (
          <div className="p-8 space-y-3">
            {Array.from({ length: 5 }).map((_, i) => <div key={i} className="skeleton h-16 rounded-lg" />)}
          </div>
        ) : !executions?.length ? (
          <div className="p-16 text-center">
            <Brain className="w-10 h-10 text-muted-foreground mx-auto mb-3" />
            <p className="font-medium">No agent executions yet</p>
            <p className="text-sm text-muted-foreground">Start chatting to see agent traces</p>
          </div>
        ) : (
          <div>
            {executions.map((exec: {
              id: string; query: string; status: string;
              duration_ms?: number; total_tokens: number;
              total_cost_usd: number; llm_provider?: string; created_at: string;
            }) => (
              <div key={exec.id} className="border-b border-border last:border-0">
                <button
                  onClick={() => setExpanded(expanded === exec.id ? null : exec.id)}
                  className="w-full flex items-center gap-4 p-4 hover:bg-muted/30 transition-colors text-left"
                >
                  <StatusIcon status={exec.status} />
                  <div className="flex-1 min-w-0">
                    <p className="text-sm font-medium truncate">{exec.query}</p>
                    <div className="flex items-center gap-3 mt-0.5 text-xs text-muted-foreground">
                      {exec.duration_ms && <span>{exec.duration_ms}ms</span>}
                      <span>{exec.total_tokens.toLocaleString()} tokens</span>
                      <span>${exec.total_cost_usd.toFixed(4)}</span>
                      {exec.llm_provider && <span className="capitalize">{exec.llm_provider}</span>}
                      <span>{formatDistanceToNow(new Date(exec.created_at), { addSuffix: true })}</span>
                    </div>
                  </div>
                  {expanded === exec.id ? (
                    <ChevronDown className="w-4 h-4 text-muted-foreground" />
                  ) : (
                    <ChevronRight className="w-4 h-4 text-muted-foreground" />
                  )}
                </button>
                {expanded === exec.id && <ExecutionDetail executionId={exec.id} />}
              </div>
            ))}
          </div>
        )}
      </div>
    </div>
  );
}
