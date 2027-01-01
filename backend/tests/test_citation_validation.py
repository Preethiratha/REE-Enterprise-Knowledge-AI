from app.ai.rag_pipeline import extract_valid_citations


def test_extract_valid_citations_filters_out_of_range():
    evidence = [
        {
            "document_id": "doc-1",
            "chunk_id": "chunk-1",
            "filename": "Project_Governance_Policy.txt",
            "page_number": 1,
            "section_name": "Approvals",
            "content": "Budgets above $100,000 require executive finance sign-off.",
            "score": 0.91,
        }
    ]
    answer = "Budgets above $100,000 require executive sign-off [1] and board review [99]."
    citations = extract_valid_citations(answer, evidence)
    assert len(citations) == 1
    assert citations[0]["citation_index"] == 1
    assert citations[0]["filename"] == "Project_Governance_Policy.txt"
