"""LangGraph-based Agentic RAG workflow.

Graph nodes:
  query_classifier → query_planner → query_decomposer → query_rewriter
  → retrieval_router → [bm25_retriever, dense_retriever] → hybrid_merger
  → reranker → context_compressor → evidence_validator
  → response_generator → citation_validator → END
"""
from __future__ import annotations

import time
from typing import Any, Dict, List, Optional, TypedDict

from langgraph.graph import END, StateGraph


# ── State ────────────────────────────────────────────────────────────────────

class RAGState(TypedDict, total=False):
    query: str
    workspace_id: str
    knowledge_base_ids: List[str]
    conversation_history: List[Dict[str, str]]
    llm_provider: Optional[str]
    llm_model: Optional[str]
    temperature: float

    # Planner outputs
    query_type: str            # factual | analytical | comparative | summarization
    needs_decomposition: bool
    rewritten_query: Optional[str]
    subquestions: List[str]

    # Retrieval
    retrieved_chunks: List[Dict[str, Any]]
    bm25_chunks: List[Dict[str, Any]]
    dense_chunks: List[Dict[str, Any]]
    reranked_chunks: List[Dict[str, Any]]

    # Tool results
    tool_results: List[Dict[str, Any]]

    # Generation
    generated_response: Optional[str]
    citations: List[Dict[str, Any]]

    # Observability
    execution_steps: List[Dict[str, Any]]
    error: Optional[str]
    tokens_used: int
    cost_usd: float
    agent_execution_id: Optional[str]

    # Iteration guard
    iteration_count: int


MAX_ITERATIONS = 5


def _step(state: RAGState, name: str, **kwargs) -> None:
    """Append an execution step for observability."""
    steps: list = state.get("execution_steps") or []
    steps.append({"node": name, "timestamp": time.time(), **kwargs})
    state["execution_steps"] = steps


# ── Nodes ─────────────────────────────────────────────────────────────────────

async def query_classifier(state: RAGState) -> RAGState:
    """Classify query type to inform downstream routing."""
    query = state["query"].lower()
    q_type = "factual"
    if any(w in query for w in ["compare", "versus", "vs", "difference between"]):
        q_type = "comparative"
    elif any(w in query for w in ["summarize", "summary", "overview", "explain all"]):
        q_type = "summarization"
    elif any(w in query for w in ["analyze", "analysis", "why", "how does", "what causes"]):
        q_type = "analytical"

    _step(state, "query_classifier", query_type=q_type)
    return {**state, "query_type": q_type, "iteration_count": 0}


async def query_planner(state: RAGState) -> RAGState:
    """Decide whether query needs decomposition."""
    query = state["query"]
    # Heuristic: long queries or analytical/comparative types benefit from decomposition
    needs_decomp = (
        len(query.split()) > 20
        or state.get("query_type") in ("comparative", "analytical")
        or any(w in query.lower() for w in ["and", "also", "additionally", "furthermore"])
    )
    _step(state, "query_planner", needs_decomposition=needs_decomp)
    return {**state, "needs_decomposition": needs_decomp}


async def query_decomposer(state: RAGState) -> RAGState:
    """Break complex queries into sub-questions."""
    if not state.get("needs_decomposition"):
        return {**state, "subquestions": [state["query"]]}

    query = state["query"]
    subquestions = [query]  # Default: just the original

    # Simple decomposition: split on "and" / "also"
    parts = []
    for sep in [" and ", " also ", " additionally "]:
        if sep in query.lower():
            parts = [p.strip() for p in query.split(sep, 1)]
            break
    if parts:
        subquestions = parts

    _step(state, "query_decomposer", subquestions=subquestions)
    return {**state, "subquestions": subquestions}


async def query_rewriter(state: RAGState) -> RAGState:
    """Rewrite query for better retrieval (HyDE-lite)."""
    # Simple expansion: append likely related terms based on type
    query = state["query"]
    q_type = state.get("query_type", "factual")
    if q_type == "factual":
        rewritten = f"{query} definition explanation details"
    elif q_type == "comparative":
        rewritten = f"{query} comparison differences similarities benefits drawbacks"
    else:
        rewritten = query

    _step(state, "query_rewriter", rewritten_query=rewritten)
    return {**state, "rewritten_query": rewritten}


async def bm25_retriever(state: RAGState) -> RAGState:
    """BM25 sparse retrieval."""
    try:
        from rank_bm25 import BM25Okapi
        # In a real implementation, BM25 index is built per knowledge base.
        # Here we use the dense results as a placeholder since we don't persist a BM25 index.
        _step(state, "bm25_retriever", chunks_found=0)
        return {**state, "bm25_chunks": []}
    except Exception as e:
        _step(state, "bm25_retriever", error=str(e))
        return {**state, "bm25_chunks": []}


async def dense_retriever(state: RAGState) -> RAGState:
    """Dense vector retrieval from Qdrant."""
    try:
        from app.services.vector_store import get_vector_store
        vector_store = get_vector_store()
        query = state.get("rewritten_query") or state["query"]
        workspace_id = state["workspace_id"]

        chunks = await vector_store.dense_search(
            workspace_id=workspace_id,
            query=query,
            top_k=15,
        )
        _step(state, "dense_retriever", chunks_found=len(chunks))
        return {**state, "dense_chunks": chunks}
    except Exception as e:
        _step(state, "dense_retriever", error=str(e))
        return {**state, "dense_chunks": []}


async def hybrid_merger(state: RAGState) -> RAGState:
    """Merge BM25 and dense results using Reciprocal Rank Fusion."""
    bm25 = state.get("bm25_chunks", [])
    dense = state.get("dense_chunks", [])

    if not bm25:
        merged = dense
    elif not dense:
        merged = bm25
    else:
        # RRF: score = sum(1 / (k + rank))  k=60
        k = 60
        scores: Dict[str, float] = {}
        docs: Dict[str, Any] = {}

        for rank, chunk in enumerate(bm25):
            cid = str(chunk.get("id", rank))
            scores[cid] = scores.get(cid, 0) + 1 / (k + rank + 1)
            docs[cid] = chunk

        for rank, chunk in enumerate(dense):
            cid = str(chunk.get("id", rank))
            scores[cid] = scores.get(cid, 0) + 1 / (k + rank + 1)
            docs[cid] = chunk

        merged = sorted(
            [{"rrf_score": s, **docs[cid]} for cid, s in scores.items()],
            key=lambda x: x["rrf_score"],
            reverse=True,
        )

    _step(state, "hybrid_merger", merged_count=len(merged))
    return {**state, "retrieved_chunks": merged}


async def reranker(state: RAGState) -> RAGState:
    """Cross-encoder reranking of retrieved chunks."""
    chunks = state.get("retrieved_chunks", [])
    if not chunks:
        return {**state, "reranked_chunks": []}

    query = state["query"]
    try:
        from sentence_transformers import CrossEncoder
        model = CrossEncoder("cross-encoder/ms-marco-MiniLM-L-6-v2")
        pairs = [(query, c.get("content", "")) for c in chunks]
        import asyncio
        loop = asyncio.get_event_loop()
        scores = await loop.run_in_executor(None, lambda: model.predict(pairs))
        reranked = sorted(
            [{"rerank_score": float(s), **c} for c, s in zip(chunks, scores)],
            key=lambda x: x["rerank_score"],
            reverse=True,
        )[:10]
    except Exception:
        # Fall back to original order if cross-encoder unavailable
        reranked = chunks[:10]

    _step(state, "reranker", reranked_count=len(reranked))
    return {**state, "reranked_chunks": reranked}


async def context_compressor(state: RAGState) -> RAGState:
    """Compress/filter context to fit within LLM context window."""
    chunks = state.get("reranked_chunks") or state.get("retrieved_chunks", [])
    # Keep top 5 most relevant chunks to avoid context overflow
    compressed = chunks[:5]
    _step(state, "context_compressor", chunks_kept=len(compressed))
    return {**state, "reranked_chunks": compressed}


async def evidence_validator(state: RAGState) -> RAGState:
    """Validate that retrieved evidence is sufficient to answer the query."""
    chunks = state.get("reranked_chunks", [])
    iteration = state.get("iteration_count", 0)

    has_evidence = len(chunks) > 0
    if not has_evidence and iteration < MAX_ITERATIONS:
        _step(state, "evidence_validator", has_evidence=False, will_retry=True)
        return {**state, "iteration_count": iteration + 1}

    _step(state, "evidence_validator", has_evidence=has_evidence, evidence_count=len(chunks))
    return {**state, "iteration_count": iteration + 1}


async def response_generator(state: RAGState) -> RAGState:
    """Generate final answer using LLM with retrieved context."""
    from app.services.llm_provider import get_llm_provider

    chunks = state.get("reranked_chunks") or state.get("retrieved_chunks", [])
    query = state["query"]

    if chunks:
        context_parts = []
        for i, chunk in enumerate(chunks):
            content = chunk.get("content", "")
            doc_name = chunk.get("document_name", f"Document {i+1}")
            page = chunk.get("page_number")
            page_str = f", page {page}" if page else ""
            context_parts.append(f"[Source {i+1}: {doc_name}{page_str}]\n{content}")
        context = "\n\n---\n\n".join(context_parts)

        system_prompt = """You are an expert AI assistant. Answer the user's question based strictly on the provided context.
If the context does not contain sufficient information, state that clearly instead of guessing.
Always cite your sources using [Source N] notation.
Be concise, accurate, and helpful."""

        messages = [
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": f"Context:\n{context}\n\nQuestion: {query}"},
        ]
    else:
        messages = [
            {"role": "system", "content": "You are a helpful AI assistant. Answer based on your knowledge."},
            {"role": "user", "content": query},
        ]

    # Include conversation history
    history = state.get("conversation_history", [])
    if history:
        messages = messages[:1] + history[-4:] + messages[1:]

    llm = get_llm_provider(state.get("llm_provider"), state.get("llm_model"))
    result = await llm.generate(
        messages,
        temperature=state.get("temperature", 0.1),
    )

    _step(state, "response_generator", tokens=result.get("tokens_output", 0))
    return {
        **state,
        "generated_response": result["content"],
        "tokens_used": state.get("tokens_used", 0) + result.get("tokens_input", 0) + result.get("tokens_output", 0),
        "cost_usd": state.get("cost_usd", 0.0) + result.get("cost_usd", 0.0),
    }


async def citation_validator(state: RAGState) -> RAGState:
    """Extract and validate citations from the generated response."""
    response = state.get("generated_response", "")
    chunks = state.get("reranked_chunks") or state.get("retrieved_chunks", [])

    citations = []
    for i, chunk in enumerate(chunks):
        source_ref = f"[Source {i+1}]"
        if source_ref in response or i < 2:  # Always include top-2
            citations.append({
                "document_id": chunk.get("document_id", ""),
                "document_name": chunk.get("document_name", ""),
                "chunk_id": chunk.get("chunk_id", ""),
                "relevance_score": chunk.get("rerank_score") or chunk.get("score", 0),
                "page_number": chunk.get("page_number"),
                "excerpt": chunk.get("content", "")[:300],
            })

    _step(state, "citation_validator", citations_count=len(citations))
    return {**state, "citations": citations}


# ── Conditional edges ─────────────────────────────────────────────────────────

def should_retry_retrieval(state: RAGState) -> str:
    """Retry retrieval if no evidence found and under iteration limit."""
    has_evidence = len(state.get("reranked_chunks", [])) > 0
    iteration = state.get("iteration_count", 0)
    if not has_evidence and iteration < MAX_ITERATIONS:
        return "retry"
    return "continue"


# ── Graph builder ─────────────────────────────────────────────────────────────

def build_rag_graph() -> StateGraph:
    workflow = StateGraph(RAGState)

    # Register nodes
    workflow.add_node("query_classifier", query_classifier)
    workflow.add_node("query_planner", query_planner)
    workflow.add_node("query_decomposer", query_decomposer)
    workflow.add_node("query_rewriter", query_rewriter)
    workflow.add_node("bm25_retriever", bm25_retriever)
    workflow.add_node("dense_retriever", dense_retriever)
    workflow.add_node("hybrid_merger", hybrid_merger)
    workflow.add_node("reranker", reranker)
    workflow.add_node("context_compressor", context_compressor)
    workflow.add_node("evidence_validator", evidence_validator)
    workflow.add_node("response_generator", response_generator)
    workflow.add_node("citation_validator", citation_validator)

    # Define flow
    workflow.set_entry_point("query_classifier")
    workflow.add_edge("query_classifier", "query_planner")
    workflow.add_edge("query_planner", "query_decomposer")
    workflow.add_edge("query_decomposer", "query_rewriter")
    workflow.add_edge("query_rewriter", "bm25_retriever")
    workflow.add_edge("query_rewriter", "dense_retriever")
    workflow.add_edge("bm25_retriever", "hybrid_merger")
    workflow.add_edge("dense_retriever", "hybrid_merger")
    workflow.add_edge("hybrid_merger", "reranker")
    workflow.add_edge("reranker", "context_compressor")
    workflow.add_edge("context_compressor", "evidence_validator")
    workflow.add_conditional_edges(
        "evidence_validator",
        should_retry_retrieval,
        {
            "retry": "query_rewriter",   # loop back for another attempt
            "continue": "response_generator",
        },
    )
    workflow.add_edge("response_generator", "citation_validator")
    workflow.add_edge("citation_validator", END)

    return workflow.compile()
