"""RAG引擎 - 检索增强生成"""
from typing import List, Dict, Optional, Tuple
from loguru import logger

from .vector_store import VectorStore


class RAGEngine:
    """RAG检索增强引擎 - 优化版（支持延迟加载）"""

    def __init__(self, vector_store: Optional[VectorStore] = None, lazy_load: bool = True):
        self._vector_store = vector_store
        self._lazy_load = lazy_load
        self._initialized = False

    @property
    def vector_store(self) -> VectorStore:
        """获取向量存储（延迟加载）"""
        if self._vector_store is None:
            # 延迟加载，不传入 embedding 模型（仅用于查询已有向量库）
            self._vector_store = VectorStore(lazy_load_embedding=True)
        return self._vector_store

    def retrieve(
        self, query: str, top_k: int = 5, filters: Optional[Dict] = None
    ) -> List[Dict]:
        """检索相关文档"""
        return self.vector_store.search(query, top_k, filters)

    def build_context(self, retrieval_results: List[Dict]) -> str:
        """构建上下文"""
        context_parts = []
        for i, result in enumerate(retrieval_results, 1):
            source = result["metadata"].get("source", "未知")
            text = result["text"]
            context_parts.append(f"[文档{i}] 来源: {source}\n{text}\n")

        return "\n---\n".join(context_parts)

    def format_prompt(
        self, query: str, context: str, has_pinn_result: bool = False, pinn_result: str = ""
    ) -> str:
        """格式化提示词"""
        base_prompt = """你是一位专业的城市道路养护专家，基于以下规范文档和数据分析，为用户提供专业的养护决策建议。

## 任务要求
1. 基于提供的规范文档，给出符合行业标准的专业建议
2. 分析路面病害的原因和严重程度
3. 提供具体的养护方案（维修方法、材料选择、施工工艺）
4. 评估养护优先级
5. **重要：在回答中必须标注引用的规范来源**，格式为：[引用: 规范名称]

## 参考规范文档
{context}

## 引用标注示例
- 根据《城镇道路养护技术规范》的规定... [引用: CJJ36-2016]
- 对于沥青路面龟裂，规范建议... [引用: DB42/T 1713-2021]
"""

        if has_pinn_result:
            base_prompt += f"""
## PINN物理模型分析结果
{pinn_result}

根据上述物理模型分析结果，结合规范文档，给出综合的养护决策建议。
"""

        base_prompt += f"""
## 用户问题
{query}

请提供专业、详细、可操作的养护决策建议。回答结构：
1. 问题诊断（病害识别、严重程度）
2. 原因分析
3. 养护方案（方法、材料、工艺）
4. 优先级评估
"""

        return base_prompt

    def query(
        self,
        question: str,
        top_k: int = 5,
        filters: Optional[Dict] = None,
        has_pinn_result: bool = False,
        pinn_result: str = "",
    ) -> Dict:
        """执行完整RAG查询"""
        # 检索相关文档
        retrieval_results = self.retrieve(question, top_k, filters)

        # 构建上下文
        context = self.build_context(retrieval_results)

        # 生成提示词
        prompt = self.format_prompt(
            question, context, has_pinn_result, pinn_result
        )

        return {
            "prompt": prompt,
            "retrieval_results": retrieval_results,
            "context": context,
        }
