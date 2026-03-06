"""反馈管理模块 - 收集和存储用户评分"""
import json
import uuid
from datetime import datetime
from pathlib import Path
from typing import List, Dict, Optional
from dataclasses import dataclass, asdict
from loguru import logger

from ..config import FEEDBACK_FILE


@dataclass
class FeedbackEntry:
    """反馈条目"""

    feedback_id: str
    timestamp: str
    query: str
    response: str
    rating: int  # 1-5分
    comment: Optional[str]  # 用户文字评价
    context: Dict  # 上下文信息（检索结果、PINN结果等）
    metadata: Dict  # 其他元数据

    @classmethod
    def create(
        cls,
        query: str,
        response: str,
        rating: int,
        comment: str = "",
        context: Dict = None,
        metadata: Dict = None,
    ) -> "FeedbackEntry":
        """创建新的反馈条目"""
        return cls(
            feedback_id=str(uuid.uuid4()),
            timestamp=datetime.now().isoformat(),
            query=query,
            response=response,
            rating=rating,
            comment=comment,
            context=context or {},
            metadata=metadata or {},
        )


class FeedbackManager:
    """反馈管理器"""

    def __init__(self, feedback_file: Path = None):
        self.feedback_file = feedback_file or FEEDBACK_FILE
        self.feedback_data = []
        self._load_feedback()

    def _load_feedback(self) -> None:
        """加载历史反馈数据"""
        if self.feedback_file.exists():
            try:
                with open(self.feedback_file, "r", encoding="utf-8") as f:
                    self.feedback_data = json.load(f)
                logger.info(f"加载了 {len(self.feedback_data)} 条历史反馈")
            except Exception as e:
                logger.error(f"加载反馈数据失败: {e}")
                self.feedback_data = []
        else:
            logger.info("反馈文件不存在，创建新的反馈记录")
            self.feedback_data = []

    def save_feedback(self) -> None:
        """保存反馈数据"""
        try:
            with open(self.feedback_file, "w", encoding="utf-8") as f:
                json.dump(self.feedback_data, f, ensure_ascii=False, indent=2)
            logger.info(f"保存了 {len(self.feedback_data)} 条反馈")
        except Exception as e:
            logger.error(f"保存反馈数据失败: {e}")

    def add_feedback(
        self,
        query: str,
        response: str,
        rating: int,
        comment: str = "",
        context: Dict = None,
        metadata: Dict = None,
    ) -> str:
        """添加新反馈"""
        # 验证评分
        if not 1 <= rating <= 5:
            raise ValueError("评分必须在1-5之间")

        # 创建反馈条目
        entry = FeedbackEntry.create(
            query=query,
            response=response,
            rating=rating,
            comment=comment,
            context=context,
            metadata=metadata,
        )

        # 添加到数据
        self.feedback_data.append(asdict(entry))

        # 保存
        self.save_feedback()

        logger.info(f"添加反馈: {entry.feedback_id}, 评分: {rating}")
        return entry.feedback_id

    def get_feedback_stats(self) -> Dict:
        """获取反馈统计"""
        if not self.feedback_data:
            return {"total": 0, "average_rating": 0, "distribution": {}}

        ratings = [f["rating"] for f in self.feedback_data]
        distribution = {i: ratings.count(i) for i in range(1, 6)}

        return {
            "total": len(self.feedback_data),
            "average_rating": sum(ratings) / len(ratings),
            "distribution": distribution,
        }

    def get_recent_feedback(self, n: int = 10) -> List[Dict]:
        """获取最近的反馈"""
        return sorted(
            self.feedback_data, key=lambda x: x["timestamp"], reverse=True
        )[:n]

    def get_high_quality_feedback(self, min_rating: int = 4) -> List[Dict]:
        """获取高质量反馈（用于后续训练）"""
        return [f for f in self.feedback_data if f["rating"] >= min_rating]


# 全局反馈管理器实例
_feedback_manager = None


def get_feedback_manager() -> FeedbackManager:
    """获取反馈管理器单例"""
    global _feedback_manager
    if _feedback_manager is None:
        _feedback_manager = FeedbackManager()
    return _feedback_manager


def submit_feedback(
    query: str,
    response: str,
    rating: int,
    comment: str = "",
    context: Dict = None,
) -> str:
    """便捷函数：提交反馈"""
    manager = get_feedback_manager()
    return manager.add_feedback(
        query=query,
        response=response,
        rating=rating,
        comment=comment,
        context=context,
    )
