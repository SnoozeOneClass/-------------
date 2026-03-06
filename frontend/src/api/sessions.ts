import apiClient from './client';
import type { ChatSession } from '../types';

export const getSessions = async (): Promise<ChatSession[]> => {
  const response = await apiClient.get<ChatSession[]>('/sessions');
  return response.data;
};

export const getSession = async (sessionId: string): Promise<ChatSession> => {
  const response = await apiClient.get<ChatSession>(`/sessions/${sessionId}`);
  return response.data;
};

export const createSession = async (title?: string): Promise<ChatSession> => {
  const response = await apiClient.post<ChatSession>('/sessions', {
    title: title || '新对话',
  });
  return response.data;
};

export const deleteSession = async (sessionId: string): Promise<void> => {
  await apiClient.delete(`/sessions/${sessionId}`);
};

export const updateSessionTitle = async (sessionId: string, title: string): Promise<void> => {
  await apiClient.put(`/sessions/${sessionId}/title`, { title });
};

