"""
Isolated RAGAS Evaluation Runner for REE Enterprise Knowledge AI (AI-03).
Runs in a dedicated evaluation container using Gemini, never bloating the production API.
"""
import json
import os
from pathlib import Path
from dotenv import load_dotenv
from datasets import Dataset
from ragas import evaluate
from ragas.metrics import faithfulness, answer_relevancy, context_precision, context_recall
from langchain_google_genai import ChatGoogleGenerativeAI, GoogleGenerativeAIEmbeddings

load_dotenv()


def run_evaluation(input_path: str, json_out: str, csv_out: str) -> None:
    with open(input_path, "r", encoding="utf-8") as f:
        samples = json.load(f)

    dataset = Dataset.from_dict(
        {
            "question": [s["question"] for s in samples],
            "answer": [s["answer"] for s in samples],
            "contexts": [s["contexts"] for s in samples],
            "ground_truth": [s.get("reference_answer", "") for s in samples],
        }
    )

    api_key = os.environ["GEMINI_API_KEY"]
    llm = ChatGoogleGenerativeAI(
        model=os.environ.get("GEMINI_LLM_MODEL", "gemini-3.5-flash-lite"),
        google_api_key=api_key,
        temperature=0.0,
    )
    embeddings = GoogleGenerativeAIEmbeddings(
        model="models/gemini-embedding-001",
        google_api_key=api_key,
    )

    result = evaluate(
        dataset=dataset,
        metrics=[faithfulness, answer_relevancy, context_precision, context_recall],
        llm=llm,
        embeddings=embeddings,
    )

    df = result.to_pandas()
    Path(json_out).parent.mkdir(parents=True, exist_ok=True)
    df.to_json(json_out, orient="records", indent=2)
    df.to_csv(csv_out, index=False)
    print("RAGAS_EVAL_COMPLETE")
    print(df[["faithfulness", "answer_relevancy", "context_precision", "context_recall"]].mean().to_dict())


if __name__ == "__main__":
    base = Path(__file__).resolve().parent.parent
    run_evaluation(
        str(base / "datasets" / "enterprise_eval_dataset.json"),
        str(base / "reports" / "latest_ragas_report.json"),
        str(base / "reports" / "latest_ragas_report.csv"),
    )
