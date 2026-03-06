import { create } from 'zustand';
import { persist } from 'zustand/middleware';
import type { ChatSession, KnowledgeBaseStatus, Message, PinnParams } from '../types';
import {
  createSession as createSessionApi,
  deleteSession as deleteSessionApi,
  getSession as getSessionApi,
  getSessions as getSessionsApi,
  updateSessionTitle as updateSessionTitleApi,
} from '../api/sessions';

interface ChatState {
  currentSessionId: string | null;
  sessions: ChatSession[];
  messages: Message[];
  isLoading: boolean;
  pinnParams: PinnParams;
  useFewShot: boolean;
  kbStatus: KnowledgeBaseStatus;
  loadSessions: () => Promise<void>;
  createSession: () => Promise<string | null>;
  setCurrentSession: (sessionId: string) => Promise<void>;
  syncSessionById: (sessionId: string) => Promise<void>;
  addMessage: (role: 'user' | 'assistant', content: string) => void;
  setLoading: (loading: boolean) => void;
  updatePinnParams: (params: Partial<PinnParams>) => void;
  setUseFewShot: (enabled: boolean) => void;
  updateKbStatus: (status: Partial<KnowledgeBaseStatus>) => void;
  deleteSession: (sessionId: string) => Promise<void>;
  updateSessionTitle: (sessionId: string, title: string) => Promise<void>;
}

const defaultPinnParams: PinnParams = {
  enabled: false,
  G: 50.0,
  e2: 300.0,
  h2: 0.2,
  h1: 0.15,
  c: [0.0, 10.0, 20.0, 30.0, 25.0, 15.0, 10.0],
};

export const useChatStore = create<ChatState>()(
  persist(
    (set, get) => ({
      currentSessionId: null,
      sessions: [],
      messages: [],
      isLoading: false,
      pinnParams: defaultPinnParams,
      useFewShot: true,
      kbStatus: {
        ready: false,
        documentCount: 0,
      },

      loadSessions: async () => {
        const sessions = await getSessionsApi();
        if (sessions.length === 0) {
          const created = await createSessionApi('新对话');
          set({
            sessions: [created],
            currentSessionId: created.id,
            messages: created.messages,
          });
          return;
        }

        const preferredId = get().currentSessionId;
        const active = sessions.find((item) => item.id === preferredId) ?? sessions[0];
        set({
          sessions,
          currentSessionId: active.id,
          messages: active.messages,
        });
      },

      createSession: async () => {
        const created = await createSessionApi('新对话');
        set((state) => ({
          sessions: [created, ...state.sessions],
          currentSessionId: created.id,
          messages: created.messages,
        }));
        return created.id;
      },

      setCurrentSession: async (sessionId) => {
        const session = get().sessions.find((item) => item.id === sessionId);
        if (session) {
          set({ currentSessionId: sessionId, messages: session.messages });
        }
        const serverSession = await getSessionApi(sessionId);
        set((state) => ({
          sessions: state.sessions.map((item) => (item.id === sessionId ? serverSession : item)),
          currentSessionId: serverSession.id,
          messages: serverSession.messages,
        }));
      },

      syncSessionById: async (sessionId) => {
        const serverSession = await getSessionApi(sessionId);
        set((state) => {
          const exists = state.sessions.some((item) => item.id === sessionId);
          const sessions = exists
            ? state.sessions.map((item) => (item.id === sessionId ? serverSession : item))
            : [serverSession, ...state.sessions];
          return {
            sessions,
            currentSessionId: serverSession.id,
            messages: serverSession.messages,
          };
        });
      },

      addMessage: (role, content) => {
        const message: Message = {
          id: crypto.randomUUID(),
          role,
          content,
          timestamp: new Date().toISOString(),
        };
        set((state) => {
          const messages = [...state.messages, message];
          const sessions = state.sessions.map((item) =>
            item.id === state.currentSessionId
              ? { ...item, messages, updatedAt: new Date().toISOString() }
              : item,
          );
          return { messages, sessions };
        });
      },

      setLoading: (loading) => set({ isLoading: loading }),

      updatePinnParams: (params) =>
        set((state) => ({
          pinnParams: { ...state.pinnParams, ...params },
        })),

      setUseFewShot: (enabled) => set({ useFewShot: enabled }),

      updateKbStatus: (status) =>
        set((state) => ({
          kbStatus: { ...state.kbStatus, ...status },
        })),

      deleteSession: async (sessionId) => {
        await deleteSessionApi(sessionId);
        set((state) => {
          const sessions = state.sessions.filter((item) => item.id !== sessionId);
          let currentSessionId = state.currentSessionId;
          let messages = state.messages;
          if (currentSessionId === sessionId) {
            currentSessionId = sessions[0]?.id ?? null;
            messages = currentSessionId ? sessions[0].messages : [];
          }
          return { sessions, currentSessionId, messages };
        });
      },

      updateSessionTitle: async (sessionId, title) => {
        await updateSessionTitleApi(sessionId, title);
        set((state) => ({
          sessions: state.sessions.map((item) =>
            item.id === sessionId ? { ...item, title } : item,
          ),
        }));
      },
    }),
    {
      name: 'pavement-chat-storage',
      partialize: (state) => ({
        currentSessionId: state.currentSessionId,
        pinnParams: state.pinnParams,
        useFewShot: state.useFewShot,
      }),
    },
  ),
);
