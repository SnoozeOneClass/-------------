"""聊天历史管理模块 - 存储和管理对话历史"""
import json
import uuid
from datetime import datetime
from pathlib import Path
from typing import List, Dict, Optional
from dataclasses import dataclass, asdict, field
from loguru import logger

from ..config import CHAT_HISTORY_FILE


@dataclass
class ChatMessage:
    """单条聊天消息"""
    message_id: str
    role: str  # "user" or "assistant"
    content: str
    timestamp: str

    @classmethod
    def create(cls, role: str, content: str) -> "ChatMessage":
        """创建新消息"""
        return cls(
            message_id=str(uuid.uuid4()),
            role=role,
            content=content,
            timestamp=datetime.now().isoformat(),
        )


@dataclass
class ChatSession:
    """聊天会话"""
    session_id: str
    title: str
    created_at: str
    updated_at: str
    messages: List[ChatMessage] = field(default_factory=list)

    @classmethod
    def create(cls, title: str = "新对话") -> "ChatSession":
        """创建新会话"""
        now = datetime.now().isoformat()
        return cls(
            session_id=str(uuid.uuid4()),
            title=title,
            created_at=now,
            updated_at=now,
            messages=[],
        )

    def add_message(self, role: str, content: str) -> ChatMessage:
        """添加消息"""
        msg = ChatMessage.create(role, content)
        self.messages.append(msg)
        self.updated_at = datetime.now().isoformat()

        # 智能标题生成
        if role == "user" and len(self.messages) <= 3:
            # 使用第一条用户消息作为标题基础
            if len(self.messages) == 1 or (len(self.messages) == 3 and self.messages[0].role == "user"):
                self.title = self._generate_title(content)
        return msg

    def _generate_title(self, content: str) -> str:
        """生成会话标题（带时间戳以区分相同主题的对话）"""
        # 提取关键词
        keywords = self._extract_keywords(content)

        # 生成基础标题
        base_title = ""

        # 如果有明确的路面问题类型，使用它作为标题
        problem_types = {
            "裂缝": "裂缝病害分析",
            "坑洼": "坑洼病害分析",
            "沉降": "沉降问题分析",
            "积水": "积水问题分析",
            "养护": "养护方案咨询",
            "维修": "维修方案咨询",
            "设计": "路面设计咨询",
            "检测": "路面检测分析",
        }

        for keyword, title in problem_types.items():
            if keyword in content:
                base_title = title
                break

        # 使用关键词组合
        if not base_title and keywords:
            main_keyword = keywords[0][:15]
            if len(keywords) > 1:
                base_title = f"{main_keyword}等咨询"
            else:
                base_title = f"{main_keyword}"

        # 默认使用截断的内容
        if not base_title:
            base_title = content[:20] + "..." if len(content) > 20 else content

        # 添加时间信息以区分相同主题的对话
        time_suffix = self._format_time_suffix()
        return f"{base_title} · {time_suffix}"

    def _format_time_suffix(self) -> str:
        """格式化时间后缀"""
        now = datetime.now()
        created = datetime.fromisoformat(self.created_at)

        # 计算时间差
        delta = now.date() - created.date()

        if delta.days == 0:
            # 今天：显示时间
            return created.strftime("%H:%M")
        elif delta.days == 1:
            # 昨天
            return "昨天"
        elif delta.days < 7:
            # 一周内：显示星期
            weekdays = ["周一", "周二", "周三", "周四", "周五", "周六", "周日"]
            return weekdays[created.weekday()]
        else:
            # 更早：显示日期
            return created.strftime("%m-%d")

    def _extract_keywords(self, content: str) -> list:
        """提取关键词"""
        # 路面养护相关关键词库
        road_keywords = [
            "沥青", "混凝土", "路面", "道路", "养护", "维修", "裂缝",
            "坑洼", "沉降", "变形", "病害", "检测", "评估", "设计",
            "施工", "材料", "结构", "承载力", "弯沉", "模量", "厚度"
        ]

        found_keywords = []
        for keyword in road_keywords:
            if keyword in content:
                found_keywords.append(keyword)

        return found_keywords


class ChatHistoryManager:
    """聊天历史管理器"""

    def __init__(self, history_file: Path = None):
        self.history_file = history_file or CHAT_HISTORY_FILE
        self.sessions: List[ChatSession] = []
        self.current_session_id: Optional[str] = None
        self._load_history()

    def _load_history(self) -> None:
        """加载历史对话数据"""
        if self.history_file.exists():
            try:
                with open(self.history_file, "r", encoding="utf-8") as f:
                    data = json.load(f)
                # 解析会话数据
                self.sessions = []
                for session_data in data.get("sessions", []):
                    messages = [
                        ChatMessage(**msg_data)
                        for msg_data in session_data.get("messages", [])
                    ]
                    session = ChatSession(
                        session_id=session_data["session_id"],
                        title=session_data["title"],
                        created_at=session_data["created_at"],
                        updated_at=session_data["updated_at"],
                        messages=messages,
                    )
                    self.sessions.append(session)
                self.current_session_id = data.get("current_session_id")
                logger.info(f"加载了 {len(self.sessions)} 个历史会话")
            except Exception as e:
                logger.error(f"加载聊天历史失败: {e}")
                self.sessions = []
        else:
            logger.info("聊天历史文件不存在，创建新的记录")

    def save_history(self) -> None:
        """保存聊天历史"""
        try:
            data = {
                "current_session_id": self.current_session_id,
                "sessions": [
                    {
                        **asdict(session),
                        "messages": [asdict(msg) for msg in session.messages],
                    }
                    for session in self.sessions
                ],
            }
            with open(self.history_file, "w", encoding="utf-8") as f:
                json.dump(data, f, ensure_ascii=False, indent=2)
            logger.info(f"保存了 {len(self.sessions)} 个会话")
        except Exception as e:
            logger.error(f"保存聊天历史失败: {e}")

    def create_session(self, title: str = "新对话") -> ChatSession:
        """创建新会话"""
        session = ChatSession.create(title)
        self.sessions.insert(0, session)  # 新会话放在最前面
        self.current_session_id = session.session_id
        self.save_history()
        logger.info(f"创建新会话: {session.session_id}")
        return session

    def get_all_sessions(self) -> List[ChatSession]:
        """获取所有会话"""
        return self.sessions

    def get_session(self, session_id: str) -> Optional[ChatSession]:
        """获取指定会话"""
        for session in self.sessions:
            if session.session_id == session_id:
                return session
        return None

    def get_current_session(self) -> Optional[ChatSession]:
        """获取当前会话"""
        if self.current_session_id:
            return self.get_session(self.current_session_id)
        return None

    def set_current_session(self, session_id: str) -> bool:
        """设置当前会话"""
        if self.get_session(session_id):
            self.current_session_id = session_id
            self.save_history()
            return True
        return False

    def add_message_to_current(self, role: str, content: str) -> Optional[ChatMessage]:
        """向当前会话添加消息"""
        session = self.get_current_session()
        if not session:
            session = self.create_session()
        msg = session.add_message(role, content)
        self.save_history()
        return msg

    def delete_session(self, session_id: str) -> bool:
        """删除会话"""
        for i, session in enumerate(self.sessions):
            if session.session_id == session_id:
                self.sessions.pop(i)
                if self.current_session_id == session_id:
                    self.current_session_id = self.sessions[0].session_id if self.sessions else None
                self.save_history()
                logger.info(f"删除会话: {session_id}")
                return True
        return False


# 全局聊天历史管理器实例
_chat_history_manager = None


def get_chat_history_manager() -> ChatHistoryManager:
    """获取聊天历史管理器单例"""
    global _chat_history_manager
    if _chat_history_manager is None:
        _chat_history_manager = ChatHistoryManager()
    return _chat_history_manager
