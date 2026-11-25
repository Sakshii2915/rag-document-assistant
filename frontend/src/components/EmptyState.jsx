import React from 'react';
import { 
  Sparkles, 
  UploadCloud, 
  Search, 
  BookOpen, 
  ArrowRight,
  ShieldCheck,
  Zap
} from 'lucide-react';

export default function EmptyState({ documentsCount, onOpenUpload, onSelectPrompt }) {
  const examplePrompts = [
    {
      title: "Core Objectives & Findings",
      prompt: "What are the primary objectives, methodologies, and findings discussed across the uploaded documents?",
      tag: "Summary"
    },
    {
      title: "Compliance & Regulations",
      prompt: "What specific regulatory requirements, safety protocols, or compliance standards are specified?",
      tag: "Audit"
    },
    {
      title: "Key Metrics & Statistics",
      prompt: "Summarize the key numerical data points, performance metrics, and quantitative results with page citations.",
      tag: "Data"
    },
    {
      title: "Comparative Analysis",
      prompt: "Compare and contrast the main arguments or recommendations presented in the text.",
      tag: "Analysis"
    }
  ];

  return (
    <div className="flex-1 flex flex-col items-center justify-center p-6 text-center max-w-2xl mx-auto my-auto select-none">
      <div className="w-14 h-14 rounded-2xl bg-gradient-to-tr from-indigo-600 to-violet-500 flex items-center justify-center text-white shadow-xl shadow-indigo-600/25 mb-4">
        <Sparkles className="w-7 h-7" />
      </div>

      <h2 className="text-xl font-bold text-slate-100 tracking-tight">
        RAG Document Intelligence
      </h2>
      <p className="text-xs sm:text-sm text-slate-400 mt-2 max-w-md">
        Ask natural-language questions across your uploaded PDF documents. 
        Grounded answers generated with exact page-level citations.
      </p>

      {/* Feature Badges */}
      <div className="flex flex-wrap items-center justify-center gap-2 mt-4 text-[11px] text-slate-400">
        <span className="flex items-center gap-1 px-2.5 py-1 rounded-full bg-slate-800/80 border border-slate-700/60">
          <Zap className="w-3 h-3 text-indigo-400" />
          Dense Vector Embeddings (384d)
        </span>
        <span className="flex items-center gap-1 px-2.5 py-1 rounded-full bg-slate-800/80 border border-slate-700/60">
          <Search className="w-3 h-3 text-indigo-400" />
          pgvector Cosine Search
        </span>
        <span className="flex items-center gap-1 px-2.5 py-1 rounded-full bg-slate-800/80 border border-slate-700/60">
          <ShieldCheck className="w-3 h-3 text-emerald-400" />
          Hallucination-Resistant
        </span>
      </div>

      {/* Conditional state: If no documents uploaded */}
      {documentsCount === 0 ? (
        <div className="mt-8 p-6 rounded-2xl bg-slate-850/60 border border-slate-800 max-w-md w-full">
          <UploadCloud className="w-8 h-8 mx-auto text-indigo-400 mb-2" />
          <p className="text-xs font-semibold text-slate-200">No Documents Uploaded Yet</p>
          <p className="text-[11px] text-slate-400 mt-1">
            Upload your PDF files to parse pages, generate embeddings, and unlock conversational search.
          </p>
          <button
            onClick={onOpenUpload}
            className="mt-4 px-4 py-2 bg-indigo-600 hover:bg-indigo-500 text-white text-xs font-medium rounded-xl shadow-md transition-all active:scale-95 flex items-center gap-1.5 mx-auto"
          >
            <UploadCloud className="w-3.5 h-3.5" />
            <span>Upload First PDF</span>
          </button>
        </div>
      ) : (
        /* Prompt suggestions */
        <div className="mt-8 w-full space-y-2">
          <p className="text-[11px] font-semibold text-slate-400 uppercase tracking-wider text-left">
            Suggested Research Questions
          </p>
          <div className="grid grid-cols-1 sm:grid-cols-2 gap-2 text-left">
            {examplePrompts.map((item, idx) => (
              <button
                key={idx}
                onClick={() => onSelectPrompt(item.prompt)}
                className="p-3 rounded-xl bg-slate-850/80 hover:bg-slate-800 border border-slate-800/80 hover:border-indigo-500/40 text-left transition-all group flex flex-col justify-between"
              >
                <div>
                  <div className="flex items-center justify-between mb-1">
                    <span className="text-xs font-medium text-slate-200 group-hover:text-indigo-300 transition-colors">
                      {item.title}
                    </span>
                    <span className="text-[9px] font-semibold px-1.5 py-0.5 rounded bg-slate-800 text-slate-400 border border-slate-700">
                      {item.tag}
                    </span>
                  </div>
                  <p className="text-[11px] text-slate-400 line-clamp-2 leading-relaxed">
                    {item.prompt}
                  </p>
                </div>
                <div className="mt-2 flex items-center text-[10px] text-indigo-400 font-medium opacity-0 group-hover:opacity-100 transition-opacity">
                  <span>Ask Document Assistant</span>
                  <ArrowRight className="w-2.5 h-2.5 ml-1" />
                </div>
              </button>
            ))}
          </div>
        </div>
      )}
    </div>
  );
}
