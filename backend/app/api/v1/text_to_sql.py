import time
import psycopg
from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel, Field

from app.auth.supabase_auth import AuthenticatedUser, get_current_user, verify_workspace_access
from app.core.config import get_settings
from app.services.hf_client import HuggingFaceInferenceClient
from app.text_to_sql.validator import validate_readonly_sql

router = APIRouter(prefix="/text-to-sql", tags=["Text-to-SQL"])

ANALYTICS_SCHEMA_PROMPT = """PostgreSQL schema `analytics`:
- analytics.departments(id, name, budget, location)
- analytics.employees(id, full_name, email, department_id, role, salary, hire_date)
- analytics.projects(id, name, department_id, status, budget, start_date, end_date)
- analytics.customers(id, company_name, industry, region)
- analytics.sales(id, customer_id, project_id, amount, sale_date)
- analytics.expenses(id, department_id, category, amount, expense_date, description)
- analytics.project_assignments(id, project_id, employee_id, allocation_percent)

Write a single PostgreSQL SELECT query (no markdown, no explanation, just SQL) to answer:
{question}
"""


class TextToSQLRequest(BaseModel):
    workspace_id: str
    question: str = Field(..., min_length=3, max_length=1000)


@router.post("/query")
async def run_text_to_sql(
    payload: TextToSQLRequest,
    user: AuthenticatedUser = Depends(get_current_user),
):
    verify_workspace_access(payload.workspace_id, user.user_id)
    settings = get_settings()
    if not settings.ANALYTICS_READONLY_DATABASE_URL:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="ANALYTICS_READONLY_DATABASE_URL is not configured.",
        )

    hf = HuggingFaceInferenceClient()
    raw_sql = await hf.generate_text(
        ANALYTICS_SCHEMA_PROMPT.format(question=payload.question),
        max_new_tokens=256,
        temperature=0.0,
    )
    # Strip markdown code fences if present
    raw_sql = raw_sql.replace("```sql", "").replace("```", "").strip()

    is_valid, safe_sql, reason = validate_readonly_sql(raw_sql)
    if not is_valid:
        return {
            "question": payload.question,
            "generated_sql": raw_sql,
            "validation_status": "rejected",
            "error": reason,
            "rows": [],
        }

    start = time.perf_counter()
    try:
        with psycopg.connect(settings.ANALYTICS_READONLY_DATABASE_URL, connect_timeout=5) as conn:
            with conn.cursor() as cur:
                cur.execute("SET statement_timeout = 5000;")
                cur.execute(safe_sql)
                columns = [desc[0] for desc in cur.description] if cur.description else []
                rows = [dict(zip(columns, row)) for row in cur.fetchall()]
    except Exception as exc:
        return {
            "question": payload.question,
            "generated_sql": safe_sql,
            "validation_status": "error",
            "error": str(exc),
            "rows": [],
        }

    elapsed_ms = int((time.perf_counter() - start) * 1000)
    return {
        "question": payload.question,
        "generated_sql": safe_sql,
        "validation_status": "approved",
        "execution_time_ms": elapsed_ms,
        "row_count": len(rows),
        "rows": rows,
    }
