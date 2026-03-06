import { BookOpenIcon, ChatBubbleLeftRightIcon, Cog6ToothIcon, PlusIcon, TrashIcon, ArrowPathIcon, AcademicCapIcon } from '@heroicons/react/24/outline';
import { useChatStore } from '../../stores/chatStore';
import { useState, useEffect } from 'react';
import { getKbDocuments, updateKb, type KbDocument } from '../../api/kb';

const Sidebar = () => {
  const {
    sessions,
    currentSessionId,
    pinnParams,
    useFewShot,
    kbStatus,
    createSession,
    setCurrentSession,
    deleteSession,
    updatePinnParams,
    setUseFewShot,
  } = useChatStore();

  const [kbExpanded, setKbExpanded] = useState(false);
  const [kbDocuments, setKbDocuments] = useState<KbDocument[]>([]);
  const [isUpdating, setIsUpdating] = useState(false);

  useEffect(() => {
    if (kbExpanded && kbDocuments.length === 0) {
      loadDocuments();
    }
  }, [kbExpanded]);

  const loadDocuments = async () => {
    try {
      const docs = await getKbDocuments();
      setKbDocuments(docs);
    } catch (error) {
      console.error('Failed to load documents:', error);
    }
  };

  const handleUpdateKb = async () => {
    setIsUpdating(true);
    try {
      await updateKb();
      await loadDocuments();
      alert('知识库更新成功！');
    } catch (error) {
      console.error('Failed to update KB:', error);
      alert('知识库更新失败，请查看控制台');
    } finally {
      setIsUpdating(false);
    }
  };

  return (
    <aside className="w-80 h-full border-r border-slate-200 bg-white flex flex-col">
      <div className="p-5 border-b border-slate-100">
        <h1 className="text-lg font-bold text-slate-900">道路养护决策助手</h1>
        <p className="text-xs text-slate-500 mt-1">智能养护 · 科学决策</p>
      </div>

      <div className="p-4">
        <button
          type="button"
          className="w-full inline-flex items-center justify-center gap-2 h-11 rounded-xl bg-blue-600 text-white"
          onClick={createSession}
        >
          <PlusIcon className="w-5 h-5" />
          新对话
        </button>
      </div>

      <div className="flex-1 overflow-y-auto px-3">
        <div className="text-xs uppercase tracking-wide text-slate-400 px-2 py-1">会话列表</div>
        <div className="space-y-1 pb-3">
          {sessions.map((session) => (
            <div
              key={session.id}
              className={`group rounded-xl p-2 border ${
                session.id === currentSessionId ? 'border-blue-200 bg-blue-50' : 'border-transparent hover:bg-slate-50'
              }`}
            >
              <div className="flex items-center gap-2">
                <button
                  type="button"
                  className="flex-1 text-left inline-flex items-center gap-2 min-w-0"
                  onClick={() => setCurrentSession(session.id)}
                >
                  <ChatBubbleLeftRightIcon className="w-4 h-4 text-slate-400" />
                  <span className="truncate text-sm text-slate-700">{session.title || '新对话'}</span>
                </button>
                <button
                  type="button"
                  className="opacity-0 group-hover:opacity-100 p-1 rounded hover:bg-slate-200"
                  onClick={() => deleteSession(session.id)}
                  title="删除会话"
                >
                  <TrashIcon className="w-4 h-4 text-slate-500" />
                </button>
              </div>
            </div>
          ))}
          {sessions.length === 0 && <div className="text-sm text-slate-400 px-2 py-4">暂无会话</div>}
        </div>
      </div>

      <div className="border-t border-slate-200 p-4 space-y-3">
        <div className="rounded-xl bg-slate-50 px-3 py-2">
          <div className="flex items-center justify-between">
            <div className="inline-flex items-center gap-2 text-sm text-slate-700">
              <AcademicCapIcon className="w-4 h-4 text-slate-500" />
              智能学习
            </div>
            <button
              type="button"
              onClick={() => setUseFewShot(!useFewShot)}
              className={`w-10 h-6 rounded-full relative ${useFewShot ? 'bg-purple-500' : 'bg-slate-300'}`}
            >
              <span
                className={`absolute top-1 h-4 w-4 rounded-full bg-white transition-all ${
                  useFewShot ? 'left-5' : 'left-1'
                }`}
              />
            </button>
          </div>
          {useFewShot && (
            <div className="mt-2 pt-2 border-t border-slate-200 text-xs text-slate-600 space-y-1">
              <p className="font-medium text-slate-700">功能说明：</p>
              <p>利用历史高质量问答案例优化回答质量，提供更精准的决策建议。</p>
            </div>
          )}
        </div>

        <div className="rounded-xl bg-slate-50 px-3 py-2">
          <div className="flex items-center justify-between">
            <div className="inline-flex items-center gap-2 text-sm text-slate-700">
              <Cog6ToothIcon className="w-4 h-4 text-slate-500" />
              物理模型分析
            </div>
            <button
              type="button"
              onClick={() => updatePinnParams({ enabled: !pinnParams.enabled })}
              className={`w-10 h-6 rounded-full relative ${pinnParams.enabled ? 'bg-emerald-500' : 'bg-slate-300'}`}
            >
              <span
                className={`absolute top-1 h-4 w-4 rounded-full bg-white transition-all ${
                  pinnParams.enabled ? 'left-5' : 'left-1'
                }`}
              />
            </button>
          </div>
          {pinnParams.enabled && (
            <div className="mt-2 pt-2 border-t border-slate-200 text-xs space-y-2">
              <p className="font-medium text-slate-700">参数设置</p>

              <div className="space-y-1.5">
                <label className="block">
                  <span className="text-slate-600">土基模量 G (MPa)</span>
                  <input
                    type="number"
                    step="0.1"
                    value={pinnParams.G}
                    onChange={(e) => updatePinnParams({ G: parseFloat(e.target.value) || 0 })}
                    className="mt-0.5 w-full px-2 py-1 text-xs border border-slate-300 rounded focus:outline-none focus:ring-1 focus:ring-emerald-500"
                    placeholder="例: 50.0"
                  />
                </label>

                <label className="block">
                  <span className="text-slate-600">基层模量 e2 (MPa)</span>
                  <input
                    type="number"
                    step="0.1"
                    value={pinnParams.e2}
                    onChange={(e) => updatePinnParams({ e2: parseFloat(e.target.value) || 0 })}
                    className="mt-0.5 w-full px-2 py-1 text-xs border border-slate-300 rounded focus:outline-none focus:ring-1 focus:ring-emerald-500"
                    placeholder="例: 300.0"
                  />
                </label>

                <label className="block">
                  <span className="text-slate-600">基层厚度 h2 (m)</span>
                  <input
                    type="number"
                    step="0.01"
                    value={pinnParams.h2}
                    onChange={(e) => updatePinnParams({ h2: parseFloat(e.target.value) || 0 })}
                    className="mt-0.5 w-full px-2 py-1 text-xs border border-slate-300 rounded focus:outline-none focus:ring-1 focus:ring-emerald-500"
                    placeholder="例: 0.2"
                  />
                </label>

                <label className="block">
                  <span className="text-slate-600">面层厚度 h1 (m)</span>
                  <input
                    type="number"
                    step="0.01"
                    value={pinnParams.h1}
                    onChange={(e) => updatePinnParams({ h1: parseFloat(e.target.value) || 0 })}
                    className="mt-0.5 w-full px-2 py-1 text-xs border border-slate-300 rounded focus:outline-none focus:ring-1 focus:ring-emerald-500"
                    placeholder="例: 0.15"
                  />
                </label>

                <label className="block">
                  <span className="text-slate-600">弯沉值 c1~c7 (mm，逗号分隔)</span>
                  <input
                    type="text"
                    value={pinnParams.c.join(', ')}
                    onChange={(e) => {
                      const values = e.target.value.split(',').map(v => parseFloat(v.trim()) || 0);
                      if (values.length <= 7) {
                        updatePinnParams({ c: values });
                      }
                    }}
                    className="mt-0.5 w-full px-2 py-1 text-xs border border-slate-300 rounded focus:outline-none focus:ring-1 focus:ring-emerald-500"
                    placeholder="例: 50, 45, 40, 35, 30, 25, 20"
                  />
                </label>
              </div>

              <p className="text-emerald-600 pt-1 border-t border-slate-200">→ 输出: E1面层模量 (MPa)</p>
            </div>
          )}
        </div>

        <div className="flex items-center justify-between rounded-xl bg-slate-50 px-3 py-2">
          <div className="inline-flex items-center gap-2 text-sm text-slate-700">
            <BookOpenIcon className="w-4 h-4 text-slate-500" />
            知识库
          </div>
          <div className="flex items-center gap-2">
            <div className="text-xs text-slate-500">{kbStatus.ready ? `${kbStatus.documentCount} 文档` : '未就绪'}</div>
            <button
              type="button"
              onClick={() => setKbExpanded(!kbExpanded)}
              className="text-slate-400 hover:text-slate-600"
            >
              <svg className={`w-4 h-4 transition-transform ${kbExpanded ? 'rotate-180' : ''}`} fill="none" viewBox="0 0 24 24" stroke="currentColor">
                <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M19 9l-7 7-7-7" />
              </svg>
            </button>
          </div>
        </div>
        {kbExpanded && (
          <div className="mt-2 rounded-xl bg-slate-50 px-3 py-2 text-xs">
            <div className="flex items-center justify-between mb-2">
              <span className="font-medium text-slate-700">文档列表</span>
              <button
                type="button"
                onClick={handleUpdateKb}
                disabled={isUpdating}
                className="inline-flex items-center gap-1 px-2 py-1 rounded bg-blue-600 text-white hover:bg-blue-700 disabled:bg-slate-300"
                title="更新知识库"
              >
                <ArrowPathIcon className={`w-3 h-3 ${isUpdating ? 'animate-spin' : ''}`} />
                更新
              </button>
            </div>
            {kbDocuments.length > 0 ? (
              <ul className="space-y-1 text-slate-600">
                {kbDocuments.map((doc) => (
                  <li key={doc.hash} className="truncate" title={doc.filename}>
                    • {doc.filename}
                  </li>
                ))}
              </ul>
            ) : (
              <p className="text-slate-400">暂无文档</p>
            )}
            <p className="mt-2 text-slate-400 text-[10px]">
              提示：将PDF文档放入 data/raw/pdfs/ 目录后点击更新
            </p>
          </div>
        )}
      </div>
    </aside>
  );
};

export default Sidebar;

