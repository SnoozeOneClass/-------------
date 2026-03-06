import apiClient from './client';

export interface FeedbackRequest {
  query: string;
  response: string;
  rating: number;
  comment?: string;
  context?: Record<string, any>;
}

export const submitFeedback = async (feedback: FeedbackRequest): Promise<{ success: boolean; feedbackId: string }> => {
  const response = await apiClient.post<{ success: boolean; feedbackId: string }>('/feedback', feedback);
  return response.data;
};

export const getFeedbackStats = async (): Promise<any> => {
  const response = await apiClient.get('/feedback/stats');
  return response.data;
};
