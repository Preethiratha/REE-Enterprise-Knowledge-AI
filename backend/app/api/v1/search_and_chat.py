import time
from typing import Optional
from fastapi import APIRouter, Depends
from pydantic import BaseModel, Field

from app.ai.rag_pipeline import generate_grounded_answer
from app.auth.supabase_auth import (
    AuthenticatedUser,
    get_current_user,
    get_supabase_admin,
    verify_workspace_access,
)
from app.graph.neo4j_store import Neo4jKnowledgeGraph
from app.retrieval.qdrant_store import QdrantHybridStore
from app.services.hf_client import HuggingFaceInferenceClient

router = APIRouter(tags=["Search & RAG"])


class SearchRequest(BaseModel):
    workspace_id: str
    query: str = Field(..., min_length=1, max_length=1000)
    mode: str = Field(default="hybrid", pattern="^(semantic|keyword|hybrid)$")
    top_k: int = Field(default=5, ge=1, le=20)
    document_id: Optional[str] = None


class ChatRequest(BaseModel):
    workspace_id: str
    question: str = Field(..., min_length=1, max_length=2000)
    mode: str = Field(default="hybrid_rag", pattern="^(standard_rag|hybrid_rag|graph_rag)$")
    top_k: int = Field(default=5, ge=1, le=15)
    document_id: Optional[str] = None


@router.post("/search")
async def hybrid_search(
    payload: SearchRequest,
    user: AuthenticatedUser = Depends(get_current_user),
):
    verify_workspace_access(payload.workspace_id, user.user_id)
    start = time.perf_counter()

    query_dense = None
    if payload.mode in ("semantic", "hybrid"):
        hf = HuggingFaceInferenceClient()
        query_dense = (await hf.embed_texts([payload.query]))[0]

    qdrant = QdrantHybridStore()
    results = qdrant.search(
        workspace_id=payload.workspace_id,
        query_text=payload.query,
        query_dense=query_dense,
        mode=payload.mode,
        top_k=payload.top_k,
        document_id=payload.document_id,
    )
    elapsed_ms = int((time.perf_counter() - start) * 1000)

    try:
        sb = get_supabase_admin()
        sb.table("search_history").insert(
            {
                "workspace_id": payload.workspace_id,
                "user_id": user.user_id,
                "query": payload.query,
                "search_mode": payload.mode,
                "result_count": len(results),
                "execution_time_ms": elapsed_ms,
            }
        ).execute()
    except Exception:
        pass

    return {
        "query": payload.query,
        "mode": payload.mode,
        "execution_time_ms": elapsed_ms,
        "results": results,
    }


@router.post("/chat")
async def rag_chat(
    payload: ChatRequest,
    user: AuthenticatedUser = Depends(get_current_user),
):
    verify_workspace_access(payload.workspace_id, user.user_id)
    start = time.perf_counter()

    hf = HuggingFaceInferenceClient()
    query_dense = (await hf.embed_texts([payload.question]))[0]

    retrieval_mode = "semantic" if payload.mode == "standard_rag" else "hybrid"
    qdrant = QdrantHybridStore()
    evidence = qdrant.search(
        workspace_id=payload.workspace_id,
        query_text=payload.question,
        query_dense=query_dense,
        mode=retrieval_mode,
        top_k=payload.top_k,
        document_id=payload.document_id,
    )

    graph_facts = []
    if payload.mode == "graph_rag":
        # Extract candidate entity terms from question
        terms = [w.strip("?.,!") for w in payload.question.split() if len(w) > 3]
        try:
            graph_facts = Neo4jKnowledgeGraph().query_related_subgraph(
                workspace_id=payload.workspace_id,
                entity_names=terms,
                limit=15,
            )
        except Exception:
            graph_facts = []

    result = await generate_grounded_answer(
        question=payload.question,
        evidence=evidence,
        graph_facts=graph_facts,
    )
    elapsed_ms = int((time.perf_counter() - start) * 1000)

    return {
        "mode": payload.mode,
        "latency_ms": elapsed_ms,
        "answer": result["answer"],
        "citations": result["citations"],
        "graph_facts": result["graph_facts"],
        "evidence_count": len(evidence),
    }
