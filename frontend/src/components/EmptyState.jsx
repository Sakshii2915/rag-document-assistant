import React from 'react';
import { 
  BookOpen, 
  UploadCloud, 
  Search, 
  ArrowRight,
  ShieldCheck,
  FileText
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
      <div className="w-12 h-12 rounded-xl bg-teal-700 flex items-center justify-center text-white shadow-sm mb-4">
        <BookOpen className="w-6 h-6" />
      </div>

      <h2 className="text-xl font-semibold text-stone-900 tracking-tight">
        Ask Your Documents
      </h2>
      <p className="text-xs sm:text-sm text-stone-600 mt-2 max-w-md leading-relaxed">
        Upload PDF reports, papers, or manuals and ask natural-language questions. 
        Every answer includes verifiable page-level citations.
      </p>

      {/* Feature Badges */}
      <div className="flex flex-wrap items-center justify-center gap-2 mt-4 text-[11px] text-stone-600">
        <span className="flex items-center gap-1 px-2.5 py-1 rounded-full bg-white border border-stone-200">
          <FileText className="w-3 h-3 text-teal-700" />
          384-dim Vector Index
        </span>
        <span className="flex items-center gap-1 px-2.5 py-1 rounded-full bg-white border border-stone-200">
          <Search className="w-3 h-3 text-teal-700" />
          Semantic Cosine Search
        </span>
        <span className="flex items-center gap-1 px-2.5 py-1 rounded-full bg-white border border-stone-200">
          <ShieldCheck className="w-3 h-3 text-emerald-700" />
          Source-Grounded Answers
        </span>
      </div>

      {/* Conditional state: If no documents uploaded */}
      {documentsCount === 0 ? (
        <div className="mt-8 p-6 rounded-xl bg-white border border-stone-200 shadow-sm max-w-md w-full">
          <UploadCloud className="w-8 h-8 mx-auto text-teal-700 mb-2" />
          <p className="text-xs font-semibold text-stone-900">No Documents Uploaded Yet</p>
          <p className="text-[11px] text-stone-500 mt-1">
            Upload your PDF files to extract pages, index chunks, and start asking questions.
          </p>
          <button
            onClick={onOpenUpload}
            className="mt-4 px-4 py-2 bg-teal-700 hover:bg-teal-800 text-white text-xs font-medium rounded-lg shadow-sm transition-all active:scale-95 flex items-center gap-1.5 mx-auto"
          >
            <UploadCloud className="w-3.5 h-3.5" />
            <span>Upload First PDF</span>
          </button>
        </div>
      ) : (
        /* Prompt suggestions */
        <div className="mt-8 w-full space-y-2">
          <p className="text-[11px] font-semibold text-stone-500 uppercase tracking-wider text-left">
            Suggested Questions
          </p>
          <div className="grid grid-cols-1 sm:grid-cols-2 gap-2.5 text-left">
            {examplePrompts.map((item, idx) => (
              <button
                key={idx}
                onClick={() => onSelectPrompt(item.prompt)}
                className="p-3.5 rounded-xl bg-white hover:bg-stone-50 border border-stone-200 hover:border-teal-600/40 shadow-sm text-left transition-all group flex flex-col justify-between"
              >
                <div>
                  <div className="flex items-center justify-between mb-1">
                    <span className="text-xs font-semibold text-stone-900 group-hover:text-teal-800 transition-colors">
                      {item.title}
                    </span>
                    <span className="text-[9px] font-semibold px-1.5 py-0.5 rounded bg-stone-100 text-stone-600 border border-stone-200">
                      {item.tag}
                    </span>
                  </div>
                  <p className="text-[11px] text-stone-500 line-clamp-2 leading-relaxed">
                    {item.prompt}
                  </p>
                </div>
                <div className="mt-2 flex items-center text-[10px] text-teal-700 font-medium opacity-0 group-hover:opacity-100 transition-opacity">
                  <span>Ask Question</span>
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
