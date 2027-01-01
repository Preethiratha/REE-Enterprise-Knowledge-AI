import json
from typing import Any, Dict, List
from fastapi import HTTPException, status
from neo4j import GraphDatabase

from app.core.config import get_settings


class Neo4jKnowledgeGraph:
    """Workspace-scoped Neo4j AuraDB knowledge graph store."""

    def __init__(self) -> None:
        self.settings = get_settings()
        if not self.settings.NEO4J_URI or not self.settings.NEO4J_PASSWORD:
            raise HTTPException(
                status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
                detail="Neo4j AuraDB credentials are not configured.",
            )
        self.driver = GraphDatabase.driver(
            self.settings.NEO4J_URI,
            auth=(self.settings.NEO4J_USERNAME, self.settings.NEO4J_PASSWORD),
        )

    def close(self) -> None:
        self.driver.close()

    def ensure_constraints(self) -> None:
        with self.driver.session() as session:
            session.run(
                "CREATE CONSTRAINT entity_ws_name IF NOT EXISTS "
                "FOR (e:Entity) REQUIRE (e.workspace_id, e.normalized_name) IS UNIQUE"
            )

    def upsert_document_graph(
        self,
        workspace_id: str,
        document_id: str,
        filename: str,
        entities: List[Dict[str, str]],
        relationships: List[Dict[str, str]],
    ) -> Dict[str, int]:
        self.ensure_constraints()
        with self.driver.session() as session:
            session.run(
                """
                MERGE (d:Document {id: $document_id, workspace_id: $workspace_id})
                SET d.filename = $filename
                """,
                document_id=document_id,
                workspace_id=workspace_id,
                filename=filename,
            )

            for ent in entities:
                name = ent.get("name", "").strip()
                etype = ent.get("type", "Concept").strip()
                if not name:
                    continue
                session.run(
                    """
                    MERGE (e:Entity {workspace_id: $workspace_id, normalized_name: $norm})
                    ON CREATE SET e.name = $name, e.type = $etype
                    WITH e
                    MATCH (d:Document {id: $document_id, workspace_id: $workspace_id})
                    MERGE (e)-[:MENTIONED_IN]->(d)
                    """,
                    workspace_id=workspace_id,
                    norm=name.lower(),
                    name=name,
                    etype=etype,
                    document_id=document_id,
                )

            rel_count = 0
            for rel in relationships:
                src = rel.get("source", "").strip().lower()
                tgt = rel.get("target", "").strip().lower()
                rtype = rel.get("type", "RELATED_TO").strip().upper().replace(" ", "_")
                if not src or not tgt or src == tgt:
                    continue
                session.run(
                    """
                    MATCH (s:Entity {workspace_id: $workspace_id, normalized_name: $src})
                    MATCH (t:Entity {workspace_id: $workspace_id, normalized_name: $tgt})
                    MERGE (s)-[r:RELATED {type: $rtype, document_id: $document_id}]->(t)
                    """,
                    workspace_id=workspace_id,
                    src=src,
                    tgt=tgt,
                    rtype=rtype,
                    document_id=document_id,
                )
                rel_count += 1

        return {"entities": len(entities), "relationships": rel_count}

    def get_workspace_graph(self, workspace_id: str, limit: int = 100) -> Dict[str, Any]:
        with self.driver.session() as session:
            nodes_res = session.run(
                """
                MATCH (e:Entity {workspace_id: $workspace_id})
                RETURN e.normalized_name AS id, e.name AS label, e.type AS type
                LIMIT $limit
                """,
                workspace_id=workspace_id,
                limit=limit,
            )
            nodes = [dict(r) for r in nodes_res]

            edges_res = session.run(
                """
                MATCH (s:Entity {workspace_id: $workspace_id})-[r:RELATED]->(t:Entity {workspace_id: $workspace_id})
                RETURN s.normalized_name AS source, t.normalized_name AS target, r.type AS label, r.document_id AS document_id
                LIMIT $limit
                """,
                workspace_id=workspace_id,
                limit=limit,
            )
            edges = [dict(r) for r in edges_res]
        return {"nodes": nodes, "edges": edges}

    def query_related_subgraph(self, workspace_id: str, entity_names: List[str], limit: int = 20) -> List[Dict[str, Any]]:
        if not entity_names:
            return []
        norms = [n.lower().strip() for n in entity_names if n.strip()]
        with self.driver.session() as session:
            res = session.run(
                """
                MATCH (s:Entity {workspace_id: $workspace_id})-[r:RELATED]-(t:Entity {workspace_id: $workspace_id})
                WHERE s.normalized_name IN $norms OR t.normalized_name IN $norms
                RETURN s.name AS source, r.type AS relationship, t.name AS target, r.document_id AS document_id
                LIMIT $limit
                """,
                workspace_id=workspace_id,
                norms=norms,
                limit=limit,
            )
            return [dict(r) for r in res]

    def delete_document_graph(self, workspace_id: str, document_id: str) -> None:
        with self.driver.session() as session:
            session.run(
                """
                MATCH ()-[r:RELATED {document_id: $document_id}]-()
                DELETE r
                """,
                document_id=document_id,
            )
            session.run(
                """
                MATCH (d:Document {id: $document_id, workspace_id: $workspace_id})
                DETACH DELETE d
                """,
                document_id=document_id,
                workspace_id=workspace_id,
            )
