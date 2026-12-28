import React, { useState } from 'react';
import { 
  User, 
  BookOpen, 
  Bookmark, 
  Copy, 
  Check, 
  FileText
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
            className="border-l-2 border-teal-700 pl-3 py-1 my-1 text-stone-700 italic bg-teal-50/70 rounded-r"
          >
            {renderInlineMarkdown(line.substring(1).trim())}
          </blockquote>
        );
      }

      // Bullet point
      if (line.trim().startsWith('- ') || line.trim().startsWith('* ')) {
        return (
          <li key={idx} className="ml-4 list-disc text-stone-800 my-0.5">
            {renderInlineMarkdown(line.trim().substring(2))}
          </li>
        );
      }

      return (
        <p key={idx} className="my-1 text-stone-800 leading-relaxed">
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
        return <strong key={i} className="text-stone-950 font-semibold">{part.slice(2, -2)}</strong>;
      }
      if (part.startsWith('*') && part.endsWith('*')) {
        return <em key={i} className="text-stone-700 italic">{part.slice(1, -1)}</em>;
      }
      return part;
    });
  };

  return (
    <div className={`py-5 px-4 sm:px-6 flex gap-4 ${isAssistant ? 'bg-white border-y border-stone-200/70' : ''}`}>
      {/* Avatar */}
      <div className="flex-shrink-0 mt-0.5">
        {isAssistant ? (
          <div className="w-8 h-8 rounded-lg bg-teal-700 flex items-center justify-center shadow-sm text-white">
            <BookOpen className="w-4 h-4" />
          </div>
        ) : (
          <div className="w-8 h-8 rounded-lg bg-stone-200 border border-stone-300 flex items-center justify-center text-stone-700">
            <User className="w-4 h-4" />
          </div>
        )}
      </div>

      {/* Message Body */}
      <div className="flex-1 min-w-0 space-y-2">
        <div className="flex items-center justify-between">
          <div className="flex items-center space-x-2">
            <span className="text-xs font-semibold text-stone-900">
              {isAssistant ? 'Document Assistant' : 'You'}
            </span>
            <span className="text-[10px] text-stone-400">
              {formatTimestamp(message.created_at)}
            </span>
          </div>

          <button
            onClick={copyToClipboard}
            title="Copy message"
            className="text-stone-400 hover:text-stone-700 p-1 rounded transition-colors"
          >
            {copied ? <Check className="w-3.5 h-3.5 text-emerald-600" /> : <Copy className="w-3.5 h-3.5" />}
          </button>
        </div>

        {/* Content */}
        <div className="text-xs sm:text-sm font-normal">
          {renderFormattedContent(message.content)}
        </div>

        {/* Sources / Citations list */}
        {isAssistant && message.sources && message.sources.length > 0 && (
          <div className="mt-3 pt-3 border-t border-stone-100">
            <div className="flex items-center gap-1.5 text-[11px] font-semibold text-stone-500 uppercase tracking-wider mb-2">
              <Bookmark className="w-3 h-3 text-teal-700" />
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
                    className="flex items-center space-x-2 px-2.5 py-1.5 rounded-lg bg-[#FAF9F6] hover:bg-teal-50 border border-stone-200 hover:border-teal-300 text-[11px] text-stone-700 transition-all text-left active:scale-95 group"
                  >
                    <FileText className="w-3 h-3 text-teal-700 flex-shrink-0 group-hover:scale-110 transition-transform" />
                    <span className="font-medium text-stone-900 truncate max-w-[160px]">
                      {src.document_name}
                    </span>
                    <span className="px-1.5 py-0.5 rounded bg-stone-200/70 text-stone-700 text-[10px] font-mono">
                      p. {src.page_number}
                    </span>
                    {scorePercent && (
                      <span className="text-[10px] text-teal-700 font-mono font-medium">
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
