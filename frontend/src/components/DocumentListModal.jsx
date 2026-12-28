import React, { useState } from 'react';
import { 
  X, 
  Files, 
  Trash2, 
  FileText, 
  CheckCircle, 
  Clock, 
  AlertCircle,
  Calendar,
  Layers,
  HardDrive,
  Loader2
} from 'lucide-react';
import api from '../services/api';

export default function DocumentListModal({ 
  isOpen, 
  onClose, 
  documents, 
  onDocumentDeleted, 
  onOpenUpload 
}) {
  const [deletingId, setDeletingId] = useState(null);
  const [error, setError] = useState('');

  if (!isOpen) return null;

  const handleDelete = async (docId, filename) => {
    if (!window.confirm(`Are you sure you want to delete "${filename}"? All associated vector embeddings and chunks will be permanently removed.`)) {
      return;
    }

    setDeletingId(docId);
    setError('');

    try {
      await api.deleteDocument(docId);
      if (onDocumentDeleted) onDocumentDeleted(docId);
    } catch (err) {
      setError(err.response?.data?.detail || err.message || 'Failed to delete document');
    } finally {
      setDeletingId(null);
    }
  };

  const formatBytes = (bytes) => {
    if (!bytes) return '0 B';
    if (bytes < 1024) return bytes + ' B';
    if (bytes < 1024 * 1024) return (bytes / 1024).toFixed(1) + ' KB';
    return (bytes / (1024 * 1024)).toFixed(2) + ' MB';
  };

  const formatDate = (isoStr) => {
    if (!isoStr) return '';
    const date = new Date(isoStr);
    return date.toLocaleDateString(undefined, { 
      month: 'short', 
      day: 'numeric', 
      year: 'numeric',
      hour: '2-digit',
      minute: '2-digit'
    });
  };

  const renderStatusBadge = (status) => {
    switch (status) {
      case 'completed':
        return (
          <span className="inline-flex items-center gap-1 px-2 py-0.5 rounded-full text-[10px] font-medium bg-emerald-50 text-emerald-700 border border-emerald-200">
            <CheckCircle className="w-3 h-3" /> Indexed
          </span>
        );
      case 'processing':
        return (
          <span className="inline-flex items-center gap-1 px-2 py-0.5 rounded-full text-[10px] font-medium bg-teal-50 text-teal-700 border border-teal-200">
            <Loader2 className="w-3 h-3 animate-spin" /> Processing
          </span>
        );
      case 'failed':
        return (
          <span className="inline-flex items-center gap-1 px-2 py-0.5 rounded-full text-[10px] font-medium bg-rose-50 text-rose-700 border border-rose-200">
            <AlertCircle className="w-3 h-3" /> Failed
          </span>
        );
      default:
        return (
          <span className="inline-flex items-center gap-1 px-2 py-0.5 rounded-full text-[10px] font-medium bg-stone-100 text-stone-600">
            <Clock className="w-3 h-3" /> Pending
          </span>
        );
    }
  };

  return (
    <div className="fixed inset-0 z-50 flex items-center justify-center p-4 bg-stone-950/40 backdrop-blur-sm animate-fadeIn">
      <div className="relative w-full max-w-3xl bg-white border border-stone-200 rounded-2xl shadow-xl p-6 text-stone-900 flex flex-col max-h-[85vh]">
        {/* Header */}
        <div className="flex items-center justify-between pb-4 border-b border-stone-200 flex-shrink-0">
          <div className="flex items-center space-x-2.5">
            <div className="w-8 h-8 rounded-lg bg-teal-50 border border-teal-200 flex items-center justify-center text-teal-700">
              <Files className="w-5 h-5" />
            </div>
            <div>
              <h3 className="text-sm font-semibold text-stone-900">Document Management</h3>
              <p className="text-xs text-stone-500">
                {documents.length} document{documents.length === 1 ? '' : 's'} stored in PostgreSQL & vector store
              </p>
            </div>
          </div>
          <button
            onClick={onClose}
            className="p-1 rounded-lg text-stone-400 hover:text-stone-700 hover:bg-stone-100 transition-colors"
          >
            <X className="w-4 h-4" />
          </button>
        </div>

        {error && (
          <div className="mt-4 p-3 bg-rose-50 border border-rose-200 text-rose-700 text-xs rounded-lg">
            {error}
          </div>
        )}

        {/* Documents Table / Cards */}
        <div className="mt-4 overflow-y-auto flex-1 space-y-3 pr-1">
          {documents.length === 0 ? (
            <div className="py-16 text-center">
              <Files className="w-12 h-12 mx-auto mb-3 opacity-25 text-stone-400" />
              <p className="text-sm font-medium text-stone-800">No documents in library</p>
              <p className="text-xs text-stone-500 mt-1 max-w-sm mx-auto">
                Upload your research papers, corporate reports, or manuals to enable vector search and Q&A.
              </p>
              <button
                onClick={() => {
                  onClose();
                  onOpenUpload();
                }}
                className="mt-4 px-4 py-2 bg-teal-700 hover:bg-teal-800 text-white text-xs font-medium rounded-lg shadow-sm transition-all active:scale-95"
              >
                Upload First PDF
              </button>
            </div>
          ) : (
            documents.map((doc) => {
              const isDeleting = deletingId === doc.id;
              return (
                <div
                  key={doc.id}
                  className="p-4 rounded-xl bg-[#FAF9F6] border border-stone-200 hover:border-stone-300 transition-all flex items-center justify-between group"
                >
                  <div className="flex items-center space-x-3.5 truncate pr-4">
                    <div className="w-10 h-10 rounded-lg bg-teal-50 border border-teal-200 text-teal-700 flex items-center justify-center flex-shrink-0">
                      <FileText className="w-5 h-5" />
                    </div>
                    <div className="truncate">
                      <div className="flex items-center gap-2">
                        <h4 className="text-sm font-medium text-stone-900 truncate">{doc.filename}</h4>
                        {renderStatusBadge(doc.processing_status)}
                      </div>

                      <div className="flex items-center gap-4 mt-1 text-[11px] text-stone-500">
                        <span className="flex items-center gap-1">
                          <HardDrive className="w-3 h-3 text-stone-400" />
                          {formatBytes(doc.file_size)}
                        </span>
                        <span className="flex items-center gap-1">
                          <Layers className="w-3 h-3 text-stone-400" />
                          {doc.total_chunks} Chunks ({doc.total_pages} Pages)
                        </span>
                        <span className="flex items-center gap-1">
                          <Calendar className="w-3 h-3 text-stone-400" />
                          {formatDate(doc.upload_timestamp)}
                        </span>
                      </div>

                      {doc.error_message && (
                        <p className="text-[11px] text-rose-600 mt-1 truncate">
                          Error: {doc.error_message}
                        </p>
                      )}
                    </div>
                  </div>

                  <div className="flex items-center space-x-2 flex-shrink-0">
                    <button
                      onClick={() => handleDelete(doc.id, doc.filename)}
                      disabled={isDeleting}
                      title="Delete document and remove all vector embeddings"
                      className="p-2 rounded-lg text-stone-400 hover:text-rose-600 hover:bg-stone-200/70 transition-colors disabled:opacity-50"
                    >
                      {isDeleting ? (
                        <Loader2 className="w-4 h-4 animate-spin text-rose-600" />
                      ) : (
                        <Trash2 className="w-4 h-4" />
                      )}
                    </button>
                  </div>
                </div>
              );
            })
          )}
        </div>

        {/* Footer */}
        <div className="mt-4 pt-4 border-t border-stone-200 flex items-center justify-between text-xs text-stone-500 flex-shrink-0">
          <span>Deleting a document cascades to all chunks and embeddings.</span>
          <button
            onClick={onClose}
            className="px-4 py-1.5 bg-stone-900 hover:bg-stone-800 text-white rounded-lg transition-colors"
          >
            Close
          </button>
        </div>
      </div>
    </div>
  );
}
