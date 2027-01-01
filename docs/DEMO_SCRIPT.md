# AI-03 — Enterprise Knowledge AI: Demonstration Script

This script demonstrates all seven assigned concepts and all six required technologies (**LangChain**, **LlamaIndex**, **Qdrant**, **Neo4j**, **Hugging Face**, **RAGAS**).

## 1. Document Processing (LlamaIndex + Supabase Storage)
1. Open `/dashboard` → **Upload Documents**.
2. Upload `sample_data/documents/Project_Governance_Policy.txt`.
3. **What happens**: LlamaIndex `SentenceSplitter` chunks the document, Hugging Face hosted inference (`BAAI/bge-small-en-v1.5`) generates 384-dim embeddings, and chunks are stored in Supabase PostgreSQL + Qdrant Cloud.

## 2. Hybrid Search (Qdrant Dense + Sparse + RRF)
1. Open **Hybrid Search** in the sidebar.
2. Search for `"Project Atlas approval"` and compare **Semantic (Dense)**, **Keyword (Sparse)**, and **Hybrid (RRF)** modes.
3. **What happens**: Qdrant combines dense vector similarity with sparse TF vectors using Reciprocal Rank Fusion.

## 3. Knowledge Graphs (Neo4j AuraDB)
1. Open **Knowledge Graph** in the sidebar.
2. **What happens**: Workspace-scoped entities (`Project Atlas`, `Engineering`, `Aarav Sharma`) and relationships (`MANAGES`, `USES`, `MENTIONED_IN`) are queried from Neo4j AuraDB using parameterized Cypher.

## 4. GraphRAG & Cited Answers (LangChain + Neo4j + Qdrant + Hugging Face)
1. Open **AI Assistant** and select **GraphRAG (Vector + Neo4j)**.
2. Ask: *"Who manages Project Atlas and what is the approval threshold for budgets above $100,000?"*
3. **What happens**: Qdrant retrieves relevant document chunks, Neo4j retrieves 1-hop/2-hop entity relationships, LangChain formats the bounded prompt, Hugging Face generates the answer, and inline `[1]` citations are validated against retrieved chunks.

## 5. Text-to-SQL (Read-Only PostgreSQL Analytics)
1. Open **Text-to-SQL** in the sidebar.
2. Ask: *"How many employees are in each department?"*
3. **What happens**: The LLM generates a `SELECT` query, `sqlglot` AST validation enforces single-statement read-only access to `analytics.*` with `LIMIT 100`, and PostgreSQL executes it under `analytics_readonly`.
4. **Safety Demo**: Ask *"Delete all employees"* — `sqlglot` rejects the query before execution.

## 6. Hallucination Evaluation (RAGAS)
1. Run the isolated evaluation runner:
   ```bash
   cd evaluation
   python scripts/run_ragas_eval.py
   ```
2. **What happens**: RAGAS computes **Faithfulness**, **Answer Relevancy**, **Context Precision**, and **Context Recall** on `evaluation/datasets/enterprise_eval_dataset.json` and writes `evaluation/reports/latest_ragas_report.json`.
