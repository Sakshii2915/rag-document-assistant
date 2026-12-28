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
    <header className="h-16 border-b border-stone-200 bg-white/80 backdrop-blur-md px-6 flex items-center justify-between z-10">
      {/* Active Conversation Title */}
      <div className="flex items-center space-x-3 max-w-md truncate">
        <h2 className="font-semibold text-stone-900 text-sm truncate">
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
                ? 'bg-teal-50 border-teal-300 text-teal-800 font-medium'
                : 'bg-white border-stone-200 text-stone-700 hover:bg-stone-50'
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
            <div className="absolute right-0 mt-2 w-64 bg-white border border-stone-200 rounded-xl shadow-lg py-2 z-50">
              <div className="px-3 py-1.5 border-b border-stone-100 flex items-center justify-between text-[11px] font-medium text-stone-500">
                <span>Filter Retrieval Scope</span>
                {isFiltering && (
                  <button
                    onClick={onClearDocFilter}
                    className="text-teal-700 hover:text-teal-800 text-[10px] font-semibold"
                  >
                    Reset to All
                  </button>
                )}
              </div>

              <div className="max-h-56 overflow-y-auto p-1 space-y-0.5">
                {documents.length === 0 ? (
                  <div className="p-3 text-center text-xs text-stone-500">
                    No documents uploaded.
                  </div>
                ) : (
                  documents.map((doc) => {
                    const isSelected = selectedDocIds.includes(doc.id);
                    return (
                      <div
                        key={doc.id}
                        onClick={() => onToggleDocFilter(doc.id)}
                        className="flex items-center justify-between px-3 py-2 rounded-lg text-xs hover:bg-stone-100 cursor-pointer text-stone-800"
                      >
                        <div className="flex items-center space-x-2 truncate pr-2">
                          <FileText className="w-3.5 h-3.5 text-stone-400 flex-shrink-0" />
                          <span className="truncate">{doc.filename}</span>
                        </div>
                        <div
                          className={`w-4 h-4 rounded border flex items-center justify-center transition-colors ${
                            isSelected
                              ? 'bg-teal-700 border-teal-700 text-white'
                              : 'border-stone-300'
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
          className="flex items-center space-x-1.5 text-xs py-1.5 px-3 rounded-lg bg-white hover:bg-stone-50 text-stone-700 border border-stone-200 transition-colors"
        >
          <Files className="w-3.5 h-3.5 text-stone-500" />
          <span>Documents</span>
        </button>

        {/* Upload PDF Button */}
        <button
          onClick={onOpenUpload}
          className="flex items-center space-x-1.5 text-xs py-1.5 px-3.5 rounded-lg bg-teal-700 hover:bg-teal-800 text-white font-medium shadow-sm transition-all active:scale-95"
        >
          <Upload className="w-3.5 h-3.5" />
          <span>Upload PDF</span>
        </button>
      </div>
    </header>
  );
}
