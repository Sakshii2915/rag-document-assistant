import React, { useState, useRef } from 'react';
import { 
  X, 
  UploadCloud, 
  FileText, 
  CheckCircle, 
  AlertTriangle, 
  Sliders, 
  Loader2,
  Trash2
} from 'lucide-react';
import api from '../services/api';

export default function DocumentUploadModal({ isOpen, onClose, onUploadSuccess }) {
  const [file, setFile] = useState(null);
  const [chunkSize, setChunkSize] = useState(600);
  const [chunkOverlap, setChunkOverlap] = useState(100);
  const [showAdvanced, setShowAdvanced] = useState(false);
  const [isDragging, setIsDragging] = useState(false);
  
  const [uploadProgress, setUploadProgress] = useState(0);
  const [statusState, setStatusState] = useState('idle'); // idle, uploading, processing, success, error
  const [statusMessage, setStatusMessage] = useState('');
  const [errorMessage, setErrorMessage] = useState('');

  const fileInputRef = useRef(null);

  if (!isOpen) return null;

  const handleDragOver = (e) => {
    e.preventDefault();
    setIsDragging(true);
  };

  const handleDragLeave = () => {
    setIsDragging(false);
  };

  const handleDrop = (e) => {
    e.preventDefault();
    setIsDragging(false);
    if (e.dataTransfer.files && e.dataTransfer.files.length > 0) {
      handleFileSelected(e.dataTransfer.files[0]);
    }
  };

  const handleFileSelected = (selectedFile) => {
    setErrorMessage('');
    if (!selectedFile.name.toLowerCase().endsWith('.pdf')) {
      setErrorMessage('Invalid file format. Only PDF files are supported.');
      return;
    }
    if (selectedFile.size > 10 * 1024 * 1024) {
      setErrorMessage('File size exceeds the 10MB limit.');
      return;
    }
    setFile(selectedFile);
  };

  const handleUpload = async () => {
    if (!file) return;

    setStatusState('uploading');
    setUploadProgress(0);
    setStatusMessage('Uploading document...');
    setErrorMessage('');

    try {
      // Step 1: Uploading
      const result = await api.uploadDocument(
        file,
        chunkSize,
        chunkOverlap,
        (progress) => {
          setUploadProgress(progress);
          if (progress === 100) {
            setStatusState('processing');
            setStatusMessage('Extracting pages with PyMuPDF, generating embeddings & indexing in pgvector...');
          }
        }
      );

      setStatusState('success');
      setStatusMessage(result.message || 'Document indexed successfully!');
      
      // Notify parent to refresh document list
      setTimeout(() => {
        if (onUploadSuccess) onUploadSuccess(result.document);
        handleClose();
      }, 1400);

    } catch (err) {
      setStatusState('error');
      const errDetail = err.response?.data?.detail || err.message || 'Failed to process document';
      setErrorMessage(errDetail);
    }
  };

  const handleClose = () => {
    setFile(null);
    setStatusState('idle');
    setUploadProgress(0);
    setErrorMessage('');
    onClose();
  };

  const formatBytes = (bytes) => {
    if (bytes < 1024) return bytes + ' B';
    if (bytes < 1024 * 1024) return (bytes / 1024).toFixed(1) + ' KB';
    return (bytes / (1024 * 1024)).toFixed(2) + ' MB';
  };

  return (
    <div className="fixed inset-0 z-50 flex items-center justify-center p-4 bg-slate-950/80 backdrop-blur-sm animate-fadeIn">
      <div className="relative w-full max-w-lg bg-slate-900 border border-slate-800 rounded-2xl shadow-2xl p-6 text-slate-100">
        {/* Header */}
        <div className="flex items-center justify-between pb-4 border-b border-slate-800">
          <div className="flex items-center space-x-2.5">
            <div className="w-8 h-8 rounded-lg bg-indigo-500/10 flex items-center justify-center text-indigo-400">
              <UploadCloud className="w-5 h-5" />
            </div>
            <div>
              <h3 className="text-sm font-semibold text-slate-100">Upload PDF Document</h3>
              <p className="text-xs text-slate-400">Index documents for semantic retrieval and Q&A</p>
            </div>
          </div>
          <button
            onClick={handleClose}
            className="p-1 rounded-lg text-slate-400 hover:text-slate-200 hover:bg-slate-800 transition-colors"
          >
            <X className="w-4 h-4" />
          </button>
        </div>

        {/* Public Demo Privacy Warning */}
        <div className="mt-4 flex items-start space-x-2.5 p-3 rounded-xl bg-amber-500/10 border border-amber-500/30 text-amber-200 text-xs leading-relaxed">
          <AlertTriangle className="w-4 h-4 text-amber-400 flex-shrink-0 mt-0.5" />
          <span>
            <strong>Public Demo Notice:</strong> Uploaded documents are indexed in a shared demo workspace. Do not upload confidential, private, or sensitive files.
          </span>
        </div>

        {/* Upload Dropzone */}
        <div className="mt-4 space-y-4">
          {!file ? (
            <div
              onDragOver={handleDragOver}
              onDragLeave={handleDragLeave}
              onDrop={handleDrop}
              onClick={() => fileInputRef.current?.click()}
              className={`border-2 border-dashed rounded-xl p-8 flex flex-col items-center justify-center text-center cursor-pointer transition-all duration-200 ${
                isDragging
                  ? 'border-indigo-500 bg-indigo-500/10 scale-[1.01]'
                  : 'border-slate-700 hover:border-slate-500 hover:bg-slate-800/40'
              }`}
            >
              <input
                ref={fileInputRef}
                type="file"
                accept=".pdf"
                className="hidden"
                onChange={(e) => {
                  if (e.target.files && e.target.files[0]) {
                    handleFileSelected(e.target.files[0]);
                  }
                }}
              />
              <div className="w-12 h-12 rounded-full bg-indigo-600/10 flex items-center justify-center text-indigo-400 mb-3">
                <UploadCloud className="w-6 h-6" />
              </div>
              <p className="text-sm font-medium text-slate-200">
                Click to browse or drag and drop your PDF here
              </p>
              <p className="text-xs text-slate-400 mt-1">
                Supports readable PDFs up to 10MB (scanned OCR not supported)
              </p>
            </div>
          ) : (
            <div className="p-4 rounded-xl bg-slate-800/60 border border-slate-700 flex items-center justify-between">
              <div className="flex items-center space-x-3 truncate">
                <div className="w-10 h-10 rounded-lg bg-indigo-600/20 text-indigo-400 flex items-center justify-center flex-shrink-0">
                  <FileText className="w-5 h-5" />
                </div>
                <div className="truncate">
                  <p className="text-sm font-medium text-slate-100 truncate">{file.name}</p>
                  <p className="text-xs text-slate-400">{formatBytes(file.size)}</p>
                </div>
              </div>
              {statusState === 'idle' && (
                <button
                  onClick={() => setFile(null)}
                  className="p-1.5 rounded-lg text-slate-400 hover:text-rose-400 hover:bg-slate-700/60 transition-colors"
                >
                  <Trash2 className="w-4 h-4" />
                </button>
              )}
            </div>
          )}

          {/* Advanced Chunking Accordion */}
          {statusState === 'idle' && (
            <div className="border border-slate-800 rounded-xl overflow-hidden text-xs">
              <button
                type="button"
                onClick={() => setShowAdvanced(!showAdvanced)}
                className="w-full flex items-center justify-between p-3 bg-slate-850 hover:bg-slate-800 text-slate-300 transition-colors"
              >
                <div className="flex items-center space-x-2">
                  <Sliders className="w-3.5 h-3.5 text-indigo-400" />
                  <span>Advanced Chunking Parameters</span>
                </div>
                <span className="text-[10px] text-slate-400">
                  {showAdvanced ? 'Hide' : 'Configure'}
                </span>
              </button>

              {showAdvanced && (
                <div className="p-3 bg-slate-900 border-t border-slate-800 space-y-3">
                  <div>
                    <div className="flex justify-between mb-1 text-slate-300">
                      <span>Chunk Size (chars):</span>
                      <span className="font-mono text-indigo-400">{chunkSize}</span>
                    </div>
                    <input
                      type="range"
                      min="200"
                      max="1500"
                      step="50"
                      value={chunkSize}
                      onChange={(e) => setChunkSize(Number(e.target.value))}
                      className="w-full accent-indigo-500"
                    />
                  </div>

                  <div>
                    <div className="flex justify-between mb-1 text-slate-300">
                      <span>Chunk Overlap (chars):</span>
                      <span className="font-mono text-indigo-400">{chunkOverlap}</span>
                    </div>
                    <input
                      type="range"
                      min="20"
                      max="300"
                      step="10"
                      value={chunkOverlap}
                      onChange={(e) => setChunkOverlap(Number(e.target.value))}
                      className="w-full accent-indigo-500"
                    />
                  </div>
                </div>
              )}
            </div>
          )}

          {/* Progress / Status feedback */}
          {statusState === 'uploading' && (
            <div className="space-y-2">
              <div className="flex justify-between text-xs text-slate-300">
                <span>Uploading...</span>
                <span className="font-mono">{uploadProgress}%</span>
              </div>
              <div className="w-full bg-slate-800 h-2 rounded-full overflow-hidden">
                <div
                  className="bg-indigo-600 h-full transition-all duration-200 rounded-full"
                  style={{ width: `${uploadProgress}%` }}
                />
              </div>
            </div>
          )}

          {statusState === 'processing' && (
            <div className="p-3.5 rounded-xl bg-indigo-500/10 border border-indigo-500/30 flex items-center space-x-3 text-xs text-indigo-200">
              <Loader2 className="w-4 h-4 text-indigo-400 animate-spin flex-shrink-0" />
              <span>{statusMessage}</span>
            </div>
          )}

          {statusState === 'success' && (
            <div className="p-3.5 rounded-xl bg-emerald-500/10 border border-emerald-500/30 flex items-center space-x-3 text-xs text-emerald-200">
              <CheckCircle className="w-4 h-4 text-emerald-400 flex-shrink-0" />
              <span>{statusMessage}</span>
            </div>
          )}

          {errorMessage && (
            <div className="p-3.5 rounded-xl bg-rose-500/10 border border-rose-500/30 flex items-start space-x-2.5 text-xs text-rose-300">
              <AlertTriangle className="w-4 h-4 text-rose-400 flex-shrink-0 mt-0.5" />
              <div>
                <p className="font-medium text-rose-200">Processing Error</p>
                <p className="mt-0.5 opacity-90">{errorMessage}</p>
              </div>
            </div>
          )}
        </div>

        {/* Footer Actions */}
        <div className="mt-6 flex items-center justify-end space-x-3 pt-4 border-t border-slate-800">
          <button
            onClick={handleClose}
            disabled={statusState === 'uploading' || statusState === 'processing'}
            className="px-4 py-2 text-xs font-medium text-slate-300 hover:text-white rounded-lg hover:bg-slate-800 transition-colors disabled:opacity-50"
          >
            Cancel
          </button>
          <button
            onClick={handleUpload}
            disabled={!file || statusState === 'uploading' || statusState === 'processing'}
            className="px-4 py-2 text-xs font-medium bg-indigo-600 hover:bg-indigo-500 disabled:opacity-50 disabled:pointer-events-none text-white rounded-lg shadow-md shadow-indigo-600/20 transition-all active:scale-95 flex items-center space-x-2"
          >
            {(statusState === 'uploading' || statusState === 'processing') && (
              <Loader2 className="w-3.5 h-3.5 animate-spin" />
            )}
            <span>Process & Index PDF</span>
          </button>
        </div>
      </div>
    </div>
  );
}
