# REE Enterprise Knowledge AI (Assignment AI-03)

**Intelligent Search. Connected Knowledge. Trusted Answers.**

An enterprise knowledge management platform implementing:
1. **Document Processing** (LlamaIndex + Supabase Private Storage)
2. **Hybrid Search** (Qdrant Dense + Sparse + Reciprocal Rank Fusion)
3. **Knowledge Graphs** (Neo4j AuraDB)
4. **GraphRAG** (LangChain + Neo4j + Qdrant)
5. **Text-to-SQL** (`sqlglot` AST-validated read-only PostgreSQL Analytics)
6. **Cited Answers** (Verifiable chunk-level `[1]` citations)
7. **Hallucination Evaluation** (Isolated RAGAS evaluation pipeline)

## Architecture

`User → Next.js Frontend (Vercel) → FastAPI Backend (Docker / Render) → Supabase + Qdrant + Neo4j + Gemini / Hugging Face`

- **Hosted Inference Note**: Hugging Face Inference Providers returned `402` (card verification required), so `INFERENCE_PROVIDER=gemini` (`text-embedding-004` at 384-dim + `gemini-3.5-flash-lite`) is configured as the default no-card free-tier provider, while Hugging Face remains preserved as a configurable option.
- **Qdrant Embedded Local Mode**: When `QDRANT_URL` is empty or `local`, `qdrant-client` runs in embedded local mode (`QDRANT_LOCAL_PATH=./qdrant_data`) with a single Uvicorn worker (`--workers 1`)—requiring no credit card or external Qdrant server. On Render Free tier, local disk is ephemeral and resets on container restarts (documents remain safely in Supabase PostgreSQL/Storage).

## RAGAS Evaluation Results (10 Synthetic Questions)
- **Faithfulness**: `1.00`
- **Answer Relevancy**: `0.71`
- **Context Precision**: `0.80`
- **Context Recall**: `0.90`

## Setup & Environment Variables
1. Copy `.env.example` to `.env` and `frontend/.env.local` (never commit `.env` files).
2. Required variables: `SUPABASE_URL`, `SUPABASE_ANON_KEY`, `SUPABASE_SERVICE_ROLE_KEY`, `DATABASE_URL`, `ANALYTICS_READONLY_DATABASE_URL`, `QDRANT_URL`, `NEO4J_URI`, `NEO4J_USERNAME`, `NEO4J_PASSWORD`, `INFERENCE_PROVIDER`, `GEMINI_API_KEY`, `HUGGINGFACE_API_TOKEN`.
3. Run SQL migrations in `database/migrations/` and seed `database/seed/001_analytics_seed.sql`.
4. Start backend: `docker build -t ai03-backend ./backend && docker run -p 8000:8000 --env-file .env ai03-backend`
5. Start frontend: `cd frontend && npm install && npm run dev`
