import { useState } from 'react';
import { PaperAirplaneIcon } from '@heroicons/react/24/solid';
import { useChatStore } from '../../stores/chatStore';

interface ChatInputProps {
  onSendMessage: (message: string) => void;
  isLoading?: boolean;
  disabled?: boolean;
}

const ChatInput = ({ onSendMessage, isLoading = false, disabled = false }: ChatInputProps) => {
  const [input, setInput] = useState('');
  const pinnEnabled = useChatStore((state) => state.pinnParams.enabled);

  const submit = () => {
    const value = input.trim();
    if (!value || isLoading || disabled) return;
    onSendMessage(value);
    setInput('');
  };

  return (
    <div className="bg-white border-t border-slate-200 px-4 py-4">
      <div className="max-w-4xl mx-auto">
        {pinnEnabled && (
          <div className="mb-2 text-xs text-emerald-700 bg-emerald-50 inline-flex rounded-full px-3 py-1 border border-emerald-200">
            ✓ 物理模型分析已启用
          </div>
        )}
        <div className="flex items-end gap-2 border border-slate-200 rounded-2xl bg-slate-50 p-2">
          <textarea
            id="chat-input"
            name="message"
            value={input}
            onChange={(event) => setInput(event.target.value)}
            onKeyDown={(event) => {
              if (event.key === 'Enter' && !event.shiftKey) {
                event.preventDefault();
                submit();
              }
            }}
            rows={1}
            placeholder={disabled ? '知识库未就绪，请稍候...' : '请描述您的道路养护问题，例如：沥青路面出现裂缝如何处理？'}
            className="flex-1 bg-transparent outline-none px-3 py-2 resize-none min-h-[44px] max-h-[180px]"
            disabled={isLoading || disabled}
          />
          <button
            type="button"
            onClick={submit}
            disabled={!input.trim() || isLoading || disabled}
            className="h-10 w-10 rounded-xl bg-blue-600 disabled:bg-slate-300 text-white flex items-center justify-center"
          >
            <PaperAirplaneIcon className="w-5 h-5" />
          </button>
        </div>
      </div>
    </div>
  );
};

export default ChatInput;

