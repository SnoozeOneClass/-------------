"""向量数据库模块"""
import chromadb
from chromadb.config import Settings
from sentence_transformers import SentenceTransformer
from typing import List, Dict, Optional
from pathlib import Path
from loguru import logger

from ..config import CHROMA_CONFIG, EMBEDDING_MODEL


class VectorStore:
    """Chroma向量数据库管理 - 支持embedding模型单例缓存"""

    # 类级别的embedding模型缓存 - 所有实例共享
    _embedding_model_cache = None
    _embedding_model_name = None

    def __init__(
        self,
        persist_directory: str = None,
        collection_name: str = None,
        embedding_model: str = None,
    ):
        self.persist_directory = persist_directory or CHROMA_CONFIG["persist_directory"]
        self.collection_name = collection_name or CHROMA_CONFIG["collection_name"]
        # 使用传入的模型名或配置中的模型名
        self.embedding_model_name = embedding_model or EMBEDDING_MODEL

        # 如果模型名变化，清除缓存
        if VectorStore._embedding_model_name != self.embedding_model_name:
            VectorStore._embedding_model_cache = None
            VectorStore._embedding_model_name = self.embedding_model_name

        # 初始化Chroma客户端 - 使用PersistentClient确保持久化
        logger.info(f"初始化Chroma客户端，持久化目录: {self.persist_directory}")
        try:
            # ChromaDB 0.4+ 使用 PersistentClient
            self.client = chromadb.PersistentClient(
                path=str(self.persist_directory),
                settings=Settings(
                    anonymized_telemetry=False,
                )
            )
            logger.info("使用 PersistentClient 创建客户端成功")
        except Exception as e:
            logger.warning(f"PersistentClient 创建失败: {e}，尝试使用旧版 Client")
            try:
                # 旧版本使用 Client + Settings
                self.client = chromadb.Client(
                    Settings(
                        persist_directory=str(self.persist_directory),
                        anonymized_telemetry=False,
                    )
                )
                logger.info("使用旧版 Client 创建客户端成功")
            except Exception as e2:
                logger.error(f"创建Chroma客户端失败: {e2}")
                raise

        # 获取或创建集合
        self.collection = self.client.get_or_create_collection(
            name=self.collection_name,
            metadata={"hnsw:space": "cosine"},
        )

    def _get_or_load_embedding_model(self):
        """获取embedding模型，使用类级别单例缓存"""
        if VectorStore._embedding_model_cache is None:
            logger.info(f"首次加载embedding模型: {VectorStore._embedding_model_name}")
            VectorStore._embedding_model_cache = SentenceTransformer(
                VectorStore._embedding_model_name
            )
            logger.info(f"embedding模型加载完成")
        return VectorStore._embedding_model_cache

    @property
    def embedding_model(self):
        """获取embedding模型（使用缓存）"""
        return self._get_or_load_embedding_model()

    def add_documents(self, documents: List[Dict]) -> None:
        """添加文档到向量库"""
        if not documents:
            logger.warning("没有文档需要添加")
            return

        # 准备数据
        ids = [doc["id"] for doc in documents]
        texts = [doc["text"] for doc in documents]
        metadatas = [doc["metadata"] for doc in documents]

        # 生成嵌入向量
        logger.info(f"为 {len(documents)} 个文档生成嵌入向量...")
        embeddings = self.embedding_model.encode(texts, show_progress_bar=True)

        # 添加到集合
        self.collection.add(
            ids=ids,
            documents=texts,
            metadatas=metadatas,
            embeddings=embeddings.tolist(),
        )

        # 强制持久化到磁盘
        try:
            self.client.persist()
            logger.info(f"成功添加 {len(documents)} 个文档并已持久化")
        except AttributeError:
            # 新版Chroma可能自动持久化
            logger.info(f"成功添加 {len(documents)} 个文档")

    def search(
        self, query: str, top_k: int = 5, filters: Optional[Dict] = None
    ) -> List[Dict]:
        """语义搜索"""
        # 生成查询向量
        query_embedding = self.embedding_model.encode([query])

        # 执行搜索
        results = self.collection.query(
            query_embeddings=query_embedding.tolist(),
            n_results=top_k,
            where=filters,
            include=["documents", "metadatas", "distances"],
        )

        # 格式化结果
        formatted_results = []
        for i in range(len(results["ids"][0])):
            formatted_results.append({
                "id": results["ids"][0][i],
                "text": results["documents"][0][i],
                "metadata": results["metadatas"][0][i],
                "score": 1 - results["distances"][0][i],  # 转换为相似度
            })

        return formatted_results

    def delete_collection(self) -> None:
        """删除集合"""
        try:
            self.client.delete_collection(name=self.collection_name)
            logger.info(f"已删除集合: {self.collection_name}")
        except Exception as e:
            logger.error(f"删除集合失败: {e}")

    def get_collection_info(self) -> dict:
        """获取集合详细信息"""
        try:
            count = self.collection.count()
            # 尝试获取集合的元数据信息
            peek = self.collection.peek(limit=1)
            sample_doc = peek.get("documents", [""])[0] if peek else ""

            return {
                "name": self.collection_name,
                "document_count": count,
                "embedding_model": self.embedding_model_name,
                "sample_preview": sample_doc[:200] + "..." if len(sample_doc) > 200 else sample_doc,
                "persist_directory": self.persist_directory,
            }
        except Exception as e:
            logger.error(f"获取集合信息失败: {e}")
            return {
                "name": self.collection_name,
                "document_count": 0,
                "error": str(e),
            }

    def get_stats(self) -> Dict:
        """获取集合统计信息"""
        count = self.collection.count()
        return {
            "collection_name": self.collection_name,
            "document_count": count,
            "persist_directory": self.persist_directory,
            "embedding_model": self.embedding_model_name,
        }
