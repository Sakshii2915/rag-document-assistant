import React from 'react';
import { X, FileText, Bookmark, Target, ShieldCheck } from 'lucide-react';

export default function CitationModal({ citation, isOpen, onClose }) {
  if (!isOpen || !citation) return null;

  const scorePercent = citation.similarity_score !== undefined
    ? Math.round(citation.similarity_score * 100)
    : null;

  return (
    <div className="fixed inset-0 z-50 flex items-center justify-center p-4 bg-stone-950/40 backdrop-blur-sm animate-fadeIn">
      <div className="relative w-full max-w-xl bg-white border border-stone-200 rounded-2xl shadow-xl p-6 text-stone-900 flex flex-col max-h-[80vh]">
        {/* Header */}
        <div className="flex items-center justify-between pb-4 border-b border-stone-200 flex-shrink-0">
          <div className="flex items-center space-x-2.5">
            <div className="w-8 h-8 rounded-lg bg-teal-50 border border-teal-200 flex items-center justify-center text-teal-700">
              <Bookmark className="w-4 h-4" />
            </div>
            <div>
              <h3 className="text-sm font-semibold text-stone-900">Source Grounding Citation</h3>
              <p className="text-xs text-stone-500">Retrieved chunk context used for answer synthesis</p>
            </div>
          </div>
          <button
            onClick={onClose}
            className="p-1 rounded-lg text-stone-400 hover:text-stone-700 hover:bg-stone-100 transition-colors"
          >
            <X className="w-4 h-4" />
          </button>
        </div>

        {/* Metadata Badges */}
        <div className="mt-4 flex flex-wrap items-center gap-2 text-xs">
          <div className="flex items-center gap-1.5 px-3 py-1 rounded-lg bg-stone-100 border border-stone-200 text-stone-800 font-medium">
            <FileText className="w-3.5 h-3.5 text-teal-700" />
            <span>{citation.document_name}</span>
          </div>

          <div className="flex items-center gap-1.5 px-3 py-1 rounded-lg bg-stone-100 border border-stone-200 text-stone-800 font-medium">
            <span>Page {citation.page_number}</span>
          </div>

          {scorePercent !== null && (
            <div className="flex items-center gap-1.5 px-3 py-1 rounded-lg bg-teal-50 border border-teal-200 text-teal-800 font-medium font-mono">
              <Target className="w-3.5 h-3.5 text-teal-700" />
              <span>Similarity Match: {scorePercent}%</span>
            </div>
          )}
        </div>

        {/* Excerpt Body */}
        <div className="mt-4 flex-1 overflow-y-auto">
          <label className="text-[11px] font-semibold text-stone-500 uppercase tracking-wider block mb-2">
            Exact Document Excerpt
          </label>
          <div className="p-4 rounded-xl bg-[#FAF9F6] border border-stone-200 text-stone-800 text-xs leading-relaxed font-sans whitespace-pre-wrap select-text">
            {citation.excerpt}
          </div>
        </div>

        {/* Footer */}
        <div className="mt-5 pt-4 border-t border-stone-200 flex items-center justify-between text-xs text-stone-500">
          <span className="flex items-center gap-1">
            <ShieldCheck className="w-3.5 h-3.5 text-teal-700" />
            Verified retrieved chunk from vector index
          </span>
          <button
            onClick={onClose}
            className="px-4 py-1.5 bg-stone-900 hover:bg-stone-800 text-white rounded-lg text-xs font-medium transition-colors"
          >
            Done
          </button>
        </div>
      </div>
    </div>
  );
}
