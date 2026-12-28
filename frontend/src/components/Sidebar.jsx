import React from 'react';
import { 
  MessageSquare, 
  Plus, 
  Trash2, 
  Files, 
  BookOpen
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
    <aside className="w-72 bg-[#F4F2ED] border-r border-[#E5E2DC] flex flex-col h-screen select-none">
      {/* Brand Header */}
      <div className="p-4 border-b border-[#E5E2DC] flex items-center justify-between">
        <div className="flex items-center space-x-2.5">
          <div className="w-9 h-9 rounded-lg bg-teal-700 flex items-center justify-center shadow-sm">
            <BookOpen className="w-4 h-4 text-white" />
          </div>
          <div>
            <h1 className="font-semibold text-stone-900 text-sm tracking-tight flex items-center gap-1.5">
              DocuRAG
              <span className="text-[10px] font-mono bg-stone-200/80 text-stone-600 px-1.5 py-0.5 rounded">
                v1.0
              </span>
            </h1>
            <p className="text-[11px] text-stone-500">Document Q&A Workspace</p>
          </div>
        </div>
      </div>

      {/* Action: New Chat */}
      <div className="p-3">
        <button
          onClick={onNewConversation}
          className="w-full flex items-center justify-center space-x-2 bg-stone-900 hover:bg-stone-800 text-white font-medium text-sm py-2.5 px-4 rounded-lg shadow-sm transition-all duration-150 active:scale-[0.98]"
        >
          <Plus className="w-4 h-4" />
          <span>New Conversation</span>
        </button>
      </div>

      {/* Conversations Section Header */}
      <div className="px-4 pt-2 pb-1 text-[11px] font-semibold text-stone-500 uppercase tracking-wider flex items-center justify-between">
        <span>Recent Chats</span>
        <span className="text-stone-500 text-xs">{conversations.length}</span>
      </div>

      {/* Conversations List */}
      <div className="flex-1 overflow-y-auto px-2 space-y-1">
        {conversations.length === 0 ? (
          <div className="py-8 text-center text-xs text-stone-500 px-4">
            <MessageSquare className="w-7 h-7 mx-auto mb-2 opacity-30 text-stone-500" />
            No conversations yet. Start asking questions to begin.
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
                    ? 'bg-white text-stone-900 font-medium border border-stone-200 shadow-sm'
                    : 'text-stone-600 hover:bg-stone-200/60 hover:text-stone-900'
                }`}
              >
                <div className="flex items-center space-x-2.5 truncate flex-1 min-w-0 pr-2">
                  <MessageSquare className={`w-3.5 h-3.5 flex-shrink-0 ${isActive ? 'text-teal-700' : 'text-stone-400'}`} />
                  <span className="truncate">{conv.title || 'Conversation'}</span>
                </div>
                
                <div className="flex items-center space-x-1.5 opacity-0 group-hover:opacity-100 transition-opacity">
                  <button
                    onClick={(e) => {
                      e.stopPropagation();
                      onDeleteConversation(conv.id);
                    }}
                    title="Delete Conversation"
                    className="p-1 rounded text-stone-400 hover:text-rose-600 hover:bg-stone-200 transition-colors"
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
      <div className="p-3 border-t border-[#E5E2DC] space-y-2 bg-[#EFECE6]">
        {/* Document Library Button */}
        <button
          onClick={onOpenDocuments}
          className="w-full flex items-center justify-between px-3 py-2 rounded-lg bg-white hover:bg-stone-50 text-stone-800 text-xs transition-colors border border-stone-200 shadow-sm"
        >
          <div className="flex items-center space-x-2">
            <Files className="w-4 h-4 text-teal-700" />
            <span className="font-medium">Document Library</span>
          </div>
          <span className="px-2 py-0.5 rounded-full text-[10px] font-semibold bg-teal-50 text-teal-700 border border-teal-200">
            {documentsCount} PDFs
          </span>
        </button>

        {/* System Health / Model Pill */}
        <div className="px-3 py-2 rounded-lg bg-white/80 border border-stone-200 text-[11px] text-stone-600 space-y-1">
          <div className="flex items-center justify-between">
            <span className="flex items-center gap-1.5">
              <span className={`w-2 h-2 rounded-full ${health?.status === 'healthy' ? 'bg-emerald-600' : 'bg-amber-500'}`} />
              System Status
            </span>
            <span className="capitalize text-stone-800 font-mono text-[10px]">
              {health?.database?.engine || 'postgres'}
            </span>
          </div>
          <div className="flex items-center justify-between gap-2 text-[10px] text-stone-500">
            <span>Model:</span>
            <span
              className="font-mono text-teal-700 truncate max-w-[165px]"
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
