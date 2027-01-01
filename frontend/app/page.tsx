import Link from "next/link";
import {
  BookOpen,
  Database,
  GitGraph,
  Search,
  ShieldCheck,
  Sparkles,
} from "lucide-react";

const capabilities = [
  {
    title: "Document Intelligence",
    description:
      "Ingest PDF, TXT, DOCX, Markdown, and CSV files via LlamaIndex with chunk-level metadata and private Supabase Storage.",
    icon: BookOpen,
  },
  {
    title: "Hybrid Search",
    description:
      "Combine dense semantic vectors and sparse keyword retrieval in Qdrant Cloud using Reciprocal Rank Fusion.",
    icon: Search,
  },
  {
    title: "Knowledge Graphs & GraphRAG",
    description:
      "Extract entities and relationships into Neo4j AuraDB and combine multi-hop graph evidence with vector retrieval.",
    icon: GitGraph,
  },
  {
    title: "Natural-Language Text-to-SQL",
    description:
      "Query structured enterprise analytics in PostgreSQL using AST-validated, read-only SELECT queries.",
    icon: Database,
  },
  {
    title: "Cited Answers",
    description:
      "Every document-grounded answer includes verifiable inline citations mapped to retrieved chunks and page numbers.",
    icon: Sparkles,
  },
  {
    title: "RAGAS Hallucination Evaluation",
    description:
      "Measure faithfulness, answer relevancy, context precision, and context recall with an isolated RAGAS pipeline.",
    icon: ShieldCheck,
  },
];

export default function LandingPage() {
  return (
    <div className="min-h-screen flex flex-col bg-slate-50 text-slate-900">
      <header className="border-b border-slate-200 bg-white">
        <div className="max-w-7xl mx-auto px-6 h-16 flex items-center justify-between">
          <div className="flex items-center gap-2 font-semibold text-lg text-slate-900">
            <span className="h-8 px-2.5 rounded-lg bg-[#0b1629] text-teal-400 flex items-center justify-center text-xs font-extrabold tracking-wide">
              REE
            </span>
            REE Enterprise Knowledge AI
          </div>
          <nav className="flex items-center gap-4">
            <Link
              href="/dashboard"
              className="text-sm font-medium text-slate-600 hover:text-slate-900"
            >
              Workspace
            </Link>
            <Link
              href="/dashboard"
              className="px-4 py-2 rounded-lg bg-blue-700 text-white text-sm font-medium hover:bg-blue-800 transition"
            >
              Launch Platform
            </Link>
          </nav>
        </div>
      </header>

      <main className="flex-1">
        <section className="max-w-7xl mx-auto px-6 py-20 text-center">
          <p className="inline-block px-3 py-1 rounded-full bg-teal-50 text-teal-700 text-xs font-semibold tracking-wide uppercase mb-4">
            REE AI • Assignment AI-03
          </p>
          <h1 className="text-4xl md:text-5xl font-bold tracking-tight text-slate-900 max-w-3xl mx-auto">
            Intelligent Search. Connected Knowledge. Trusted Answers.
          </h1>
          <p className="mt-6 text-lg text-slate-600 max-w-2xl mx-auto">
            Built with LangChain, LlamaIndex, Qdrant, Neo4j, Google Gemini / Hugging Face, and RAGAS on
            a lightweight cloud-native architecture.
          </p>
          <div className="mt-8 flex items-center justify-center gap-4">
            <Link
              href="/dashboard"
              className="px-6 py-3 rounded-lg bg-[#0b1629] text-white font-medium hover:bg-slate-800 transition"
            >
              Open Enterprise Workspace
            </Link>
          </div>
        </section>

        <section className="max-w-7xl mx-auto px-6 pb-20">
          <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-6">
            {capabilities.map((cap) => {
              const Icon = cap.icon;
              return (
                <div
                  key={cap.title}
                  className="bg-white border border-slate-200 rounded-xl p-6 shadow-sm"
                >
                  <div className="h-10 w-10 rounded-lg bg-blue-50 text-blue-700 flex items-center justify-center mb-4">
                    <Icon className="h-5 w-5" />
                  </div>
                  <h3 className="font-semibold text-lg text-slate-900">{cap.title}</h3>
                  <p className="mt-2 text-sm text-slate-600 leading-relaxed">
                    {cap.description}
                  </p>
                </div>
              );
            })}
          </div>
        </section>
      </main>

      <footer className="border-t border-slate-200 bg-white py-8">
        <div className="max-w-7xl mx-auto px-6 flex flex-col sm:flex-row items-center justify-between text-sm text-slate-500">
          <span>REE Enterprise Knowledge AI (Assignment AI-03)</span>
          <span>Next.js • FastAPI • Supabase • Qdrant • Neo4j • Gemini / Hugging Face • RAGAS</span>
        </div>
      </footer>
    </div>
  );
}
