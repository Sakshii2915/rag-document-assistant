import axios from 'axios';

const API_BASE_URL = import.meta.env.VITE_API_URL || '/api';

const client = axios.create({
  baseURL: API_BASE_URL,
  headers: {
    'Content-Type': 'application/json',
  },
  timeout: 60000, // 60s timeout for LLM inference / embeddings
});

export const api = {
  // System Health
  getHealth: async () => {
    const res = await client.get('/health');
    return res.data;
  },

  // Document Management
  getDocuments: async () => {
    const res = await client.get('/documents');
    return res.data;
  },

  getDocument: async (documentId) => {
    const res = await client.get(`/documents/${documentId}`);
    return res.data;
  },

  uploadDocument: async (file, chunkSize, chunkOverlap, onProgress) => {
    const formData = new FormData();
    formData.append('file', file);
    if (chunkSize) formData.append('chunk_size', chunkSize);
    if (chunkOverlap) formData.append('chunk_overlap', chunkOverlap);

    const res = await client.post('/documents/upload', formData, {
      headers: {
        'Content-Type': 'multipart/form-data',
      },
      onUploadProgress: (progressEvent) => {
        if (onProgress && progressEvent.total) {
          const percent = Math.round((progressEvent.loaded * 100) / progressEvent.total);
          onProgress(percent);
        }
      },
    });
    return res.data;
  },

  deleteDocument: async (documentId) => {
    const res = await client.delete(`/documents/${documentId}`);
    return res.data;
  },

  // Conversation Management
  getConversations: async () => {
    const res = await client.get('/conversations');
    return res.data;
  },

  createConversation: async (title = 'New Conversation') => {
    const res = await client.post('/conversations', { title });
    return res.data;
  },

  getConversationMessages: async (conversationId) => {
    const res = await client.get(`/conversations/${conversationId}/messages`);
    return res.data;
  },

  deleteConversation: async (conversationId) => {
    const res = await client.delete(`/conversations/${conversationId}`);
    return res.data;
  },

  // RAG Question Answering
  askQuestion: async ({ question, conversation_id, document_ids, top_k, similarity_threshold }) => {
    const res = await client.post('/chat/ask', {
      question,
      conversation_id: conversation_id || null,
      document_ids: document_ids && document_ids.length > 0 ? document_ids : null,
      top_k: top_k || null,
      similarity_threshold: similarity_threshold !== undefined ? similarity_threshold : null,
    });
    return res.data;
  },
};

export default api;
