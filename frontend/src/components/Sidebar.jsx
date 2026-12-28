import React from 'react';
import { 
  MessageSquare, 
  Plus, 
  Trash2, 
  Files, 
  Database, 
  Cpu, 
  ChevronRight,
  Sparkles
} from 'lucide-react';

export default function Sidebar({
  conversations,
  currentConversationId,
  onSelectConversation,
  onNewConversation,
  onDeleteConversation,
  documentsCount,
  onOpenDocuments,
  health,
}) {
  return (
    <aside className="w-72 bg-slate-900 border-r border-slate-800 flex flex-col h-screen select-none">
      {/* Brand Header */}
      <div className="p-4 border-b border-slate-800 flex items-center justify-between">
        <div className="flex items-center space-x-2.5">
          <div className="w-9 h-9 rounded-xl bg-gradient-to-tr from-indigo-600 to-violet-500 flex items-center justify-center shadow-lg shadow-indigo-500/20">
            <Sparkles className="w-5 h-5 text-white" />
          </div>
          <div>
            <h1 className="font-semibold text-slate-100 text-sm tracking-tight flex items-center gap-1.5">
              DocuRAG AI
              <span className="text-[10px] font-mono bg-indigo-500/10 text-indigo-400 px-1.5 py-0.5 rounded border border-indigo-500/20">
                v1.0
              </span>
            </h1>
            <p className="text-[11px] text-slate-400">Assistant & Vector Search</p>
          </div>
        </div>
      </div>

      {/* Action: New Chat */}
      <div className="p-3">
        <button
          onClick={onNewConversation}
          className="w-full flex items-center justify-center space-x-2 bg-indigo-600 hover:bg-indigo-500 text-white font-medium text-sm py-2.5 px-4 rounded-xl shadow-md shadow-indigo-600/20 transition-all duration-150 active:scale-[0.98]"
        >
          <Plus className="w-4 h-4" />
          <span>New Conversation</span>
        </button>
      </div>

      {/* Conversations Section Header */}
      <div className="px-4 pt-2 pb-1 text-[11px] font-semibold text-slate-400 uppercase tracking-wider flex items-center justify-between">
        <span>Recent Chats</span>
        <span className="text-slate-400 text-xs">{conversations.length}</span>
      </div>

      {/* Conversations List */}
      <div className="flex-1 overflow-y-auto px-2 space-y-1">
        {conversations.length === 0 ? (
          <div className="py-8 text-center text-xs text-slate-400 px-4">
            <MessageSquare className="w-8 h-8 mx-auto mb-2 opacity-30 text-slate-400" />
            No conversations yet. Start asking questions to begin!
          </div>
        ) : (
          conversations.map((conv) => {
            const isActive = conv.id === currentConversationId;
            return (
              <div
                key={conv.id}
                onClick={() => onSelectConversation(conv.id)}
                className={`group flex items-center justify-between px-3 py-2.5 rounded-lg text-xs cursor-pointer transition-all duration-150 ${
                  isActive
                    ? 'bg-indigo-600/15 text-indigo-300 font-medium border border-indigo-500/30'
                    : 'text-slate-300 hover:bg-slate-800/60 hover:text-slate-100'
                }`}
              >
                <div className="flex items-center space-x-2.5 truncate flex-1 min-w-0 pr-2">
                  <MessageSquare className={`w-3.5 h-3.5 flex-shrink-0 ${isActive ? 'text-indigo-400' : 'text-slate-400'}`} />
                  <span className="truncate">{conv.title || 'Conversation'}</span>
                </div>
                
                <div className="flex items-center space-x-1.5 opacity-0 group-hover:opacity-100 transition-opacity">
                  <button
                    onClick={(e) => {
                      e.stopPropagation();
                      onDeleteConversation(conv.id);
                    }}
                    title="Delete Conversation"
                    className="p-1 rounded text-slate-400 hover:text-rose-400 hover:bg-slate-700/50 transition-colors"
                  >
                    <Trash2 className="w-3.5 h-3.5" />
                  </button>
                </div>
              </div>
            );
          })
        )}
      </div>

      {/* Bottom Management Controls */}
      <div className="p-3 border-t border-slate-800 space-y-2 bg-slate-900/80">
        {/* Document Library Button */}
        <button
          onClick={onOpenDocuments}
          className="w-full flex items-center justify-between px-3 py-2 rounded-lg bg-slate-800/80 hover:bg-slate-800 text-slate-200 text-xs transition-colors border border-slate-700/50"
        >
          <div className="flex items-center space-x-2">
            <Files className="w-4 h-4 text-indigo-400" />
            <span className="font-medium">Document Library</span>
          </div>
          <span className="px-2 py-0.5 rounded-full text-[10px] font-semibold bg-indigo-500/20 text-indigo-300">
            {documentsCount} PDFs
          </span>
        </button>

        {/* System Health / Model Pill */}
        <div className="px-3 py-2 rounded-lg bg-slate-950/60 border border-slate-800 text-[11px] text-slate-400 space-y-1">
          <div className="flex items-center justify-between">
            <span className="flex items-center gap-1.5">
              <span className={`w-2 h-2 rounded-full ${health?.status === 'healthy' ? 'bg-emerald-500' : 'bg-amber-500'}`} />
              System Status
            </span>
            <span className="capitalize text-slate-300 font-mono text-[10px]">
              {health?.database?.engine || 'postgres'}
            </span>
          </div>
          <div className="flex items-center justify-between gap-2 text-[10px] text-slate-400">
            <span>Model:</span>
            <span
              className="font-mono text-indigo-400 truncate max-w-[165px]"
              title={
                health?.embeddings?.model
                  ? `${health.embeddings.model} (${health.embeddings.dimension || 384}d)`
                  : 'BAAI/bge-small-en-v1.5 (384d)'
              }
            >
              {health?.embeddings?.model
                ? `${health.embeddings.model} (${health.embeddings.dimension || 384}d)`
                : 'BAAI/bge-small-en-v1.5 (384d)'}
            </span>
          </div>
        </div>
      </div>
    </aside>
  );
}
