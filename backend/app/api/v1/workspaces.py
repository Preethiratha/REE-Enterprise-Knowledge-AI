from typing import Optional
from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel, Field

from app.auth.supabase_auth import (
    AuthenticatedUser,
    get_current_user,
    get_supabase_admin,
    verify_workspace_access,
)

router = APIRouter(prefix="/workspaces", tags=["Workspaces"])


class WorkspaceCreate(BaseModel):
    name: str = Field(..., min_length=1, max_length=100)
    description: Optional[str] = Field(default=None, max_length=500)


class WorkspaceUpdate(BaseModel):
    name: str = Field(..., min_length=1, max_length=100)
    description: Optional[str] = Field(default=None, max_length=500)


@router.get("")
async def list_workspaces(user: AuthenticatedUser = Depends(get_current_user)):
    sb = get_supabase_admin()
    owned = sb.table("workspaces").select("*").eq("owner_id", user.user_id).execute()
    return {"workspaces": owned.data or []}


@router.post("", status_code=status.HTTP_201_CREATED)
async def create_workspace(
    payload: WorkspaceCreate,
    user: AuthenticatedUser = Depends(get_current_user),
):
    sb = get_supabase_admin()
    # Ensure profile exists for newly registered users before creating workspace
    sb.table("profiles").upsert(
        {"id": user.user_id, "email": user.email or f"{user.user_id}@user.local"},
        on_conflict="id",
    ).execute()
    res = (
        sb.table("workspaces")
        .insert(
            {
                "name": payload.name,
                "description": payload.description,
                "owner_id": user.user_id,
            }
        )
        .execute()
    )
    if not res.data:
        raise HTTPException(status_code=500, detail="Failed to create workspace.")
    return {"workspace": res.data[0]}


@router.patch("/{workspace_id}")
async def update_workspace(
    workspace_id: str,
    payload: WorkspaceUpdate,
    user: AuthenticatedUser = Depends(get_current_user),
):
    verify_workspace_access(workspace_id, user.user_id)
    sb = get_supabase_admin()
    # Ensure profile exists for newly registered users before creating workspace
    sb.table("profiles").upsert(
        {"id": user.user_id, "email": user.email or f"{user.user_id}@user.local"},
        on_conflict="id",
    ).execute()
    res = (
        sb.table("workspaces")
        .update({"name": payload.name, "description": payload.description})
        .eq("id", workspace_id)
        .eq("owner_id", user.user_id)
        .execute()
    )
    if not res.data:
        raise HTTPException(status_code=403, detail="Only workspace owners can rename a workspace.")
    return {"workspace": res.data[0]}


@router.delete("/{workspace_id}")
async def delete_workspace(
    workspace_id: str,
    user: AuthenticatedUser = Depends(get_current_user),
):
    verify_workspace_access(workspace_id, user.user_id)
    sb = get_supabase_admin()
    # Ensure profile exists for newly registered users before creating workspace
    sb.table("profiles").upsert(
        {"id": user.user_id, "email": user.email or f"{user.user_id}@user.local"},
        on_conflict="id",
    ).execute()
    res = (
        sb.table("workspaces")
        .delete()
        .eq("id", workspace_id)
        .eq("owner_id", user.user_id)
        .execute()
    )
    if not res.data:
        raise HTTPException(status_code=403, detail="Only workspace owners can delete a workspace.")
    return {"deleted": True, "workspace_id": workspace_id}


@router.get("/{workspace_id}/stats")
async def get_workspace_stats(
    workspace_id: str,
    user: AuthenticatedUser = Depends(get_current_user),
):
    verify_workspace_access(workspace_id, user.user_id)
    sb = get_supabase_admin()
    docs = (
        sb.table("documents")
        .select("id, filename, status, chunk_count, created_at")
        .eq("workspace_id", workspace_id)
        .order("created_at", desc=True)
        .execute()
    )
    doc_list = docs.data or []
    searches = (
        sb.table("search_history")
        .select("id", count="exact")
        .eq("workspace_id", workspace_id)
        .execute()
    )

    graph_entities = 0
    graph_relationships = 0
    try:
        from app.graph.neo4j_store import Neo4jKnowledgeGraph
        kg = Neo4jKnowledgeGraph()
        g = kg.get_workspace_graph(workspace_id, limit=300)
        graph_entities = len(g.get("nodes", []))
        graph_relationships = len(g.get("edges", []))
        kg.close()
    except Exception:
        pass

    return {
        "total_documents": len(doc_list),
        "indexed_documents": sum(1 for d in doc_list if d.get("status") == "indexed"),
        "total_chunks": sum(int(d.get("chunk_count") or 0) for d in doc_list),
        "total_searches": searches.count or 0,
        "graph_entities": graph_entities,
        "graph_relationships": graph_relationships,
        "recent_documents": doc_list[:5],
    }
