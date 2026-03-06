"""
Embedding 客户端 - 支持本地模型和在线 API

使用在线 API 的优势：
1. 零本地模型加载时间
2. 更小的内存占用
3. 适合多用户场景

缺点：
1. 需要网络连接
2. 有 API 调用费用
"""
from abc import ABC, abstractmethod
from typing import List, Union
import numpy as np
import requests
import os
from loguru import logger


class BaseEmbeddingClient(ABC):
    """Embedding 客户端抽象基类"""

    @abstractmethod
    def encode(self, texts: Union[str, List[str]]) -> np.ndarray:
        """
        将文本转换为向量

        Args:
            texts: 单个文本或文本列表

        Returns:
            向量数组，shape: (n_texts, embedding_dim)
        """
        pass

    @property
    @abstractmethod
    def dimension(self) -> int:
        """向量维度"""
        pass


class LocalEmbeddingClient(BaseEmbeddingClient):
    """
    本地 Embedding 客户端
    使用 sentence-transformers 在本地计算向量
    """

    def __init__(self, model_name: str = "BAAI/bge-small-zh-v1.5", device: str = None):
        """
        初始化本地 embedding 客户端

        Args:
            model_name: 模型名称
            device: 计算设备，None 表示自动选择
        """
        from sentence_transformers import SentenceTransformer

        self.model_name = model_name
        logger.info(f"加载本地 embedding 模型: {model_name}")

        self.model = SentenceTransformer(model_name, device=device)
        self._dimension = self.model.get_sentence_embedding_dimension()

        logger.info(f"Embedding 模型加载完成，维度: {self._dimension}")

    def encode(self, texts: Union[str, List[str]]) -> np.ndarray:
        """将文本转换为向量"""
        if isinstance(texts, str):
            texts = [texts]

        # 对于 BGE 模型，需要在文本前添加指令
        if "bge" in self.model_name.lower():
            texts = [f"Represent this sentence for searching relevant passages: {t}" for t in texts]

        embeddings = self.model.encode(texts, normalize_embeddings=True)
        return embeddings

    @property
    def dimension(self) -> int:
        return self._dimension


class VolcanoEmbeddingClient(BaseEmbeddingClient):
    """
    火山引擎 Embedding API 客户端
    使用火山引擎在线 API 计算向量，无需本地模型
    """

    def __init__(
        self,
        api_key: str = None,
        model: str = "bge-large-zh",
        base_url: str = "https://ark.cn-beijing.volces.com/api/v3",
    ):
        """
        初始化火山引擎 embedding 客户端

        Args:
            api_key: API 密钥，默认从环境变量获取
            model: 模型名称
            base_url: API 基础 URL
        """
        self.api_key = api_key or os.getenv("OPENAI_API_KEY")
        self.model = model
        self.base_url = base_url
        self._dimension = 1024  # bge-large-zh 的维度

        if not self.api_key:
            raise ValueError("API key is required")

        logger.info(f"初始化火山引擎 embedding 客户端，模型: {model}")

    def encode(self, texts: Union[str, List[str]]) -> np.ndarray:
        """通过 API 将文本转换为向量"""
        if isinstance(texts, str):
            texts = [texts]

        # 火山引擎 embedding API 调用
        url = f"{self.base_url}/embeddings"
        headers = {
            "Authorization": f"Bearer {self.api_key}",
            "Content-Type": "application/json",
        }

        embeddings = []
        # 火山引擎 API 每次最多处理 1 条文本
        for text in texts:
            data = {
                "model": self.model,
                "input": [text],
                "encoding_format": "float",
            }

            try:
                response = requests.post(url, headers=headers, json=data, timeout=30)
                response.raise_for_status()
                result = response.json()
                embedding = result["data"][0]["embedding"]
                embeddings.append(embedding)
            except Exception as e:
                logger.error(f"Embedding API 调用失败: {e}")
                raise

        return np.array(embeddings)

    @property
    def dimension(self) -> int:
        return self._dimension


class EmbeddingClientFactory:
    """Embedding 客户端工厂"""

    _clients = {}
    _default_type = "local"  # 默认使用本地模型

    @classmethod
    def get_client(
        cls,
        client_type: str = None,
        **kwargs
    ) -> BaseEmbeddingClient:
        """
        获取 embedding 客户端

        Args:
            client_type: 客户端类型，"local" 或 "volcano"
            **kwargs: 传递给客户端构造函数的参数
        """
        client_type = client_type or cls._default_type

        cache_key = f"{client_type}_{hash(str(kwargs))}"

        if cache_key not in cls._clients:
            if client_type == "local":
                cls._clients[cache_key] = LocalEmbeddingClient(**kwargs)
            elif client_type == "volcano":
                cls._clients[cache_key] = VolcanoEmbeddingClient(**kwargs)
            else:
                raise ValueError(f"Unknown client type: {client_type}")

        return cls._clients[cache_key]

    @classmethod
    def set_default_type(cls, client_type: str):
        """设置默认客户端类型"""
        cls._default_type = client_type

    @classmethod
    def clear_cache(cls):
        """清除缓存"""
        cls._clients.clear()


# 便捷函数
def get_embedding_client(client_type: str = None, **kwargs) -> BaseEmbeddingClient:
    """获取 embedding 客户端的便捷函数"""
    return EmbeddingClientFactory.get_client(client_type, **kwargs)
