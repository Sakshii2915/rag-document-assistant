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
    <div className="fixed inset-0 z-50 flex items-center justify-center p-4 bg-stone-950/40 backdrop-blur-sm animate-fadeIn">
      <div className="relative w-full max-w-lg bg-white border border-stone-200 rounded-2xl shadow-xl p-6 text-stone-900">
        {/* Header */}
        <div className="flex items-center justify-between pb-4 border-b border-stone-200">
          <div className="flex items-center space-x-2.5">
            <div className="w-8 h-8 rounded-lg bg-teal-50 border border-teal-200 flex items-center justify-center text-teal-700">
              <UploadCloud className="w-5 h-5" />
            </div>
            <div>
              <h3 className="text-sm font-semibold text-stone-900">Upload PDF Document</h3>
              <p className="text-xs text-stone-500">Index documents for semantic retrieval and Q&A</p>
            </div>
          </div>
          <button
            onClick={handleClose}
            className="p-1 rounded-lg text-stone-400 hover:text-stone-700 hover:bg-stone-100 transition-colors"
          >
            <X className="w-4 h-4" />
          </button>
        </div>

        {/* Public Demo Privacy Warning */}
        <div className="mt-4 flex items-start space-x-2.5 p-3 rounded-xl bg-amber-50 border border-amber-200 text-amber-900 text-xs leading-relaxed">
          <AlertTriangle className="w-4 h-4 text-amber-600 flex-shrink-0 mt-0.5" />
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
                  ? 'border-teal-600 bg-teal-50/70 scale-[1.01]'
                  : 'border-stone-300 hover:border-stone-400 hover:bg-stone-50'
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
              <div className="w-12 h-12 rounded-full bg-teal-50 border border-teal-200 flex items-center justify-center text-teal-700 mb-3">
                <UploadCloud className="w-6 h-6" />
              </div>
              <p className="text-sm font-medium text-stone-800">
                Click to browse or drag and drop your PDF here
              </p>
              <p className="text-xs text-stone-500 mt-1">
                Supports readable PDFs up to 10MB (scanned OCR not supported)
              </p>
            </div>
          ) : (
            <div className="p-4 rounded-xl bg-[#FAF9F6] border border-stone-200 flex items-center justify-between">
              <div className="flex items-center space-x-3 truncate">
                <div className="w-10 h-10 rounded-lg bg-teal-50 border border-teal-200 text-teal-700 flex items-center justify-center flex-shrink-0">
                  <FileText className="w-5 h-5" />
                </div>
                <div className="truncate">
                  <p className="text-sm font-medium text-stone-900 truncate">{file.name}</p>
                  <p className="text-xs text-stone-500">{formatBytes(file.size)}</p>
                </div>
              </div>
              {statusState === 'idle' && (
                <button
                  onClick={() => setFile(null)}
                  className="p-1.5 rounded-lg text-stone-400 hover:text-rose-600 hover:bg-stone-200/70 transition-colors"
                >
                  <Trash2 className="w-4 h-4" />
                </button>
              )}
            </div>
          )}

          {/* Advanced Chunking Accordion */}
          {statusState === 'idle' && (
            <div className="border border-stone-200 rounded-xl overflow-hidden text-xs">
              <button
                type="button"
                onClick={() => setShowAdvanced(!showAdvanced)}
                className="w-full flex items-center justify-between p-3 bg-[#FAF9F6] hover:bg-stone-100 text-stone-700 transition-colors"
              >
                <div className="flex items-center space-x-2">
                  <Sliders className="w-3.5 h-3.5 text-teal-700" />
                  <span>Advanced Chunking Parameters</span>
                </div>
                <span className="text-[10px] text-stone-500">
                  {showAdvanced ? 'Hide' : 'Configure'}
                </span>
              </button>

              {showAdvanced && (
                <div className="p-3 bg-white border-t border-stone-200 space-y-3">
                  <div>
                    <div className="flex justify-between mb-1 text-stone-700">
                      <span>Chunk Size (chars):</span>
                      <span className="font-mono text-teal-700 font-medium">{chunkSize}</span>
                    </div>
                    <input
                      type="range"
                      min="200"
                      max="1500"
                      step="50"
                      value={chunkSize}
                      onChange={(e) => setChunkSize(Number(e.target.value))}
                      className="w-full accent-teal-700"
                    />
                  </div>

                  <div>
                    <div className="flex justify-between mb-1 text-stone-700">
                      <span>Chunk Overlap (chars):</span>
                      <span className="font-mono text-teal-700 font-medium">{chunkOverlap}</span>
                    </div>
                    <input
                      type="range"
                      min="20"
                      max="300"
                      step="10"
                      value={chunkOverlap}
                      onChange={(e) => setChunkOverlap(Number(e.target.value))}
                      className="w-full accent-teal-700"
                    />
                  </div>
                </div>
              )}
            </div>
          )}

          {/* Progress / Status feedback */}
          {statusState === 'uploading' && (
            <div className="space-y-2">
              <div className="flex justify-between text-xs text-stone-700">
                <span>Uploading...</span>
                <span className="font-mono">{uploadProgress}%</span>
              </div>
              <div className="w-full bg-stone-200 h-2 rounded-full overflow-hidden">
                <div
                  className="bg-teal-700 h-full transition-all duration-200 rounded-full"
                  style={{ width: `${uploadProgress}%` }}
                />
              </div>
            </div>
          )}

          {statusState === 'processing' && (
            <div className="p-3.5 rounded-xl bg-teal-50 border border-teal-200 flex items-center space-x-3 text-xs text-teal-800">
              <Loader2 className="w-4 h-4 text-teal-700 animate-spin flex-shrink-0" />
              <span>{statusMessage}</span>
            </div>
          )}

          {statusState === 'success' && (
            <div className="p-3.5 rounded-xl bg-emerald-50 border border-emerald-200 flex items-center space-x-3 text-xs text-emerald-800">
              <CheckCircle className="w-4 h-4 text-emerald-700 flex-shrink-0" />
              <span>{statusMessage}</span>
            </div>
          )}

          {errorMessage && (
            <div className="p-3.5 rounded-xl bg-rose-50 border border-rose-200 flex items-start space-x-2.5 text-xs text-rose-700">
              <AlertTriangle className="w-4 h-4 text-rose-600 flex-shrink-0 mt-0.5" />
              <div>
                <p className="font-medium text-rose-800">Processing Error</p>
                <p className="mt-0.5 opacity-90">{errorMessage}</p>
              </div>
            </div>
          )}
        </div>

        {/* Footer Actions */}
        <div className="mt-6 flex items-center justify-end space-x-3 pt-4 border-t border-stone-200">
          <button
            onClick={handleClose}
            disabled={statusState === 'uploading' || statusState === 'processing'}
            className="px-4 py-2 text-xs font-medium text-stone-600 hover:text-stone-900 rounded-lg hover:bg-stone-100 transition-colors disabled:opacity-50"
          >
            Cancel
          </button>
          <button
            onClick={handleUpload}
            disabled={!file || statusState === 'uploading' || statusState === 'processing'}
            className="px-4 py-2 text-xs font-medium bg-teal-700 hover:bg-teal-800 disabled:opacity-50 disabled:pointer-events-none text-white rounded-lg shadow-sm transition-all active:scale-95 flex items-center space-x-2"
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
