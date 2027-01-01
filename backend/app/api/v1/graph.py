from fastapi import APIRouter, Depends, Query
from pydantic import BaseModel
from typing import List, Dict

from app.auth.supabase_auth import AuthenticatedUser, get_current_user, verify_workspace_access
from app.graph.neo4j_store import Neo4jKnowledgeGraph

router = APIRouter(prefix="/graph", tags=["Knowledge Graph"])


class GraphUpsertRequest(BaseModel):
    workspace_id: str
    document_id: str
    filename: str
    entities: List[Dict[str, str]]
    relationships: List[Dict[str, str]]


@router.get("/{workspace_id}")
async def get_knowledge_graph(
    workspace_id: str,
    limit: int = Query(default=100, ge=1, le=300),
    user: AuthenticatedUser = Depends(get_current_user),
):
    verify_workspace_access(workspace_id, user.user_id)
    kg = Neo4jKnowledgeGraph()
    try:
        data = kg.get_workspace_graph(workspace_id=workspace_id, limit=limit)
        return data
    finally:
        kg.close()


@router.post("/upsert")
async def upsert_graph_entities(
    payload: GraphUpsertRequest,
    user: AuthenticatedUser = Depends(get_current_user),
):
    verify_workspace_access(payload.workspace_id, user.user_id)
    kg = Neo4jKnowledgeGraph()
    try:
        stats = kg.upsert_document_graph(
            workspace_id=payload.workspace_id,
            document_id=payload.document_id,
            filename=payload.filename,
            entities=payload.entities,
            relationships=payload.relationships,
        )
        return {"status": "ok", **stats}
    finally:
        kg.close()
