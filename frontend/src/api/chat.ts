import apiClient from './client';
import type { Message, PinnParams, ChatStreamChunk } from '../types';

export interface ChatRequest {
  message: string;
  sessionId?: string;
  usePinn?: boolean;
  pinnParams?: PinnParams;
  useFewShot?: boolean;
}

export interface ChatResponse {
  message: Message;
  sessionId: string;
  mode: string;
  pinnResult?: Record<string, unknown> | null;
}

export const sendMessage = async (request: ChatRequest): Promise<ChatResponse> => {
  const response = await apiClient.post<ChatResponse>('/chat', request);
  return response.data;
};

export const sendMessageStream = async (
  request: ChatRequest,
  onChunk: (chunk: ChatStreamChunk) => void,
  onError?: (error: Error) => void,
): Promise<void> => {
  const API_BASE_URL = import.meta.env.VITE_API_URL || 'http://localhost:8000/api';

  try {
    const response = await fetch(`${API_BASE_URL}/chat/stream`, {
      method: 'POST',
      headers: {
        'Content-Type': 'application/json',
        Accept: 'text/event-stream',
      },
      body: JSON.stringify(request),
    });

    if (!response.ok) {
      throw new Error(`HTTP ${response.status}`);
    }

    const reader = response.body?.getReader();
    if (!reader) {
      throw new Error('No response stream available');
    }

    const decoder = new TextDecoder();
    let buffer = '';

    while (true) {
      const { done, value } = await reader.read();
      if (done) {
        break;
      }

      buffer += decoder.decode(value, { stream: true });
      const lines = buffer.split('\n');
      buffer = lines.pop() || '';

      for (const line of lines) {
        if (!line.startsWith('data: ')) continue;
        const payload = line.slice(6).trim();
        if (!payload) continue;
        const chunk = JSON.parse(payload) as ChatStreamChunk;
        onChunk(chunk);
      }
    }
  } catch (error) {
    if (onError) {
      onError(error instanceof Error ? error : new Error(String(error)));
    } else {
      throw error;
    }
  }
};
