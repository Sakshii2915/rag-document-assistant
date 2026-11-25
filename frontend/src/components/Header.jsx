import React, { useState } from 'react';
import { 
  Upload, 
  Files, 
  Filter, 
  Check, 
  ChevronDown,
  FileText
} from 'lucide-react';

export default function Header({
  activeTitle,
  documents,
  selectedDocIds,
  onToggleDocFilter,
  onClearDocFilter,
  onOpenUpload,
  onOpenDocuments,
}) {
  const [filterDropdownOpen, setFilterDropdownOpen] = useState(false);

  const selectedCount = selectedDocIds.length;
  const isFiltering = selectedCount > 0;

  return (
    <header className="h-16 border-b border-slate-800 bg-slate-900/60 backdrop-blur-md px-6 flex items-center justify-between z-10">
      {/* Active Conversation Title */}
      <div className="flex items-center space-x-3 max-w-md truncate">
        <h2 className="font-semibold text-slate-100 text-sm truncate">
          {activeTitle || 'New Conversation'}
        </h2>
      </div>

      {/* Header Actions: Document Filters & Upload Button */}
      <div className="flex items-center space-x-3">
        {/* Document Filter Dropdown */}
        <div className="relative">
          <button
            onClick={() => setFilterDropdownOpen(!filterDropdownOpen)}
            className={`flex items-center space-x-2 text-xs py-1.5 px-3 rounded-lg border transition-all ${
              isFiltering
                ? 'bg-indigo-600/20 border-indigo-500/40 text-indigo-300'
                : 'bg-slate-800/80 border-slate-700 text-slate-300 hover:bg-slate-800'
            }`}
          >
            <Filter className="w-3.5 h-3.5" />
            <span>
              {isFiltering ? `Filtered (${selectedCount} docs)` : 'All Documents'}
            </span>
            <ChevronDown className="w-3 h-3 opacity-60" />
          </button>

          {/* Filter Dropdown Menu */}
          {filterDropdownOpen && (
            <div className="absolute right-0 mt-2 w-64 bg-slate-900 border border-slate-700 rounded-xl shadow-2xl py-2 z-50">
              <div className="px-3 py-1.5 border-b border-slate-800 flex items-center justify-between text-[11px] font-medium text-slate-400">
                <span>Filter Retrieval Scope</span>
                {isFiltering && (
                  <button
                    onClick={onClearDocFilter}
                    className="text-indigo-400 hover:text-indigo-300 text-[10px]"
                  >
                    Reset to All
                  </button>
                )}
              </div>

              <div className="max-h-56 overflow-y-auto p-1 space-y-0.5">
                {documents.length === 0 ? (
                  <div className="p-3 text-center text-xs text-slate-400">
                    No documents uploaded.
                  </div>
                ) : (
                  documents.map((doc) => {
                    const isSelected = selectedDocIds.includes(doc.id);
                    return (
                      <div
                        key={doc.id}
                        onClick={() => onToggleDocFilter(doc.id)}
                        className="flex items-center justify-between px-3 py-2 rounded-lg text-xs hover:bg-slate-800 cursor-pointer text-slate-200"
                      >
                        <div className="flex items-center space-x-2 truncate pr-2">
                          <FileText className="w-3.5 h-3.5 text-slate-400 flex-shrink-0" />
                          <span className="truncate">{doc.filename}</span>
                        </div>
                        <div
                          className={`w-4 h-4 rounded border flex items-center justify-center transition-colors ${
                            isSelected
                              ? 'bg-indigo-600 border-indigo-600 text-white'
                              : 'border-slate-600'
                          }`}
                        >
                          {isSelected && <Check className="w-3 h-3 stroke-[3]" />}
                        </div>
                      </div>
                    );
                  })
                )}
              </div>
            </div>
          )}
        </div>

        {/* View Document Library Button */}
        <button
          onClick={onOpenDocuments}
          className="flex items-center space-x-1.5 text-xs py-1.5 px-3 rounded-lg bg-slate-800/80 hover:bg-slate-800 text-slate-300 border border-slate-700 transition-colors"
        >
          <Files className="w-3.5 h-3.5 text-slate-400" />
          <span>Documents</span>
        </button>

        {/* Upload PDF Button */}
        <button
          onClick={onOpenUpload}
          className="flex items-center space-x-1.5 text-xs py-1.5 px-3.5 rounded-lg bg-indigo-600 hover:bg-indigo-500 text-white font-medium shadow-md shadow-indigo-600/20 transition-all active:scale-95"
        >
          <Upload className="w-3.5 h-3.5" />
          <span>Upload PDF</span>
        </button>
      </div>
    </header>
  );
}
