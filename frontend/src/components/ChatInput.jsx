import React, { useState, useRef, useEffect } from 'react';
import { Send, Loader2 } from 'lucide-react';

export default function ChatInput({ onSendMessage, isLoading, disabled, placeholder }) {
  const [input, setInput] = useState('');
  const textareaRef = useRef(null);

  useEffect(() => {
    if (textareaRef.current) {
      textareaRef.current.style.height = 'auto';
      textareaRef.current.style.height = `${Math.min(textareaRef.current.scrollHeight, 140)}px`;
    }
  }, [input]);

  const handleSubmit = (e) => {
    e?.preventDefault();
    if (!input.trim() || isLoading || disabled) return;
    onSendMessage(input.trim());
    setInput('');
    if (textareaRef.current) {
      textareaRef.current.style.height = 'auto';
    }
  };

  const handleKeyDown = (e) => {
    if (e.key === 'Enter' && !e.shiftKey) {
      e.preventDefault();
      handleSubmit();
    }
  };

  return (
    <div className="p-4 bg-[#FAF9F6] border-t border-stone-200">
      <form onSubmit={handleSubmit} className="relative max-w-4xl mx-auto">
        <div className="relative rounded-xl bg-white border border-stone-300 shadow-sm focus-within:border-teal-700 focus-within:ring-2 focus-within:ring-teal-700/15 transition-all">
          <textarea
            ref={textareaRef}
            rows={1}
            value={input}
            onChange={(e) => setInput(e.target.value)}
            onKeyDown={handleKeyDown}
            disabled={disabled || isLoading}
            placeholder={placeholder || "Ask a question about your uploaded documents..."}
            className="w-full bg-transparent px-4 py-3.5 pr-14 text-sm text-stone-900 placeholder-stone-400 focus:outline-none resize-none max-h-36 disabled:opacity-50"
          />

          <button
            type="submit"
            disabled={!input.trim() || isLoading || disabled}
            className="absolute right-2.5 bottom-2.5 p-2 rounded-lg bg-teal-700 hover:bg-teal-800 disabled:opacity-30 disabled:pointer-events-none text-white shadow-sm transition-all active:scale-95"
          >
            {isLoading ? (
              <Loader2 className="w-4 h-4 animate-spin" />
            ) : (
              <Send className="w-4 h-4" />
            )}
          </button>
        </div>

        <div className="mt-2 text-center text-[11px] text-stone-500">
          Answers are grounded in retrieved document excerpts with page citations.
        </div>
      </form>
    </div>
  );
}
