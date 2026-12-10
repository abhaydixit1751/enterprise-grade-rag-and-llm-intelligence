"""RAG orchestration service — wires the LangGraph agent to the API."""
from __future__ import annotations

import uuid
from typing import Any, AsyncGenerator, Dict, List, Optional

from app.services.llm_provider import get_llm_provider
from app.services.vector_store import get_vector_store


class RAGService:
    async def query(
        self,
        query: str,
        workspace_id: uuid.UUID,
        knowledge_base_ids: List[uuid.UUID],
        conversation_history: List[Dict[str, str]] = None,
        llm_provider: Optional[str] = None,
        llm_model: Optional[str] = None,
        temperature: float = 0.1,
    ) -> Dict[str, Any]:
        """Execute the agentic RAG pipeline and return a structured result."""
        from ai.graphs.rag_graph import build_rag_graph, RAGState

        graph = build_rag_graph()
        initial_state = RAGState(
            query=query,
            workspace_id=str(workspace_id),
            knowledge_base_ids=[str(k) for k in knowledge_base_ids],
            conversation_history=conversation_history or [],
            llm_provider=llm_provider,
            llm_model=llm_model,
            temperature=temperature,
            rewritten_query=None,
            subquestions=[],
            retrieved_chunks=[],
            reranked_chunks=[],
            tool_results=[],
            generated_response=None,
            citations=[],
            execution_steps=[],
            error=None,
            tokens_used=0,
            cost_usd=0.0,
        )

        try:
            final_state = await graph.ainvoke(initial_state)
            return {
                "answer": final_state.get("generated_response") or "I could not generate a response.",
                "citations": final_state.get("citations", []),
                "tokens_used": final_state.get("tokens_used", 0),
                "cost_usd": final_state.get("cost_usd", 0.0),
                "agent_execution_id": final_state.get("agent_execution_id"),
                "execution_steps": final_state.get("execution_steps", []),
            }
        except Exception as e:
            return {
                "answer": f"An error occurred while processing your query. Please try again.",
                "citations": [],
                "tokens_used": 0,
                "cost_usd": 0.0,
                "error": str(e),
            }

    async def stream_query(
        self,
        query: str,
        workspace_id: uuid.UUID,
        knowledge_base_ids: List[uuid.UUID],
        llm_provider: Optional[str] = None,
        llm_model: Optional[str] = None,
    ) -> AsyncGenerator[Dict[str, Any], None]:
        """Stream response chunks as server-sent events."""
        # First do retrieval synchronously
        vector_store = get_vector_store()
        retrieved = await vector_store.dense_search(
            workspace_id=str(workspace_id),
            query=query,
            top_k=10,
        )

        context = "\n\n".join(
            f"[Source {i+1}]: {chunk.get('content', '')}"
            for i, chunk in enumerate(retrieved[:5])
        )

        llm = get_llm_provider(llm_provider, llm_model)
        messages = [
            {"role": "system", "content": f"Answer based on the context:\n{context}"},
            {"role": "user", "content": query},
        ]

        yield {"type": "start", "query": query}

        full_content = ""
        async for token in llm.stream(messages):
            full_content += token
            yield {"type": "token", "content": token}

        yield {
            "type": "done",
            "citations": [
                {"document_id": str(c.get("document_id", "")), "excerpt": c.get("content", "")[:200]}
                for c in retrieved[:3]
            ],
        }


_rag_service: RAGService | None = None


def get_rag_service() -> RAGService:
    global _rag_service
    if _rag_service is None:
        _rag_service = RAGService()
    return _rag_service
