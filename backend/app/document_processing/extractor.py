import hashlib
import io
from dataclasses import dataclass
from typing import List, Optional

from llama_index.core import Document as LlamaDocument
from llama_index.core.node_parser import SentenceSplitter
from pypdf import PdfReader
from docx import Document as DocxDocument


@dataclass
class ExtractedChunk:
    chunk_index: int
    content: str
    page_number: Optional[int]
    section_name: Optional[str]


@dataclass
class ExtractionResult:
    chunks: List[ExtractedChunk]
    page_count: Optional[int]
    ocr_required: bool
    content_hash: str


def compute_content_hash(raw_bytes: bytes) -> str:
    return hashlib.sha256(raw_bytes).hexdigest()


def extract_and_chunk(
    raw_bytes: bytes,
    filename: str,
    file_type: str,
    chunk_size: int = 512,
    chunk_overlap: int = 64,
) -> ExtractionResult:
    """Extract text and split into chunks using LlamaIndex SentenceSplitter."""
    content_hash = compute_content_hash(raw_bytes)
    ext = file_type.lower().lstrip(".")
    llama_docs: List[LlamaDocument] = []
    page_count: Optional[int] = None
    ocr_required = False

    if ext == "pdf":
        reader = PdfReader(io.BytesIO(raw_bytes))
        page_count = len(reader.pages)
        total_chars = 0
        for idx, page in enumerate(reader.pages, start=1):
            text = (page.extract_text() or "").strip()
            total_chars += len(text)
            if text:
                llama_docs.append(
                    LlamaDocument(
                        text=text,
                        metadata={"filename": filename, "page_number": idx},
                    )
                )
        if page_count > 0 and total_chars < 20:
            ocr_required = True
    elif ext in ("txt", "md", "csv"):
        text = raw_bytes.decode("utf-8", errors="replace").strip()
        if text:
            llama_docs.append(LlamaDocument(text=text, metadata={"filename": filename, "page_number": 1}))
    elif ext == "docx":
        doc = DocxDocument(io.BytesIO(raw_bytes))
        paragraphs = [p.text.strip() for p in doc.paragraphs if p.text.strip()]
        text = "\n\n".join(paragraphs)
        if text:
            llama_docs.append(LlamaDocument(text=text, metadata={"filename": filename, "page_number": 1}))
    else:
        raise ValueError(f"Unsupported file type: {file_type}")

    if ocr_required or not llama_docs:
        return ExtractionResult(
            chunks=[],
            page_count=page_count,
            ocr_required=ocr_required,
            content_hash=content_hash,
        )

    splitter = SentenceSplitter(chunk_size=chunk_size, chunk_overlap=chunk_overlap)
    nodes = splitter.get_nodes_from_documents(llama_docs)

    chunks: List[ExtractedChunk] = []
    for idx, node in enumerate(nodes):
        meta = node.metadata or {}
        chunks.append(
            ExtractedChunk(
                chunk_index=idx,
                content=node.get_content(),
                page_number=meta.get("page_number"),
                section_name=meta.get("section_name"),
            )
        )

    return ExtractionResult(
        chunks=chunks,
        page_count=page_count,
        ocr_required=False,
        content_hash=content_hash,
    )
