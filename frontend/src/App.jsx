import React, { useState, useEffect, useRef } from 'react';
import Sidebar from './components/Sidebar';
import Header from './components/Header';
import ChatMessage from './components/ChatMessage';
import ChatInput from './components/ChatInput';
import EmptyState from './components/EmptyState';
import DocumentUploadModal from './components/DocumentUploadModal';
import DocumentListModal from './components/DocumentListModal';
import CitationModal from './components/CitationModal';
import api from './services/api';
import { Loader2 } from 'lucide-react';

export default function App() {
  // State
  const [conversations, setConversations] = useState([]);
  const [currentConversationId, setCurrentConversationId] = useState(null);
  const [messages, setMessages] = useState([]);
  const [documents, setDocuments] = useState([]);
  const [selectedDocIds, setSelectedDocIds] = useState([]);
  const [health, setHealth] = useState(null);

  // UI State
  const [isLoadingMessages, setIsLoadingMessages] = useState(false);
  const [isGenerating, setIsGenerating] = useState(false);
  const [uploadModalOpen, setUploadModalOpen] = useState(false);
  const [documentsModalOpen, setDocumentsModalOpen] = useState(false);
  const [selectedCitation, setSelectedCitation] = useState(null);

  const messagesEndRef = useRef(null);

  // Auto-scroll to bottom of chat
  const scrollToBottom = () => {
    messagesEndRef.current?.scrollIntoView({ behavior: 'smooth' });
  };

  useEffect(() => {
    scrollToBottom();
  }, [messages, isGenerating]);

  // Initial Data Fetch
  useEffect(() => {
    fetchInitialData();
  }, []);

  const fetchInitialData = async () => {
    try {
      await api.ensureSession().catch(() => null);
      const [healthData, docsData, convsData] = await Promise.all([
        api.getHealth().catch(() => null),
        api.getDocuments().catch(() => []),
        api.getConversations().catch(() => []),
      ]);

      if (healthData) setHealth(healthData);
      if (docsData) setDocuments(docsData);
      if (convsData) {
        setConversations(convsData);
        if (convsData.length > 0) {
          selectConversation(convsData[0].id);
        }
      }
    } catch (err) {
      console.error('Failed to load initial application data:', err);
    }
  };

  const loadDocuments = async () => {
    try {
      const docs = await api.getDocuments();
      setDocuments(docs);
    } catch (err) {
      console.error('Error fetching documents:', err);
    }
  };

  const loadConversations = async () => {
    try {
      const convs = await api.getConversations();
      setConversations(convs);
    } catch (err) {
      console.error('Error fetching conversations:', err);
    }
  };

  const selectConversation = async (conversationId) => {
    setCurrentConversationId(conversationId);
    setIsLoadingMessages(true);
    try {
      const msgs = await api.getConversationMessages(conversationId);
      setMessages(msgs);
    } catch (err) {
      console.error('Failed to load messages for conversation:', err);
      setMessages([]);
    } finally {
      setIsLoadingMessages(false);
    }
  };

  const handleNewConversation = async () => {
    try {
      const newConv = await api.createConversation('New Conversation');
      setConversations([newConv, ...conversations]);
      setCurrentConversationId(newConv.id);
      setMessages([]);
    } catch (err) {
      console.error('Failed to create new conversation:', err);
    }
  };

  const handleDeleteConversation = async (conversationId) => {
    try {
      await api.deleteConversation(conversationId);
      const updated = conversations.filter((c) => c.id !== conversationId);
      setConversations(updated);

      if (currentConversationId === conversationId) {
        if (updated.length > 0) {
          selectConversation(updated[0].id);
        } else {
          setCurrentConversationId(null);
          setMessages([]);
        }
      }
    } catch (err) {
      console.error('Failed to delete conversation:', err);
    }
  };

  const handleSendMessage = async (question) => {
    if (!question.trim() || isGenerating) return;

    // Optimistically append user message
    const tempUserMsg = {
      id: 'temp-' + Date.now(),
      role: 'user',
      content: question,
      created_at: new Date().toISOString(),
    };

    setMessages((prev) => [...prev, tempUserMsg]);
    setIsGenerating(true);

    try {
      const res = await api.askQuestion({
        question,
        conversation_id: currentConversationId,
        document_ids: selectedDocIds.length > 0 ? selectedDocIds : null,
      });

      // Update current conversation id if it was newly created
      if (!currentConversationId || currentConversationId !== res.conversation_id) {
        setCurrentConversationId(res.conversation_id);
      }

      // Append assistant message with citations
      const assistantMsg = {
        id: res.assistant_message_id,
        role: 'assistant',
        content: res.answer,
        sources: res.sources || [],
        created_at: new Date().toISOString(),
      };

      setMessages((prev) => [...prev, assistantMsg]);

      // Refresh conversations list to show updated title / order
      loadConversations();
    } catch (err) {
      const errMsg = err.response?.data?.detail || err.message || 'Error communicating with assistant';
      const errorMsgObj = {
        id: 'err-' + Date.now(),
        role: 'assistant',
        content: `**Error:** ${errMsg}`,
        sources: [],
        created_at: new Date().toISOString(),
      };
      setMessages((prev) => [...prev, errorMsgObj]);
    } finally {
      setIsGenerating(false);
    }
  };

  const handleToggleDocFilter = (docId) => {
    setSelectedDocIds((prev) =>
      prev.includes(docId) ? prev.filter((id) => id !== docId) : [...prev, docId]
    );
  };

  const handleClearDocFilter = () => {
    setSelectedDocIds([]);
  };

  const handleDocumentDeleted = (deletedId) => {
    setDocuments((prev) => prev.filter((d) => d.id !== deletedId));
    setSelectedDocIds((prev) => prev.filter((id) => id !== deletedId));
  };

  const handleUploadSuccess = () => {
    loadDocuments();
  };

  const currentConvTitle = conversations.find((c) => c.id === currentConversationId)?.title;

  return (
    <div className="flex h-screen w-screen overflow-hidden bg-slate-950 font-sans">
      {/* Sidebar */}
      <Sidebar
        conversations={conversations}
        currentConversationId={currentConversationId}
        onSelectConversation={selectConversation}
        onNewConversation={handleNewConversation}
        onDeleteConversation={handleDeleteConversation}
        documentsCount={documents.length}
        onOpenDocuments={() => setDocumentsModalOpen(true)}
        health={health}
      />

      {/* Main Content Area */}
      <div className="flex-1 flex flex-col h-full overflow-hidden bg-slate-900/30">
        {/* Header */}
        <Header
          activeTitle={currentConvTitle}
          documents={documents}
          selectedDocIds={selectedDocIds}
          onToggleDocFilter={handleToggleDocFilter}
          onClearDocFilter={handleClearDocFilter}
          onOpenUpload={() => setUploadModalOpen(true)}
          onOpenDocuments={() => setDocumentsModalOpen(true)}
        />

        {/* Chat / Messages Container */}
        <div className="flex-1 overflow-y-auto flex flex-col">
          {isLoadingMessages ? (
            <div className="flex-1 flex items-center justify-center text-slate-400 text-xs gap-2">
              <Loader2 className="w-5 h-5 animate-spin text-indigo-400" />
              <span>Loading conversation history...</span>
            </div>
          ) : messages.length === 0 ? (
            <EmptyState
              documentsCount={documents.length}
              onOpenUpload={() => setUploadModalOpen(true)}
              onSelectPrompt={handleSendMessage}
            />
          ) : (
            <div className="divide-y divide-slate-800/20 max-w-4xl w-full mx-auto pb-4">
              {messages.map((msg) => (
                <ChatMessage
                  key={msg.id}
                  message={msg}
                  onSelectCitation={(citation) => setSelectedCitation(citation)}
                />
              ))}

              {isGenerating && (
                <div className="py-4 px-6 flex items-center space-x-3 text-xs text-indigo-300">
                  <div className="w-8 h-8 rounded-xl bg-indigo-600/20 text-indigo-400 flex items-center justify-center animate-pulse">
                    <Loader2 className="w-4 h-4 animate-spin" />
                  </div>
                  <span>Searching vector database, retrieving relevant context & synthesizing answer...</span>
                </div>
              )}
              <div ref={messagesEndRef} />
            </div>
          )}
        </div>

        {/* Input Bar */}
        <ChatInput
          onSendMessage={handleSendMessage}
          isLoading={isGenerating}
          disabled={false}
          placeholder={
            documents.length === 0
              ? 'Upload a PDF above to ask questions...'
              : 'Ask a question about your uploaded documents...'
          }
        />
      </div>

      {/* Modals */}
      <DocumentUploadModal
        isOpen={uploadModalOpen}
        onClose={() => setUploadModalOpen(false)}
        onUploadSuccess={handleUploadSuccess}
      />

      <DocumentListModal
        isOpen={documentsModalOpen}
        onClose={() => setDocumentsModalOpen(false)}
        documents={documents}
        onDocumentDeleted={handleDocumentDeleted}
        onOpenUpload={() => setUploadModalOpen(true)}
      />

      <CitationModal
        citation={selectedCitation}
        isOpen={!!selectedCitation}
        onClose={() => setSelectedCitation(null)}
      />
    </div>
  );
}
