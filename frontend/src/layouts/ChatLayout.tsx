import { useEffect } from 'react';
import ChatContainer from '../components/Chat/ChatContainer';
import Sidebar from '../components/Sidebar/Sidebar';
import { getKbStatus } from '../api/kb';
import { useChatStore } from '../stores/chatStore';

const ChatLayout = () => {
  const { kbStatus, updateKbStatus, loadSessions } = useChatStore();

  useEffect(() => {
    loadSessions().catch((error) => {
      console.error('Failed to load sessions:', error);
    });
  }, [loadSessions]);

  useEffect(() => {
    let disposed = false;
    const fetchStatus = async () => {
      try {
        const status = await getKbStatus();
        if (!disposed) {
          updateKbStatus(status);
        }
      } catch {
        if (!disposed) {
          updateKbStatus({ ready: false });
        }
      }
    };

    fetchStatus();
    const timer = setInterval(fetchStatus, 15000);
    return () => {
      disposed = true;
      clearInterval(timer);
    };
  }, [updateKbStatus]);

  return (
    <div className="h-screen flex bg-slate-50">
      <Sidebar />
      <main className="flex-1 min-w-0 flex flex-col">
        <header className="h-16 bg-white border-b border-slate-200 px-6 flex items-center justify-between">
          <div>
            <h2 className="font-semibold text-slate-900">武汉市城市道路养护决策助手</h2>
            <p className="text-xs text-slate-500">基于知识库与物理模型的智能决策系统</p>
          </div>
          <div className="flex items-center gap-3">
            <div className={`flex items-center gap-2 px-3 py-1.5 rounded-full text-xs font-medium ${
              kbStatus.ready
                ? 'bg-emerald-50 text-emerald-700 border border-emerald-200'
                : 'bg-amber-50 text-amber-700 border border-amber-200'
            }`}>
              <span className={`w-2 h-2 rounded-full ${kbStatus.ready ? 'bg-emerald-500' : 'bg-amber-500'}`}></span>
              {kbStatus.ready ? `知识库就绪 (${kbStatus.documentCount} 文档)` : '知识库未就绪'}
            </div>
          </div>
        </header>
        <ChatContainer />
      </main>
    </div>
  );
};

export default ChatLayout;

