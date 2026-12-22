import React, { useState } from 'react';
import { 
  User, 
  Sparkles, 
  Bookmark, 
  Copy, 
  Check, 
  FileText,
  AlertCircle
} from 'lucide-react';

export default function ChatMessage({ message, onSelectCitation }) {
  const [copied, setCopied] = useState(false);
  const isAssistant = message.role === 'assistant';

  const copyToClipboard = () => {
    navigator.clipboard.writeText(message.content);
    setCopied(true);
    setTimeout(() => setCopied(false), 2000);
  };

  const formatTimestamp = (isoStr) => {
    if (!isoStr) return '';
    const d = new Date(isoStr);
    return d.toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' });
  };

  // Render assistant content with simple markdown support (bold, blockquotes, bullets)
  const renderFormattedContent = (content) => {
    if (!content) return null;

    const lines = content.split('\n');
    return lines.map((line, idx) => {
      // Empty line
      if (!line.trim()) {
        return <div key={idx} className="h-2" />;
      }

      // Blockquote
      if (line.startsWith('>')) {
        return (
          <blockquote 
            key={idx} 
            className="border-l-2 border-indigo-500 pl-3 py-1 my-1 text-slate-300 italic bg-indigo-500/5 rounded-r"
          >
            {renderInlineMarkdown(line.substring(1).trim())}
          </blockquote>
        );
      }

      // Bullet point
      if (line.trim().startsWith('- ') || line.trim().startsWith('* ')) {
        return (
          <li key={idx} className="ml-4 list-disc text-slate-200 my-0.5">
            {renderInlineMarkdown(line.trim().substring(2))}
          </li>
        );
      }

      return (
        <p key={idx} className="my-1 text-slate-200 leading-relaxed">
          {renderInlineMarkdown(line)}
        </p>
      );
    });
  };

  // Inline formatting helper for **bold** and *italic*
  const renderInlineMarkdown = (text) => {
    const parts = text.split(/(\*\*.*?\*\*|\*.*?\*)/g);
    return parts.map((part, i) => {
      if (part.startsWith('**') && part.endsWith('**')) {
        return <strong key={i} className="text-white font-semibold">{part.slice(2, -2)}</strong>;
      }
      if (part.startsWith('*') && part.endsWith('*')) {
        return <em key={i} className="text-indigo-200 italic">{part.slice(1, -1)}</em>;
      }
      return part;
    });
  };

  return (
    <div className={`py-4 px-4 sm:px-6 flex gap-4 ${isAssistant ? 'bg-slate-900/40 border-y border-slate-800/40' : ''}`}>
      {/* Avatar */}
      <div className="flex-shrink-0 mt-0.5">
        {isAssistant ? (
          <div className="w-8 h-8 rounded-xl bg-gradient-to-tr from-indigo-600 to-violet-500 flex items-center justify-center shadow-md shadow-indigo-600/20 text-white">
            <Sparkles className="w-4 h-4" />
          </div>
        ) : (
          <div className="w-8 h-8 rounded-xl bg-slate-800 border border-slate-700 flex items-center justify-center text-slate-300">
            <User className="w-4 h-4" />
          </div>
        )}
      </div>

      {/* Message Body */}
      <div className="flex-1 min-w-0 space-y-2">
        <div className="flex items-center justify-between">
          <div className="flex items-center space-x-2">
            <span className="text-xs font-semibold text-slate-200">
              {isAssistant ? 'Document Assistant' : 'You'}
            </span>
            <span className="text-[10px] text-slate-400">
              {formatTimestamp(message.created_at)}
            </span>
          </div>

          <button
            onClick={copyToClipboard}
            title="Copy message"
            className="text-slate-400 hover:text-slate-300 p-1 rounded transition-colors"
          >
            {copied ? <Check className="w-3.5 h-3.5 text-emerald-400" /> : <Copy className="w-3.5 h-3.5" />}
          </button>
        </div>

        {/* Content */}
        <div className="text-xs sm:text-sm font-normal">
          {renderFormattedContent(message.content)}
        </div>

        {/* Sources / Citations list */}
        {isAssistant && message.sources && message.sources.length > 0 && (
          <div className="mt-3 pt-3 border-t border-slate-800/60">
            <div className="flex items-center gap-1.5 text-[11px] font-semibold text-slate-400 uppercase tracking-wider mb-2">
              <Bookmark className="w-3 h-3 text-indigo-400" />
              <span>Grounding Sources ({message.sources.length} cited)</span>
            </div>

            <div className="flex flex-wrap gap-2">
              {message.sources.map((src, idx) => {
                const scorePercent = src.similarity_score !== undefined
                  ? Math.round(src.similarity_score * 100)
                  : null;

                return (
                  <button
                    key={idx}
                    onClick={() => onSelectCitation(src)}
                    className="flex items-center space-x-2 px-2.5 py-1.5 rounded-lg bg-slate-800/80 hover:bg-slate-750 border border-slate-700/80 hover:border-indigo-500/50 text-[11px] text-slate-300 transition-all text-left active:scale-95 group"
                  >
                    <FileText className="w-3 h-3 text-indigo-400 flex-shrink-0 group-hover:scale-110 transition-transform" />
                    <span className="font-medium text-slate-200 truncate max-w-[160px]">
                      {src.document_name}
                    </span>
                    <span className="px-1.5 py-0.5 rounded bg-slate-700/60 text-slate-300 text-[10px] font-mono">
                      p. {src.page_number}
                    </span>
                    {scorePercent !== null && scorePercent !== undefined && (
                      <span className="text-[10px] text-indigo-400 font-mono">
                        {scorePercent}%
                      </span>
                    )}
                  </button>
                );
              })}
            </div>
          </div>
        )}
      </div>
    </div>
  );
}
