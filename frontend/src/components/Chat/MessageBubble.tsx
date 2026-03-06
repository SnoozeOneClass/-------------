import { CpuChipIcon, UserIcon, StarIcon } from '@heroicons/react/24/outline';
import { StarIcon as StarIconSolid } from '@heroicons/react/24/solid';
import ReactMarkdown from 'react-markdown';
import remarkGfm from 'remark-gfm';
import { useState } from 'react';
import type { Message } from '../../types';
import { submitFeedback } from '../../api/feedback';

interface MessageBubbleProps {
  message: Message;
  previousMessage?: Message;
}

const FEEDBACK_REASONS = [
  { value: 'accurate', label: '准确' },
  { value: 'complete', label: '完整' },
  { value: 'practical', label: '实用' },
  { value: 'clear', label: '清晰' },
  { value: 'inaccurate', label: '不准确' },
  { value: 'incomplete', label: '不完整' },
  { value: 'unclear', label: '不清晰' },
];

const MessageBubble = ({ message, previousMessage }: MessageBubbleProps) => {
  const isUser = message.role === 'user';
  const [rating, setRating] = useState<number | null>(null);
  const [hoveredStar, setHoveredStar] = useState<number | null>(null);
  const [showFeedbackForm, setShowFeedbackForm] = useState(false);
  const [selectedReasons, setSelectedReasons] = useState<string[]>([]);
  const [comment, setComment] = useState('');
  const [isSubmitting, setIsSubmitting] = useState(false);
  const [isSubmitted, setIsSubmitted] = useState(false);

  const handleStarClick = (star: number) => {
    if (isSubmitted) return; // 已提交后不允许修改
    setRating(star);
    setShowFeedbackForm(true);
  };

  const toggleReason = (reason: string) => {
    setSelectedReasons(prev =>
      prev.includes(reason) ? prev.filter(r => r !== reason) : [...prev, reason]
    );
  };

  const handleSubmitFeedback = async () => {
    if (!rating || !previousMessage || isSubmitting) return;

    setIsSubmitting(true);
    try {
      await submitFeedback({
        query: previousMessage.content,
        response: message.content,
        rating,
        comment: comment.trim() || `原因: ${selectedReasons.join(', ')}`,
        context: {
          messageId: message.id,
          timestamp: message.timestamp,
          reasons: selectedReasons,
        },
      });
      setIsSubmitted(true); // 标记为已提交
      setShowFeedbackForm(false);
      alert('感谢您的反馈！这将帮助我们改进回答质量。');
    } catch (error) {
      console.error('Failed to submit feedback:', error);
      alert('反馈提交失败');
    } finally {
      setIsSubmitting(false);
    }
  };

  return (
    <div className={`flex ${isUser ? 'justify-end' : 'justify-start'}`}>
      <div className={`max-w-[85%] flex flex-col gap-2 ${isUser ? 'items-end' : 'items-start'}`}>
        <div className={`flex items-start gap-3 ${isUser ? 'flex-row-reverse' : 'flex-row'}`}>
          <div
            className={`w-9 h-9 rounded-lg flex items-center justify-center text-white ${
              isUser ? 'bg-emerald-600' : 'bg-blue-600'
            }`}
          >
            {isUser ? <UserIcon className="w-5 h-5" /> : <CpuChipIcon className="w-5 h-5" />}
          </div>
          <div
            className={`rounded-2xl px-4 py-3 prose prose-sm max-w-none ${
              isUser
                ? 'bg-emerald-600 text-white rounded-tr-md prose-invert prose-headings:text-white prose-p:text-white prose-strong:text-white prose-li:text-white'
                : 'bg-white border border-slate-200 text-slate-800 rounded-tl-md prose-headings:text-slate-900 prose-p:text-slate-800'
            }`}
          >
            {isUser ? (
              <div className="whitespace-pre-wrap break-words">{message.content}</div>
            ) : (
              <ReactMarkdown remarkPlugins={[remarkGfm]}>
                {message.content}
              </ReactMarkdown>
            )}
          </div>
        </div>
        {!isUser && previousMessage && (
          <div className="ml-12 w-full max-w-md">
            {/* 星级评分 - 增强视觉效果 */}
            {!isSubmitted ? (
              <div className="bg-gradient-to-r from-blue-50 to-purple-50 border border-blue-200 rounded-lg p-3 mb-2 animate-pulse-subtle">
                <div className="flex items-center gap-2 text-sm mb-2">
                  <span className="font-medium text-blue-700">💡 您的反馈很重要！</span>
                </div>
                <div className="flex items-center gap-2 text-xs text-slate-600">
                  <span>评价这个回答：</span>
                  <div className="flex gap-1">
                    {[1, 2, 3, 4, 5].map((star) => (
                      <button
                        key={star}
                        type="button"
                        onClick={() => handleStarClick(star)}
                        onMouseEnter={() => setHoveredStar(star)}
                        onMouseLeave={() => setHoveredStar(null)}
                        className="transition-transform hover:scale-125"
                        title={`${star} 星`}
                      >
                        {(hoveredStar !== null ? star <= hoveredStar : star <= (rating || 0)) ? (
                          <StarIconSolid className="w-5 h-5 text-yellow-500" />
                        ) : (
                          <StarIcon className="w-5 h-5 text-slate-300 hover:text-yellow-500" />
                        )}
                      </button>
                    ))}
                  </div>
                  {rating && <span className="text-yellow-600 font-medium">{rating} 星</span>}
                </div>
              </div>
            ) : (
              <div className="bg-emerald-50 border border-emerald-200 rounded-lg p-2 mb-2">
                <div className="flex items-center gap-2 text-xs text-emerald-700">
                  <span>✓ 已评价 {rating} 星</span>
                  <span className="text-emerald-600">感谢您的反馈！</span>
                </div>
              </div>
            )}

            {/* 反馈表单 */}
            {showFeedbackForm && (
              <div className="bg-slate-50 rounded-lg p-3 space-y-2 text-xs">
                <div>
                  <p className="text-slate-600 mb-1">选择原因（可多选）：</p>
                  <div className="flex flex-wrap gap-1">
                    {FEEDBACK_REASONS.map((reason) => (
                      <button
                        key={reason.value}
                        type="button"
                        onClick={() => toggleReason(reason.value)}
                        className={`px-2 py-1 rounded ${
                          selectedReasons.includes(reason.value)
                            ? 'bg-blue-600 text-white'
                            : 'bg-white text-slate-600 border border-slate-200 hover:border-blue-400'
                        }`}
                      >
                        {reason.label}
                      </button>
                    ))}
                  </div>
                </div>
                <div>
                  <p className="text-slate-600 mb-1">补充说明（可选）：</p>
                  <textarea
                    value={comment}
                    onChange={(e) => setComment(e.target.value)}
                    placeholder="请描述您的具体想法..."
                    className="w-full px-2 py-1 border border-slate-200 rounded text-xs resize-none"
                    rows={2}
                  />
                </div>
                <div className="flex gap-2">
                  <button
                    type="button"
                    onClick={handleSubmitFeedback}
                    disabled={isSubmitting || selectedReasons.length === 0}
                    className="px-3 py-1 bg-blue-600 text-white rounded hover:bg-blue-700 disabled:bg-slate-300"
                  >
                    {isSubmitting ? '提交中...' : '提交反馈'}
                  </button>
                  <button
                    type="button"
                    onClick={() => {
                      setShowFeedbackForm(false);
                      setRating(null);
                      setSelectedReasons([]);
                      setComment('');
                    }}
                    className="px-3 py-1 bg-slate-200 text-slate-600 rounded hover:bg-slate-300"
                  >
                    取消
                  </button>
                </div>
              </div>
            )}
          </div>
        )}
      </div>
    </div>
  );
};

export default MessageBubble;

