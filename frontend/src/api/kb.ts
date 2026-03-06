import apiClient from './client';
import type { KnowledgeBaseStatus } from '../types';

export interface KbDocument {
  filename: string;
  hash: string;
  size: number;
}

export const getKbStatus = async (): Promise<KnowledgeBaseStatus> => {
  const response = await apiClient.get<{
    ready: boolean;
    documentCount: number;
    lastUpdate?: string;
  }>('/kb/status');
  return response.data;
};

export const getKbDocuments = async (): Promise<KbDocument[]> => {
  const response = await apiClient.get<{
    documents: KbDocument[];
    total: number;
  }>('/kb/documents');
  return response.data.documents;
};

export const updateKb = async (): Promise<void> => {
  await apiClient.post('/kb/update');
};

export const rebuildKb = async (): Promise<void> => {
  await apiClient.post('/kb/rebuild');
};

