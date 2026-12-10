"use client";

import { motion } from "framer-motion";
import Link from "next/link";
import { ArrowRight, Brain, Database, FileText, Lock, MessageSquare, Search, Shield, Sparkles, Zap } from "lucide-react";

const features = [
  {
    icon: <FileText className="w-6 h-6" />,
    title: "Multimodal Ingestion",
    description: "Process PDFs, Word docs, spreadsheets, images, and scanned documents with OCR — all indexed automatically.",
  },
  {
    icon: <Brain className="w-6 h-6" />,
    title: "Agentic RAG",
    description: "LangGraph-powered agent that classifies, decomposes, retrieves, reranks, and validates before answering.",
  },
  {
    icon: <Search className="w-6 h-6" />,
    title: "Hybrid Retrieval",
    description: "BM25 sparse search combined with dense vector retrieval and cross-encoder reranking for maximum accuracy.",
  },
  {
    icon: <MessageSquare className="w-6 h-6" />,
    title: "Streaming Chat",
    description: "Real-time streaming responses with source citations, confidence scores, and agent execution traces.",
  },
  {
    icon: <Database className="w-6 h-6" />,
    title: "Knowledge Bases",
    description: "Organize documents into configurable knowledge bases with per-KB retrieval settings.",
  },
  {
    icon: <Shield className="w-6 h-6" />,
    title: "Enterprise Security",
    description: "JWT auth, RBAC, tenant isolation, audit logs, and strict prompt injection defenses.",
  },
  {
    icon: <Zap className="w-6 h-6" />,
    title: "LLMOps Stack",
    description: "Langfuse tracing, RAGAS evaluation, Prometheus metrics, Grafana dashboards built in.",
  },
  {
    icon: <Lock className="w-6 h-6" />,
    title: "Provider Agnostic",
    description: "OpenAI, Anthropic, Gemini, and Ollama support with automatic fallback and cost tracking.",
  },
];

const stats = [
  { label: "Supported Formats", value: "10+" },
  { label: "Agent Graph Nodes", value: "15" },
  { label: "Retrieval Strategies", value: "5" },
  { label: "LLM Providers", value: "4" },
];

const pricing = [
  {
    name: "Starter",
    price: "$49",
    per: "/month",
    description: "For small teams getting started.",
    features: ["5 users", "10GB storage", "50K queries/month", "3 knowledge bases", "Email support"],
    cta: "Start free trial",
    highlight: false,
  },
  {
    name: "Professional",
    price: "$199",
    per: "/month",
    description: "For growing organizations.",
    features: ["25 users", "100GB storage", "500K queries/month", "Unlimited knowledge bases", "Priority support", "RAGAS evaluation", "Agent traces"],
    cta: "Start free trial",
    highlight: true,
  },
  {
    name: "Enterprise",
    price: "Custom",
    per: "",
    description: "For large-scale deployments.",
    features: ["Unlimited users", "Unlimited storage", "Unlimited queries", "Custom models", "Dedicated support", "On-premise option", "SSO & SAML", "SLA guarantee"],
    cta: "Contact sales",
    highlight: false,
  },
];

export default function LandingPage() {
  return (
    <div className="min-h-screen bg-background">
      {/* Nav */}
      <nav className="fixed top-0 left-0 right-0 z-50 border-b border-border/40 bg-background/80 backdrop-blur-md">
        <div className="max-w-7xl mx-auto px-6 h-16 flex items-center justify-between">
          <div className="flex items-center gap-2">
            <Sparkles className="w-6 h-6 text-primary" />
            <span className="font-semibold text-lg">Enterprise RAG</span>
          </div>
          <div className="hidden md:flex items-center gap-6 text-sm text-muted-foreground">
            <a href="#features" className="hover:text-foreground transition-colors">Features</a>
            <a href="#pricing" className="hover:text-foreground transition-colors">Pricing</a>
            <a href="#faq" className="hover:text-foreground transition-colors">FAQ</a>
          </div>
          <div className="flex items-center gap-3">
            <Link href="/auth/login" className="text-sm text-muted-foreground hover:text-foreground transition-colors">
              Sign in
            </Link>
            <Link href="/auth/register" className="text-sm bg-primary text-primary-foreground px-4 py-2 rounded-md hover:bg-primary/90 transition-colors">
              Get started
            </Link>
          </div>
        </div>
      </nav>

      {/* Hero */}
      <section className="pt-32 pb-20 px-6">
        <div className="max-w-4xl mx-auto text-center">
          <motion.div
            initial={{ opacity: 0, y: 20 }}
            animate={{ opacity: 1, y: 0 }}
            transition={{ duration: 0.5 }}
          >
            <div className="inline-flex items-center gap-2 px-3 py-1 rounded-full border border-primary/30 bg-primary/10 text-primary text-sm font-medium mb-6">
              <Sparkles className="w-3.5 h-3.5" />
              Agentic RAG Platform
            </div>
            <h1 className="text-5xl md:text-6xl font-bold tracking-tight mb-6 bg-gradient-to-br from-foreground to-foreground/60 bg-clip-text text-transparent">
              Your enterprise knowledge,<br /> intelligently retrieved
            </h1>
            <p className="text-xl text-muted-foreground mb-8 max-w-2xl mx-auto leading-relaxed">
              Upload documents across any format. Ask complex questions. Get accurate, cited answers powered by a stateful LangGraph agent with hybrid retrieval.
            </p>
            <div className="flex items-center justify-center gap-4">
              <Link href="/auth/register" className="inline-flex items-center gap-2 bg-primary text-primary-foreground px-6 py-3 rounded-lg font-medium hover:bg-primary/90 transition-all">
                Start for free <ArrowRight className="w-4 h-4" />
              </Link>
              <Link href="/auth/login" className="inline-flex items-center gap-2 border border-border px-6 py-3 rounded-lg font-medium hover:bg-muted transition-all">
                Sign in
              </Link>
            </div>
          </motion.div>
        </div>
      </section>

      {/* Stats */}
      <section className="py-12 px-6 border-y border-border/40">
        <div className="max-w-4xl mx-auto grid grid-cols-2 md:grid-cols-4 gap-8">
          {stats.map((s, i) => (
            <motion.div
              key={s.label}
              initial={{ opacity: 0, y: 10 }}
              animate={{ opacity: 1, y: 0 }}
              transition={{ delay: i * 0.1 }}
              className="text-center"
            >
              <div className="text-3xl font-bold text-primary">{s.value}</div>
              <div className="text-sm text-muted-foreground mt-1">{s.label}</div>
            </motion.div>
          ))}
        </div>
      </section>

      {/* Features */}
      <section id="features" className="py-24 px-6">
        <div className="max-w-6xl mx-auto">
          <div className="text-center mb-16">
            <h2 className="text-3xl font-bold mb-4">Everything you need for enterprise AI</h2>
            <p className="text-muted-foreground text-lg max-w-2xl mx-auto">
              A production-grade platform built for teams that need reliable, scalable, and observable AI.
            </p>
          </div>
          <div className="grid md:grid-cols-2 lg:grid-cols-4 gap-6">
            {features.map((f, i) => (
              <motion.div
                key={f.title}
                initial={{ opacity: 0, y: 20 }}
                whileInView={{ opacity: 1, y: 0 }}
                viewport={{ once: true }}
                transition={{ delay: i * 0.05 }}
                className="p-6 rounded-xl border border-border bg-card hover:border-primary/40 transition-colors group"
              >
                <div className="w-10 h-10 rounded-lg bg-primary/10 flex items-center justify-center text-primary mb-4 group-hover:bg-primary group-hover:text-primary-foreground transition-colors">
                  {f.icon}
                </div>
                <h3 className="font-semibold mb-2">{f.title}</h3>
                <p className="text-sm text-muted-foreground leading-relaxed">{f.description}</p>
              </motion.div>
            ))}
          </div>
        </div>
      </section>

      {/* Architecture diagram */}
      <section className="py-24 px-6 bg-muted/30">
        <div className="max-w-4xl mx-auto text-center">
          <h2 className="text-3xl font-bold mb-4">Agentic RAG Workflow</h2>
          <p className="text-muted-foreground mb-12">
            A stateful LangGraph graph with 15 nodes intelligently orchestrates retrieval and generation.
          </p>
          <div className="p-8 bg-card border border-border rounded-2xl text-left font-mono text-xs text-muted-foreground overflow-x-auto">
            <pre>{`Query Input
  └─► Query Classifier (factual | analytical | comparative | summarization)
        └─► Query Planner (needs decomposition?)
              └─► Query Decomposer (sub-questions)
                    └─► Query Rewriter (HyDE expansion)
                          ├─► BM25 Sparse Retriever
                          └─► Dense Vector Retriever (Qdrant)
                                └─► Hybrid Merger (RRF fusion)
                                      └─► Cross-Encoder Reranker
                                            └─► Context Compressor
                                                  └─► Evidence Validator
                                                        ├─► [retry] ──► Query Rewriter
                                                        └─► Response Generator (LLM)
                                                              └─► Citation Validator
                                                                    └─► Final Answer`}</pre>
          </div>
        </div>
      </section>

      {/* Pricing */}
      <section id="pricing" className="py-24 px-6">
        <div className="max-w-5xl mx-auto">
          <div className="text-center mb-16">
            <h2 className="text-3xl font-bold mb-4">Simple, transparent pricing</h2>
            <p className="text-muted-foreground">Start free, scale as you grow.</p>
          </div>
          <div className="grid md:grid-cols-3 gap-8">
            {pricing.map((plan, i) => (
              <motion.div
                key={plan.name}
                initial={{ opacity: 0, y: 20 }}
                whileInView={{ opacity: 1, y: 0 }}
                viewport={{ once: true }}
                transition={{ delay: i * 0.1 }}
                className={`p-8 rounded-2xl border ${plan.highlight ? "border-primary bg-primary/5 shadow-lg shadow-primary/10" : "border-border bg-card"}`}
              >
                <div className="mb-6">
                  <h3 className="font-semibold text-lg mb-1">{plan.name}</h3>
                  <div className="flex items-baseline gap-1">
                    <span className="text-4xl font-bold">{plan.price}</span>
                    <span className="text-muted-foreground">{plan.per}</span>
                  </div>
                  <p className="text-sm text-muted-foreground mt-2">{plan.description}</p>
                </div>
                <ul className="space-y-3 mb-8">
                  {plan.features.map((f) => (
                    <li key={f} className="flex items-center gap-2 text-sm">
                      <div className="w-4 h-4 rounded-full bg-primary/20 flex items-center justify-center">
                        <div className="w-1.5 h-1.5 rounded-full bg-primary" />
                      </div>
                      {f}
                    </li>
                  ))}
                </ul>
                <Link
                  href="/auth/register"
                  className={`block text-center py-2.5 rounded-lg font-medium transition-colors ${plan.highlight ? "bg-primary text-primary-foreground hover:bg-primary/90" : "border border-border hover:bg-muted"}`}
                >
                  {plan.cta}
                </Link>
              </motion.div>
            ))}
          </div>
        </div>
      </section>

      {/* FAQ */}
      <section id="faq" className="py-24 px-6 bg-muted/30">
        <div className="max-w-2xl mx-auto">
          <h2 className="text-3xl font-bold text-center mb-12">Frequently asked questions</h2>
          <div className="space-y-6">
            {[
              { q: "What file formats are supported?", a: "PDF, DOCX, TXT, Markdown, CSV, XLSX, PNG, JPG, JPEG, and WEBP. Scanned documents use Tesseract OCR." },
              { q: "Which LLM providers are supported?", a: "OpenAI, Anthropic, Google Gemini, and Ollama for local inference. Add your API key in settings." },
              { q: "How is tenant isolation enforced?", a: "Every retrieval and tool call is filtered by workspace_id at the query level. Cross-tenant access is architecturally prevented." },
              { q: "Can I run this on-premise?", a: "Yes. The full stack runs with Docker Compose. Kubernetes Helm charts are also provided for production deployments." },
              { q: "What evaluation metrics are available?", a: "RAGAS faithfulness, answer relevancy, context precision/recall, and DeepEval hallucination detection." },
            ].map(({ q, a }) => (
              <div key={q} className="p-6 rounded-xl bg-card border border-border">
                <h3 className="font-medium mb-2">{q}</h3>
                <p className="text-sm text-muted-foreground leading-relaxed">{a}</p>
              </div>
            ))}
          </div>
        </div>
      </section>

      {/* Footer */}
      <footer className="py-12 px-6 border-t border-border">
        <div className="max-w-6xl mx-auto flex flex-col md:flex-row items-center justify-between gap-4">
          <div className="flex items-center gap-2">
            <Sparkles className="w-5 h-5 text-primary" />
            <span className="font-semibold">Enterprise RAG Platform</span>
          </div>
          <p className="text-sm text-muted-foreground">
            Built with Next.js, FastAPI, LangGraph, and ♥
          </p>
          <div className="flex items-center gap-4 text-sm text-muted-foreground">
            <Link href="/auth/login" className="hover:text-foreground">Sign in</Link>
            <Link href="/auth/register" className="hover:text-foreground">Sign up</Link>
          </div>
        </div>
      </footer>
    </div>
  );
}
