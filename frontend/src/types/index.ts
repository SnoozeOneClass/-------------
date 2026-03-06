export interface Message {
  id: string;
  role: 'user' | 'assistant';
  content: string;
  timestamp: string;
}

export interface ChatSession {
  id: string;
  title: string;
  messages: Message[];
  createdAt: string;
  updatedAt: string;
}

export interface PinnParams {
  enabled: boolean;
  G: number;
  e2: number;
  h2: number;
  h1: number;
  c: number[];
}

export interface KnowledgeBaseStatus {
  ready: boolean;
  documentCount: number;
  lastUpdate?: string;
}

export interface ChatStreamChunk {
  content: string;
  done: boolean;
  error?: string;
}

