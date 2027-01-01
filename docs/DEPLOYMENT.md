# Deployment & Architecture Guide (AI-03)

## 1. Preventing Vercel `[LAMBDA_SIZE_EXCEEDED]`
- **Frontend (`frontend/`)**: Pure Next.js App Router + TypeScript + Tailwind CSS. Deployed to **Vercel** (well under 500 MB).
- **Backend (`backend/`)**: Lightweight FastAPI container (`python:3.11-slim`). No PyTorch, no CUDA, no Sentence Transformers, no local Hugging Face weights, no local FAISS. All embeddings and LLM inference run via **Hugging Face Hosted Inference API**.
- **Evaluation (`evaluation/`)**: Isolated `pyproject.toml` for **RAGAS** so evaluation dependencies never bloat the production API image.

## 2. Free-Tier Cloud Services
| Service | Role | Free-Tier Notes |
|---|---|---|
| **Vercel** | Next.js Frontend | Hobby tier free; 100 GB bandwidth/mo |
| **Render / Railway / Fly.io** | FastAPI Backend Container | Free/low-cost container hosting (cold starts on free tier) |
| **Supabase** | Auth, PostgreSQL, Private Storage | 500 MB DB, 1 GB Storage, 50k MAU free |
| **Qdrant Cloud** | Dense + Sparse Hybrid Vectors | 1 GB cluster free |
| **Neo4j AuraDB** | Knowledge Graph & GraphRAG | 1 free AuraDB instance |
| **Hugging Face** | Hosted Embeddings & LLM | Free Inference API (rate-limited) |
