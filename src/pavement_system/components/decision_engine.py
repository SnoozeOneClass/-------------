"""决策引擎 - 核心决策逻辑"""
from typing import Dict, Any, Optional, List
from enum import Enum
from dataclasses import dataclass
from loguru import logger

from ..knowledge_base.rag_engine import RAGEngine
from ..knowledge_base.vector_store import VectorStore
from ..llm.llm_client import get_llm_client, BaseLLMClient
from ..pinn.pinn_interface import analyze_deflection_curve
from ..feedback.feedback_manager import get_feedback_manager
from ..config import PINN_MODEL_PATH


class DecisionMode(Enum):
    """决策模式"""

    KNOWLEDGE_ONLY = "knowledge_only"  # 仅使用知识库
    WITH_PINN = "with_pinn"  # 结合PINN分析


@dataclass
class DecisionContext:
    """决策上下文"""

    query: str
    user_provided_data: Optional[Dict] = None  # 用户提供的弯沉数据等
    request_pinn: bool = False  # 用户明确要求使用PINN
    # PINN模型需要的参数（用户手动输入）
    G: Optional[float] = None    # 土基模量 (MPa)
    e2: Optional[float] = None   # 基层模量 (MPa)
    h2: Optional[float] = None   # 基层厚度 (m)
    h1: Optional[float] = None   # 面层厚度 (m)


@dataclass
class DecisionResult:
    """决策结果"""

    response: str
    mode: DecisionMode
    pinn_result: Optional[Dict] = None
    retrieval_context: Optional[List[Dict]] = None
    feedback_id: Optional[str] = None


class DecisionEngine:
    """养护决策引擎"""

    def __init__(self):
        self.vector_store = VectorStore()
        self.rag_engine = RAGEngine(self.vector_store)
        self.llm_client: BaseLLMClient = get_llm_client()
        self.feedback_manager = get_feedback_manager()

    def _should_use_pinn(self, context: DecisionContext) -> bool:
        """判断是否应该使用PINN - 根据用户是否提供了参数"""
        # 用户明确要求使用
        if context.request_pinn:
            # 检查必需的参数是否都提供了
            has_data = context.user_provided_data is not None
            has_params = all(p is not None for p in [context.G, context.e2, context.h2, context.h1])

            if has_data and has_params:
                logger.info("用户提供了PINN参数，启用分析")
                return True
            else:
                logger.warning("request_pinn=True但参数不完整，跳过PINN")
                return False

        logger.info("未启用PINN分析，仅使用知识库")
        return False

    def _run_pinn_analysis(self, deflection_data: Dict, G: float, e2: float, h2: float, h1: float) -> Dict:
        """执行PINN分析"""
        try:
            result = analyze_deflection_curve(
                deflection_data,
                G=G,
                e2=e2,
                h2=h2,
                h1=h1,
                model_path=PINN_MODEL_PATH
            )
            return result
        except Exception as e:
            logger.error(f"PINN分析失败: {e}")
            return {
                "status": "error",
                "error": str(e)
            }

    def _format_pinn_result(self, pinn_result: Dict) -> str:
        """格式化PINN结果为文本（给LLM看）"""
        if pinn_result.get("status") == "error":
            return f"物理模型分析出错: {pinn_result.get('error')}"

        lines = ["## PINN物理模型反演结果", ""]

        # 显示用户输入的参数
        input_params = pinn_result.get("input_parameters", {})
        if input_params:
            lines.append("### 用户输入参数")
            if "G" in input_params:
                lines.append(f"- 土基模量 G: {input_params['G']} MPa")
            if "e2" in input_params:
                lines.append(f"- 基层模量 e2: {input_params['e2']} MPa")
            if "h2" in input_params:
                lines.append(f"- 基层厚度 h2: {input_params['h2'] * 100:.1f} cm")
            if "h1" in input_params:
                lines.append(f"- 面层厚度 h1: {input_params['h1'] * 100:.1f} cm")
            lines.append("")

        # 路面结构参数（反演结果）
        params = pinn_result.get("pavement_parameters", {})

        if "E1" in params and params["E1"] is not None:
            lines.append(f"### 反演结果")
            lines.append(f"- **面层模量 E1**: {params['E1']:.2f} MPa")

        lines.append("")
        lines.append("*注：面层模量由弯沉曲线反演得到，请结合规范进行养护决策*")

        return "\n".join(lines)

    def make_decision(self, context: DecisionContext, use_few_shot: bool = True) -> DecisionResult:
        """执行决策流程

        Args:
            context: 决策上下文
            use_few_shot: 是否使用高质量反馈作为 few-shot 示例
        """
        # 判断是否使用PINN
        use_pinn = self._should_use_pinn(context)

        pinn_result = None
        pinn_formatted = ""

        if use_pinn:
            # 检查必需的参数是否提供
            required_params = [context.G, context.e2, context.h2, context.h1]
            if any(p is None for p in required_params):
                logger.warning("PINN参数不完整，跳过PINN分析")
                use_pinn = False
            else:
                # 执行PINN分析
                deflection_data = context.user_provided_data.get("deflection", {})
                pinn_result = self._run_pinn_analysis(
                    deflection_data,
                    G=context.G,
                    e2=context.e2,
                    h2=context.h2,
                    h1=context.h1
                )
                pinn_formatted = self._format_pinn_result(pinn_result)

        # 执行RAG检索
        rag_result = self.rag_engine.query(
            question=context.query,
            has_pinn_result=use_pinn,
            pinn_result=pinn_formatted,
        )

        # 构建系统提示词
        system_prompt = "你是专业的城市道路养护专家。"

        # 如果启用 few-shot，添加高质量示例
        if use_few_shot:
            few_shot_examples = self._get_few_shot_examples()
            if few_shot_examples:
                system_prompt += "\n\n以下是一些高质量的问答示例，请参考这些示例的风格和质量标准：\n\n"
                system_prompt += few_shot_examples

        # 调用LLM生成回答
        messages = [
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": rag_result["prompt"]},
        ]

        try:
            response = self.llm_client.chat(messages=messages)
        except Exception as e:
            logger.error(f"LLM调用失败: {e}")
            response = f"抱歉，生成回答时出错: {str(e)}"

        # 确定决策模式
        mode = DecisionMode.WITH_PINN if use_pinn else DecisionMode.KNOWLEDGE_ONLY

        return DecisionResult(
            response=response,
            mode=mode,
            pinn_result=pinn_result,
            retrieval_context=rag_result["retrieval_results"],
        )

    def _get_few_shot_examples(self, max_examples: int = 3) -> str:
        """获取高质量反馈作为 few-shot 示例"""
        try:
            high_quality = self.feedback_manager.get_high_quality_feedback(min_rating=4)
            if not high_quality:
                return ""

            # 按评分排序，取前 N 个
            sorted_examples = sorted(high_quality, key=lambda x: x["rating"], reverse=True)[:max_examples]

            examples = []
            for i, item in enumerate(sorted_examples, 1):
                example = f"示例 {i}:\n"
                example += f"问题: {item['query']}\n"
                example += f"回答: {item['response'][:500]}...\n"  # 截取前500字符
                example += f"评分: {item['rating']}/5 星\n"
                examples.append(example)

            return "\n".join(examples)
        except Exception as e:
            logger.warning(f"获取 few-shot 示例失败: {e}")
            return ""

    def collect_feedback(
        self,
        decision_result: DecisionResult,
        query: str,
        rating: int,
        comment: str = "",
    ) -> str:
        """收集用户反馈"""
        context = {
            "mode": decision_result.mode.value,
            "pinn_result": decision_result.pinn_result,
            "retrieval_context": decision_result.retrieval_context,
        }

        feedback_id = self.feedback_manager.add_feedback(
            query=query,
            response=decision_result.response,
            rating=rating,
            comment=comment,
            context=context,
        )

        return feedback_id
