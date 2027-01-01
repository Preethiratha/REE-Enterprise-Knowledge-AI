import json
import re
from typing import List
from fastapi import APIRouter, Depends, File, Form, HTTPException, UploadFile, status

from app.auth.supabase_auth import (
    AuthenticatedUser,
    get_current_user,
    get_supabase_admin,
    verify_workspace_access,
)
from app.core.config import get_settings
from app.document_processing.extractor import extract_and_chunk
from app.graph.neo4j_store import Neo4jKnowledgeGraph
from app.retrieval.qdrant_store import QdrantHybridStore
from app.services.hf_client import HuggingFaceInferenceClient

router = APIRouter(prefix="/documents", tags=["Documents"])

ALLOWED_EXTENSIONS = {"pdf", "txt", "md", "docx", "csv"}


@router.get("/{workspace_id}")
async def list_documents(
    workspace_id: str,
    user: AuthenticatedUser = Depends(get_current_user),
):
    verify_workspace_access(workspace_id, user.user_id)
    sb = get_supabase_admin()
    res = (
        sb.table("documents")
        .select("*")
        .eq("workspace_id", workspace_id)
        .order("created_at", desc=True)
        .execute()
    )
    return {"documents": res.data or []}


@router.post("/upload", status_code=status.HTTP_201_CREATED)
async def upload_and_index_document(
    workspace_id: str = Form(...),
    file: UploadFile = File(...),
    user: AuthenticatedUser = Depends(get_current_user),
):
    verify_workspace_access(workspace_id, user.user_id)
    settings = get_settings()

    filename = file.filename or "untitled.txt"
    ext = filename.rsplit(".", 1)[-1].lower() if "." in filename else ""
    if ext not in ALLOWED_EXTENSIONS:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Unsupported file type '.{ext}'. Allowed: {sorted(ALLOWED_EXTENSIONS)}",
        )

    raw_bytes = await file.read()
    max_bytes = settings.MAX_UPLOAD_SIZE_MB * 1024 * 1024
    if len(raw_bytes) > max_bytes:
        raise HTTPException(
            status_code=status.HTTP_413_REQUEST_ENTITY_TOO_LARGE,
            detail=f"File exceeds {settings.MAX_UPLOAD_SIZE_MB} MB limit.",
        )

    extraction = extract_and_chunk(
        raw_bytes=raw_bytes,
        filename=filename,
        file_type=ext,
        chunk_size=settings.DEFAULT_CHUNK_SIZE,
        chunk_overlap=settings.DEFAULT_CHUNK_OVERLAP,
    )

    sb = get_supabase_admin()
    storage_path = f"{workspace_id}/{extraction.content_hash}_{filename}"

    # Check duplicate
    dup = (
        sb.table("documents")
        .select("id")
        .eq("workspace_id", workspace_id)
        .eq("content_hash", extraction.content_hash)
        .execute()
    )
    if dup.data:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Duplicate document already exists in this workspace.",
        )

    doc_status = "ocr_required" if extraction.ocr_required else "processing"
    doc_res = (
        sb.table("documents")
        .insert(
            {
                "workspace_id": workspace_id,
                "user_id": user.user_id,
                "filename": filename,
                "file_type": ext,
                "file_size_bytes": len(raw_bytes),
                "storage_path": storage_path,
                "content_hash": extraction.content_hash,
                "page_count": extraction.page_count,
                "status": doc_status,
                "chunk_count": len(extraction.chunks),
            }
        )
        .execute()
    )
    doc = doc_res.data[0]
    document_id = doc["id"]

    if extraction.ocr_required:
        return {
            "document": doc,
            "message": "Scanned PDF detected with no extractable text. OCR is required.",
        }

    # Embed & index into Qdrant
    hf = HuggingFaceInferenceClient()
    texts = [c.content for c in extraction.chunks]
    embeddings = await hf.embed_texts(texts)

    chunk_records = [
        {
            "chunk_index": c.chunk_index,
            "content": c.content,
            "page_number": c.page_number,
            "section_name": c.section_name,
        }
        for c in extraction.chunks
    ]
    qdrant = QdrantHybridStore()
    point_ids = qdrant.upsert_chunks(
        workspace_id=workspace_id,
        document_id=document_id,
        filename=filename,
        chunks=chunk_records,
        dense_vectors=embeddings,
    )

    # Persist chunks in PostgreSQL
    db_chunks = [
        {
            "document_id": document_id,
            "workspace_id": workspace_id,
            "chunk_index": c.chunk_index,
            "content": c.content,
            "page_number": c.page_number,
            "section_name": c.section_name,
            "qdrant_point_id": pid,
        }
        for c, pid in zip(extraction.chunks, point_ids)
    ]
    if db_chunks:
        sb.table("document_chunks").insert(db_chunks).execute()

    sb.table("documents").update({"status": "indexed"}).eq("id", document_id).execute()
    doc["status"] = "indexed"

    return {"document": doc, "chunks_indexed": len(db_chunks)}


@router.delete("/{workspace_id}/{document_id}")
async def delete_document(
    workspace_id: str,
    document_id: str,
    user: AuthenticatedUser = Depends(get_current_user),
):
    verify_workspace_access(workspace_id, user.user_id)
    try:
        QdrantHybridStore().delete_document_vectors(workspace_id, document_id)
    except Exception:
        pass
    try:
        Neo4jKnowledgeGraph().delete_document_graph(workspace_id, document_id)
    except Exception:
        pass

    sb = get_supabase_admin()
    sb.table("documents").delete().eq("id", document_id).eq("workspace_id", workspace_id).execute()
    return {"deleted": True, "document_id": document_id}
