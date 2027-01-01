# Cloud Credential Configuration Guide (AI-03)

Follow these steps to configure free-tier managed services without exposing secrets.

## 1. Supabase (Auth, PostgreSQL, Private Storage)
1. Create a free project at https://supabase.com.
2. In **Project Settings → API**, copy:
   - `SUPABASE_URL` / `NEXT_PUBLIC_SUPABASE_URL`
   - `SUPABASE_ANON_KEY` / `NEXT_PUBLIC_SUPABASE_ANON_KEY`
   - `SUPABASE_SERVICE_ROLE_KEY` (backend only — never expose to frontend)
   - `SUPABASE_JWT_SECRET`
3. In **Storage**, create a **private** bucket named `enterprise-documents`.
4. In **SQL Editor**, run:
   - `database/migrations/001_initial_schema.sql`
   - `database/migrations/002_analytics_schema.sql`
   - `database/seed/001_analytics_seed.sql`
5. In **Project Settings → Database**, copy the connection string for `DATABASE_URL` and create a read-only connection string for `ANALYTICS_READONLY_DATABASE_URL` using the `analytics_readonly` role.

## 2. Qdrant Cloud (Hybrid Vector Search)
1. Create a free 1 GB cluster at https://cloud.qdrant.io.
2. Copy the cluster endpoint (`QDRANT_URL`) and API key (`QDRANT_API_KEY`).
3. Set `QDRANT_COLLECTION_NAME=enterprise_knowledge_chunks` (384-dim cosine + sparse).

## 3. Neo4j AuraDB (Knowledge Graph & GraphRAG)
1. Create a free AuraDB instance at https://neo4j.com/cloud/aura-free/.
2. Save the generated `NEO4J_URI` (`neo4j+s://...`), `NEO4J_USERNAME` (`neo4j`), and `NEO4J_PASSWORD`.

## 4. Hugging Face Hosted Inference (Embeddings & LLM)
1. Create a **Read** access token at https://huggingface.co/settings/tokens.
2. Set `HUGGINGFACE_API_TOKEN=hf_...`.
3. Default models (no local weights):
   - `HF_EMBEDDING_MODEL=BAAI/bge-small-en-v1.5` (`HF_EMBEDDING_DIM=384`)
   - `HF_LLM_MODEL=mistralai/Mistral-7B-Instruct-v0.3`
