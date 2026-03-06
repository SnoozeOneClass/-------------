import { useCallback, useEffect, useRef } from 'react';
import { CpuChipIcon } from '@heroicons/react/24/solid';
import { sendMessageStream } from '../../api/chat';
import { useChatStore } from '../../stores/chatStore';
import ChatInput from './ChatInput';
import MessageBubble from './MessageBubble';

const ChatContainer = () => {
  const {
    currentSessionId,
    messages,
    isLoading,
    pinnParams,
    useFewShot,
    kbStatus,
    addMessage,
    setLoading,
    createSession,
    syncSessionById,
  } = useChatStore();

  const scrollContainerRef = useRef<HTMLDivElement>(null);
  const bottomRef = useRef<HTMLDivElement>(null);
  const prevMessagesLengthRef = useRef(0);
  const shouldScrollRef = useRef(false);

  useEffect(() => {
    // Only scroll if we're adding new messages (not loading history)
    if (shouldScrollRef.current || (messages.length > prevMessagesLengthRef.current && prevMessagesLengthRef.current > 0)) {
      bottomRef.current?.scrollIntoView({ behavior: 'smooth' });
      shouldScrollRef.current = false;
    }
    prevMessagesLengthRef.current = messages.length;
  }, [messages, isLoading]);

  useEffect(() => {
    if (!currentSessionId) createSession();
  }, [currentSessionId, createSession]);

  const handleSendMessage = useCallback(
    async (content: string) => {
      if (isLoading) return;
      shouldScrollRef.current = true;
      addMessage('user', content);
      setLoading(true);

      let aiText = '';
      let finalSessionId = currentSessionId;
      await sendMessageStream(
        {
          message: content,
          sessionId: currentSessionId ?? undefined,
          usePinn: pinnParams.enabled,
          pinnParams: pinnParams.enabled ? pinnParams : undefined,
          useFewShot: useFewShot,
        },
        (chunk) => {
          if (chunk.error) {
            addMessage('assistant', `处理失败：${chunk.error}`);
            setLoading(false);
            return;
          }

          if (chunk.content) {
            aiText += chunk.content;
          }

          if (chunk.done) {
            addMessage('assistant', aiText || '未收到有效回复，请重试。');
            setLoading(false);
            // 从服务器同步会话数据，确保前后端一致
            if (chunk.sessionId) {
              finalSessionId = chunk.sessionId;
              syncSessionById(chunk.sessionId);
            }
          }
        },
        (error) => {
          addMessage('assistant', `请求失败：${error.message}`);
          setLoading(false);
        },
      );
    },
    [isLoading, addMessage, currentSessionId, pinnParams, useFewShot, setLoading, syncSessionById],
  );

  return (
    <div className="flex-1 flex flex-col min-w-0 bg-gray-50 h-full overflow-hidden">
      <div ref={scrollContainerRef} className="flex-1 overflow-y-auto px-4 py-6 h-0">
        <div className="max-w-4xl mx-auto space-y-5">
          {messages.length === 0 && (
            <div className="bg-white border border-slate-200 rounded-2xl p-10 text-center shadow-sm">
              <div className="w-16 h-16 mx-auto mb-4 rounded-full bg-gradient-to-br from-blue-500 to-cyan-500 flex items-center justify-center">
                <CpuChipIcon className="w-8 h-8 text-white" />
              </div>
              <h2 className="text-2xl font-bold text-slate-900 mb-2">欢迎使用道路养护决策助手</h2>
              <p className="text-slate-600 mb-6 max-w-2xl mx-auto">
                基于专业知识库与物理信息神经网络（PINN）的智能决策系统，为您提供科学、精准的道路养护建议
              </p>
              <div className="grid grid-cols-1 md:grid-cols-3 gap-4 text-left max-w-3xl mx-auto">
                <div className="bg-blue-50 rounded-lg p-4 border border-blue-100">
                  <div className="font-semibold text-blue-900 mb-1">🔍 病害诊断</div>
                  <p className="text-sm text-blue-700">识别路面裂缝、坑槽、车辙等常见病害</p>
                </div>
                <div className="bg-emerald-50 rounded-lg p-4 border border-emerald-100">
                  <div className="font-semibold text-emerald-900 mb-1">🛠️ 修复方案</div>
                  <p className="text-sm text-emerald-700">提供针对性的养护维修技术方案</p>
                </div>
                <div className="bg-purple-50 rounded-lg p-4 border border-purple-100">
                  <div className="font-semibold text-purple-900 mb-1">📊 数据分析</div>
                  <p className="text-sm text-purple-700">结合弯沉数据进行结构层分析</p>
                </div>
              </div>
            </div>
          )}

          {messages.map((message, index) => (
            <MessageBubble
              key={message.id}
              message={message}
              previousMessage={index > 0 ? messages[index - 1] : undefined}
            />
          ))}

          {isLoading && (
            <div className="flex items-start gap-3">
              <div className="w-9 h-9 rounded-lg bg-gradient-to-br from-blue-600 to-cyan-600 text-white flex items-center justify-center">
                <CpuChipIcon className="w-5 h-5" />
              </div>
              <div className="bg-white border border-slate-200 rounded-2xl px-4 py-3 text-slate-500 text-sm">
                正在生成建议...
              </div>
            </div>
          )}
          <div ref={bottomRef} />
        </div>
      </div>

      <ChatInput onSendMessage={handleSendMessage} isLoading={isLoading} disabled={!kbStatus.ready} />
    </div>
  );
};

export default ChatContainer;
