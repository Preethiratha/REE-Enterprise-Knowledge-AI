import math
import re
from collections import Counter
from typing import Any, Dict, List, Optional
import uuid

from qdrant_client import QdrantClient
from qdrant_client.http import models as qmodels
from fastapi import HTTPException, status

from app.core.config import get_settings


def _tokenize(text: str) -> List[str]:
    return re.findall(r"[a-z0-9]+", text.lower())


def build_sparse_vector(text: str) -> qmodels.SparseVector:
    """Deterministic lightweight sparse TF vector using hashed token indices."""
    tokens = _tokenize(text)
    if not tokens:
        return qmodels.SparseVector(indices=[0], values=[0.0])
    counts = Counter(tokens)
    total = len(tokens)
    index_map: Dict[int, float] = {}
    for tok, cnt in counts.items():
        idx = abs(hash(tok)) % 100000
        tf = 1.0 + math.log(cnt)
        index_map[idx] = index_map.get(idx, 0.0) + (tf / total)
    sorted_items = sorted(index_map.items())
    return qmodels.SparseVector(
        indices=[k for k, _ in sorted_items],
        values=[v for _, v in sorted_items],
    )


_LOCAL_QDRANT_CLIENT: Optional[QdrantClient] = None


class QdrantHybridStore:
    """Qdrant store supporting remote URL or embedded local path (dense + sparse RRF)."""

    def __init__(self) -> None:
        global _LOCAL_QDRANT_CLIENT
        self.settings = get_settings()
        if self.settings.QDRANT_URL and self.settings.QDRANT_URL.lower() != "local":
            self.client = QdrantClient(
                url=self.settings.QDRANT_URL,
                api_key=self.settings.QDRANT_API_KEY or None,
                timeout=30,
            )
        else:
            if _LOCAL_QDRANT_CLIENT is None:
                _LOCAL_QDRANT_CLIENT = QdrantClient(path=self.settings.QDRANT_LOCAL_PATH)
            self.client = _LOCAL_QDRANT_CLIENT
        self.collection = self.settings.QDRANT_COLLECTION_NAME

    def ensure_collection(self) -> None:
        collections = [c.name for c in self.client.get_collections().collections]
        if self.collection not in collections:
            self.client.create_collection(
                collection_name=self.collection,
                vectors_config={
                    "dense": qmodels.VectorParams(
                        size=self.settings.HF_EMBEDDING_DIM,
                        distance=qmodels.Distance.COSINE,
                    )
                },
                sparse_vectors_config={
                    "sparse": qmodels.SparseVectorParams()
                },
            )

    def upsert_chunks(
        self,
        workspace_id: str,
        document_id: str,
        filename: str,
        chunks: List[Dict[str, Any]],
        dense_vectors: List[List[float]],
    ) -> List[str]:
        self.ensure_collection()
        points: List[qmodels.PointStruct] = []
        point_ids: List[str] = []
        for chunk, dense in zip(chunks, dense_vectors):
            pid = str(uuid.uuid4())
            point_ids.append(pid)
            sparse = build_sparse_vector(chunk["content"])
            points.append(
                qmodels.PointStruct(
                    id=pid,
                    vector={"dense": dense, "sparse": sparse},
                    payload={
                        "workspace_id": workspace_id,
                        "document_id": document_id,
                        "filename": filename,
                        "chunk_id": chunk.get("chunk_id"),
                        "chunk_index": chunk["chunk_index"],
                        "page_number": chunk.get("page_number"),
                        "section_name": chunk.get("section_name"),
                        "content": chunk["content"],
                    },
                )
            )
        self.client.upsert(collection_name=self.collection, points=points)
        return point_ids

    def delete_document_vectors(self, workspace_id: str, document_id: str) -> None:
        self.client.delete(
            collection_name=self.collection,
            points_selector=qmodels.FilterSelector(
                filter=qmodels.Filter(
                    must=[
                        qmodels.FieldCondition(key="workspace_id", match=qmodels.MatchValue(value=workspace_id)),
                        qmodels.FieldCondition(key="document_id", match=qmodels.MatchValue(value=document_id)),
                    ]
                )
            ),
        )

    def search(
        self,
        workspace_id: str,
        query_text: str,
        query_dense: Optional[List[float]],
        mode: str = "hybrid",
        top_k: int = 5,
        document_id: Optional[str] = None,
    ) -> List[Dict[str, Any]]:
        must_conditions = [
            qmodels.FieldCondition(key="workspace_id", match=qmodels.MatchValue(value=workspace_id))
        ]
        if document_id:
            must_conditions.append(
                qmodels.FieldCondition(key="document_id", match=qmodels.MatchValue(value=document_id))
            )
        q_filter = qmodels.Filter(must=must_conditions)

        if mode == "semantic" and query_dense is not None:
            hits = self.client.query_points(
                collection_name=self.collection,
                query=query_dense,
                using="dense",
                query_filter=q_filter,
                limit=top_k,
            ).points
        elif mode == "keyword":
            sparse = build_sparse_vector(query_text)
            hits = self.client.query_points(
                collection_name=self.collection,
                query=sparse,
                using="sparse",
                query_filter=q_filter,
                limit=top_k,
            ).points
        else:
            # Hybrid search using Reciprocal Rank Fusion (RRF)
            sparse = build_sparse_vector(query_text)
            hits = self.client.query_points(
                collection_name=self.collection,
                prefetch=[
                    qmodels.Prefetch(query=query_dense, using="dense", limit=top_k * 2, filter=q_filter),
                    qmodels.Prefetch(query=sparse, using="sparse", limit=top_k * 2, filter=q_filter),
                ],
                query=qmodels.FusionQuery(fusion=qmodels.Fusion.RRF),
                limit=top_k,
            ).points

        return [
            {
                "point_id": str(h.id),
                "score": float(h.score or 0.0),
                "document_id": h.payload.get("document_id"),
                "filename": h.payload.get("filename"),
                "chunk_id": h.payload.get("chunk_id"),
                "page_number": h.payload.get("page_number"),
                "section_name": h.payload.get("section_name"),
                "content": h.payload.get("content", ""),
            }
            for h in hits
        ]
