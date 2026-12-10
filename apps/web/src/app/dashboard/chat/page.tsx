"use client";

import { useState, useRef, useEffect } from "react";
import { useQuery, useMutation } from "@tanstack/react-query";
import { chat, knowledgeBases, extractError } from "@/lib/api";
import { useAuthStore } from "@/store/auth";
import ReactMarkdown from "react-markdown";
import remarkGfm from "remark-gfm";
import {
  ArrowUp, Bot, ChevronDown, Loader2, MessageSquare, Plus, Sparkles, StopCircle,
  ThumbsDown, ThumbsUp, User
} from "lucide-react";
import { toast } from "sonner";
import { formatDistanceToNow } from "date-fns";

interface Citation {
  document_id: string;
  document_name: string;
  excerpt?: string;
  page_number?: number;
  relevance_score?: number;
}

interface Message {
  id?: string;
  role: "user" | "assistant";
  content: string;
  citations?: Citation[];
  latency_ms?: number;
  tokens_used?: number;
}

export default function ChatPage() {
  const { workspaceId } = useAuthStore();
  const wsId = workspaceId ?? "00000000-0000-0000-0000-000000000000";
  const [messages, setMessages] = useState<Message[]>([]);
  const [input, setInput] = useState("");
  const [conversationId, setConversationId] = useState<string | null>(null);
  const [selectedKBs, setSelectedKBs] = useState<string[]>([]);
  const [isStreaming, setIsStreaming] = useState(false);
  const messagesEndRef = useRef<HTMLDivElement>(null);
  const textareaRef = useRef<HTMLTextAreaElement>(null);

  const { data: conversations } = useQuery({
    queryKey: ["conversations", wsId],
    queryFn: () => chat.listConversations(wsId),
  });

  const { data: kbs } = useQuery({
    queryKey: ["knowledge-bases", wsId],
    queryFn: () => knowledgeBases.list(wsId),
  });

  const sendMutation = useMutation({
    mutationFn: (content: string) =>
      chat.complete({
        workspace_id: wsId,
        conversation_id: conversationId,
        knowledge_base_ids: selectedKBs,
        messages: [...messages, { role: "user", content }],
      }),
    onSuccess: (data) => {
      if (!conversationId) setConversationId(data.conversation_id);
      setMessages((prev) => [
        ...prev,
        {
          id: data.message_id,
          role: "assistant",
          content: data.content,
          citations: data.citations,
          latency_ms: data.latency_ms,
          tokens_used: data.tokens_used,
        },
      ]);
      setIsStreaming(false);
    },
    onError: (err) => {
      toast.error(extractError(err));
      setIsStreaming(false);
    },
  });

  const handleSend = () => {
    const content = input.trim();
    if (!content || isStreaming) return;
    setInput("");
    setIsStreaming(true);
    setMessages((prev) => [...prev, { role: "user", content }]);
    sendMutation.mutate(content);
  };

  const handleKeyDown = (e: React.KeyboardEvent<HTMLTextAreaElement>) => {
    if (e.key === "Enter" && !e.shiftKey) {
      e.preventDefault();
      handleSend();
    }
  };

  useEffect(() => {
    messagesEndRef.current?.scrollIntoView({ behavior: "smooth" });
  }, [messages]);

  // Auto-resize textarea
  useEffect(() => {
    const ta = textareaRef.current;
    if (ta) {
      ta.style.height = "auto";
      ta.style.height = `${Math.min(ta.scrollHeight, 200)}px`;
    }
  }, [input]);

  return (
    <div className="flex h-full">
      {/* Conversation sidebar */}
      <div className="w-64 border-r border-border flex flex-col">
        <div className="p-4 border-b border-border">
          <button
            onClick={() => { setConversationId(null); setMessages([]); }}
            className="w-full flex items-center gap-2 px-3 py-2 rounded-lg bg-primary text-primary-foreground text-sm font-medium hover:bg-primary/90 transition-colors"
          >
            <Plus className="w-4 h-4" /> New conversation
          </button>
        </div>

        {/* Knowledge base selector */}
        {kbs && kbs.length > 0 && (
          <div className="p-4 border-b border-border">
            <p className="text-xs font-medium text-muted-foreground mb-2">KNOWLEDGE BASES</p>
            <div className="space-y-1.5">
              {kbs.map((kb: { id: string; name: string }) => (
                <label key={kb.id} className="flex items-center gap-2 cursor-pointer">
                  <input
                    type="checkbox"
                    checked={selectedKBs.includes(kb.id)}
                    onChange={(e) =>
                      setSelectedKBs(e.target.checked ? [...selectedKBs, kb.id] : selectedKBs.filter((id) => id !== kb.id))
                    }
                    className="rounded border-border"
                  />
                  <span className="text-xs truncate">{kb.name}</span>
                </label>
              ))}
            </div>
          </div>
        )}

        {/* Conversations list */}
        <div className="flex-1 overflow-y-auto p-2 space-y-1">
          {conversations?.map((conv: { id: string; title?: string; created_at: string }) => (
            <button
              key={conv.id}
              onClick={async () => {
                const detail = await chat.getConversation(conv.id);
                setConversationId(conv.id);
                setMessages(detail.messages ?? []);
              }}
              className={`w-full text-left px-3 py-2 rounded-lg text-xs hover:bg-muted transition-colors truncate ${conversationId === conv.id ? "bg-muted font-medium" : ""}`}
            >
              {conv.title ?? "Untitled"}
            </button>
          ))}
        </div>
      </div>

      {/* Chat area */}
      <div className="flex-1 flex flex-col">
        {/* Messages */}
        <div className="flex-1 overflow-y-auto p-6 space-y-6">
          {messages.length === 0 && (
            <div className="flex flex-col items-center justify-center h-full text-center">
              <div className="w-14 h-14 rounded-2xl bg-primary/10 flex items-center justify-center mb-4">
                <Sparkles className="w-7 h-7 text-primary" />
              </div>
              <h2 className="text-xl font-semibold mb-2">Ask anything</h2>
              <p className="text-muted-foreground text-sm max-w-md">
                Ask questions across your document library. Select knowledge bases to focus the search.
              </p>
            </div>
          )}

          {messages.map((msg, i) => (
            <div key={i} className={`flex gap-3 ${msg.role === "user" ? "justify-end" : "justify-start"}`}>
              {msg.role === "assistant" && (
                <div className="w-8 h-8 rounded-full bg-primary/10 flex items-center justify-center flex-shrink-0 mt-0.5">
                  <Bot className="w-4 h-4 text-primary" />
                </div>
              )}

              <div className={`max-w-2xl ${msg.role === "user" ? "order-first" : ""}`}>
                <div
                  className={`p-4 rounded-2xl text-sm leading-relaxed ${
                    msg.role === "user"
                      ? "bg-primary text-primary-foreground rounded-br-sm"
                      : "bg-muted rounded-bl-sm"
                  } ${isStreaming && i === messages.length - 1 && msg.role === "assistant" ? "streaming-cursor" : ""}`}
                >
                  {msg.role === "assistant" ? (
                    <ReactMarkdown remarkPlugins={[remarkGfm]}>{msg.content}</ReactMarkdown>
                  ) : (
                    msg.content
                  )}
                </div>

                {/* Citations */}
                {msg.citations && msg.citations.length > 0 && (
                  <div className="mt-2 space-y-1">
                    {msg.citations.map((c, ci) => (
                      <div key={ci} className="text-xs text-muted-foreground bg-muted/50 rounded-lg px-3 py-1.5 flex items-center gap-2">
                        <span className="text-primary font-medium">[{ci + 1}]</span>
                        <span className="truncate">{c.document_name}</span>
                        {c.page_number && <span>p.{c.page_number}</span>}
                        {c.relevance_score && (
                          <span className="ml-auto font-mono">{(c.relevance_score * 100).toFixed(0)}%</span>
                        )}
                      </div>
                    ))}
                  </div>
                )}

                {/* Metadata */}
                {msg.role === "assistant" && (msg.latency_ms || msg.tokens_used) && (
                  <div className="mt-1 flex items-center gap-3 text-xs text-muted-foreground">
                    {msg.latency_ms && <span>{msg.latency_ms}ms</span>}
                    {msg.tokens_used && <span>{msg.tokens_used} tokens</span>}
                  </div>
                )}
              </div>

              {msg.role === "user" && (
                <div className="w-8 h-8 rounded-full bg-secondary flex items-center justify-center flex-shrink-0 mt-0.5">
                  <User className="w-4 h-4" />
                </div>
              )}
            </div>
          ))}

          {isStreaming && (
            <div className="flex gap-3">
              <div className="w-8 h-8 rounded-full bg-primary/10 flex items-center justify-center">
                <Bot className="w-4 h-4 text-primary" />
              </div>
              <div className="bg-muted rounded-2xl rounded-bl-sm p-4">
                <Loader2 className="w-4 h-4 animate-spin text-muted-foreground" />
              </div>
            </div>
          )}
          <div ref={messagesEndRef} />
        </div>

        {/* Input area */}
        <div className="p-4 border-t border-border">
          <div className="flex gap-3 items-end bg-muted rounded-2xl p-3">
            <textarea
              ref={textareaRef}
              value={input}
              onChange={(e) => setInput(e.target.value)}
              onKeyDown={handleKeyDown}
              placeholder="Ask a question across your documents..."
              rows={1}
              className="flex-1 bg-transparent resize-none text-sm focus:outline-none placeholder:text-muted-foreground leading-relaxed"
            />
            <button
              onClick={handleSend}
              disabled={!input.trim() || isStreaming}
              className="w-8 h-8 rounded-xl bg-primary text-primary-foreground flex items-center justify-center hover:bg-primary/90 disabled:opacity-50 transition-all flex-shrink-0"
            >
              {isStreaming ? <Loader2 className="w-4 h-4 animate-spin" /> : <ArrowUp className="w-4 h-4" />}
            </button>
          </div>
          <p className="text-xs text-muted-foreground text-center mt-2">
            Answers are grounded in your documents. Always verify important information.
          </p>
        </div>
      </div>
    </div>
  );
}
