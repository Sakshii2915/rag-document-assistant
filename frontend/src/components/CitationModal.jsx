import React from 'react';
import { X, FileText, Bookmark, Target, Sparkles, ExternalLink } from 'lucide-react';

export default function CitationModal({ citation, isOpen, onClose }) {
  if (!isOpen || !citation) return null;

  const scorePercent = citation.similarity_score !== undefined
    ? Math.round(citation.similarity_score * 100)
    : null;

  return (
    <div className="fixed inset-0 z-50 flex items-center justify-center p-4 bg-slate-950/80 backdrop-blur-sm animate-fadeIn">
      <div className="relative w-full max-w-xl bg-slate-900 border border-slate-800 rounded-2xl shadow-2xl p-6 text-slate-100 flex flex-col max-h-[80vh]">
        {/* Header */}
        <div className="flex items-center justify-between pb-4 border-b border-slate-800 flex-shrink-0">
          <div className="flex items-center space-x-2.5">
            <div className="w-8 h-8 rounded-lg bg-indigo-500/10 flex items-center justify-center text-indigo-400">
              <Bookmark className="w-4 h-4" />
            </div>
            <div>
              <h3 className="text-sm font-semibold text-slate-100">Source Grounding Citation</h3>
              <p className="text-xs text-slate-400">Retrieved chunk context used for answer synthesis</p>
            </div>
          </div>
          <button
            onClick={onClose}
            className="p-1 rounded-lg text-slate-400 hover:text-slate-200 hover:bg-slate-800 transition-colors"
          >
            <X className="w-4 h-4" />
          </button>
        </div>

        {/* Metadata Badges */}
        <div className="mt-4 flex flex-wrap items-center gap-2 text-xs">
          <div className="flex items-center gap-1.5 px-3 py-1 rounded-lg bg-slate-800 border border-slate-700 text-slate-200 font-medium">
            <FileText className="w-3.5 h-3.5 text-indigo-400" />
            <span>{citation.document_name}</span>
          </div>

          <div className="flex items-center gap-1.5 px-3 py-1 rounded-lg bg-slate-800 border border-slate-700 text-slate-200 font-medium">
            <span>Page {citation.page_number}</span>
          </div>

          {scorePercent !== null && (
            <div className="flex items-center gap-1.5 px-3 py-1 rounded-lg bg-indigo-500/10 border border-indigo-500/30 text-indigo-300 font-medium font-mono">
              <Target className="w-3.5 h-3.5 text-indigo-400" />
              <span>Similarity Match: {scorePercent}%</span>
            </div>
          )}
        </div>

        {/* Excerpt Body */}
        <div className="mt-4 flex-1 overflow-y-auto">
          <label className="text-[11px] font-semibold text-slate-400 uppercase tracking-wider block mb-2">
            Exact Document Excerpt
          </label>
          <div className="p-4 rounded-xl bg-slate-950/80 border border-slate-800 text-slate-300 text-xs leading-relaxed font-sans whitespace-pre-wrap select-text">
            {citation.excerpt}
          </div>
        </div>

        {/* Footer */}
        <div className="mt-5 pt-4 border-t border-slate-800 flex items-center justify-between text-xs text-slate-400">
          <span className="flex items-center gap-1">
            <Sparkles className="w-3.5 h-3.5 text-indigo-400" />
            Verified retrieved chunk from PostgreSQL pgvector
          </span>
          <button
            onClick={onClose}
            className="px-4 py-1.5 bg-indigo-600 hover:bg-indigo-500 text-white rounded-lg text-xs font-medium transition-colors"
          >
            Done
          </button>
        </div>
      </div>
    </div>
  );
}
