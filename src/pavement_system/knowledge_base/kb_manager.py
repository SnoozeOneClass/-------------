"""知识库管理器 - 提供完整的知识库生命周期管理"""
import json
import hashlib
from datetime import datetime
from pathlib import Path
from typing import List, Dict, Optional
from dataclasses import dataclass, asdict
from loguru import logger

from .pdf_processor import PDFProcessor
from .vector_store import VectorStore
from ..config import CHROMA_DIR, PDF_DIR, EMBEDDING_MODEL


@dataclass
class DocumentInfo:
    """PDF文档信息"""
    filename: str
    file_path: str
    file_size: int
    modified_time: float
    content_hash: str
    page_count: int = 0
    processed_at: Optional[str] = None


class KBManager:
    """知识库管理器"""

    def __init__(self, kb_dir: Path = None):
        self.kb_dir = kb_dir or CHROMA_DIR.parent
        self.metadata_file = self.kb_dir / "kb_metadata.json"
        self.pdf_dir = PDF_DIR

        self.kb_dir.mkdir(parents=True, exist_ok=True)
        self.metadata = self._load_metadata()

    def _load_metadata(self) -> Dict:
        if self.metadata_file.exists():
            try:
                with open(self.metadata_file, "r", encoding="utf-8") as f:
                    return json.load(f)
            except Exception as e:
                logger.error(f"加载知识库元数据失败: {e}")
        return {"documents": {}, "last_update": None}

    def _save_metadata(self) -> None:
        try:
            with open(self.metadata_file, "w", encoding="utf-8") as f:
                json.dump(self.metadata, f, ensure_ascii=False, indent=2)
        except Exception as e:
            logger.error(f"保存知识库元数据失败: {e}")

    def _get_file_hash(self, file_path: Path) -> str:
        try:
            with open(file_path, "rb") as f:
                return hashlib.md5(f.read()).hexdigest()
        except Exception as e:
            logger.error(f"计算文件哈希失败: {e}")
            return ""

    def scan_pdf_files(self) -> List[DocumentInfo]:
        documents = []
        if not self.pdf_dir.exists():
            return documents

        for pdf_file in self.pdf_dir.glob("*.pdf"):
            stat = pdf_file.stat()
            content_hash = self._get_file_hash(pdf_file)

            doc_info = DocumentInfo(
                filename=pdf_file.name,
                file_path=str(pdf_file),
                file_size=stat.st_size,
                modified_time=stat.st_mtime,
                content_hash=content_hash,
            )
            documents.append(doc_info)

        return documents

    def detect_changes(self) -> Dict:
        current_docs = self.scan_pdf_files()
        previous_docs = self.metadata.get("documents", {})

        changes = {
            "added": [],
            "modified": [],
            "removed": [],
            "unchanged": [],
        }

        current_filenames = {doc.filename for doc in current_docs}
        previous_filenames = set(previous_docs.keys())

        for doc in current_docs:
            filename = doc.filename
            if filename not in previous_filenames:
                changes["added"].append(doc)
            else:
                prev_hash = previous_docs[filename].get("content_hash", "")
                if prev_hash != doc.content_hash:
                    changes["modified"].append(doc)
                else:
                    changes["unchanged"].append(doc)

        for filename in previous_filenames:
            if filename not in current_filenames:
                removed_doc_info = previous_docs[filename]
                changes["removed"].append(removed_doc_info)

        return changes

    def update_knowledge_base(self, force_full_rebuild: bool = False) -> Dict:
        result = {
            "success": False,
            "message": "",
            "added_docs": 0,
            "modified_docs": 0,
            "removed_docs": 0,
            "total_docs": 0,
        }

        try:
            if force_full_rebuild:
                logger.info("强制完全重建知识库...")
                vector_store = VectorStore()
                vector_store.delete_collection()

                pdf_processor = PDFProcessor()
                documents = pdf_processor.process_directory(self.pdf_dir)

                if documents:
                    vector_store = VectorStore()
                    vector_store.add_documents(documents)

                current_docs = self.scan_pdf_files()
                self.metadata["documents"] = {
                    doc.filename: asdict(doc) for doc in current_docs
                }
                self.metadata["last_update"] = datetime.now().isoformat()
                self._save_metadata()

                result["success"] = True
                result["message"] = f"知识库已完全重建，包含 {len(documents)} 个文档"
                result["total_docs"] = len(documents)

            else:
                changes = self.detect_changes()

                if not any(changes[k] for k in ["added", "modified", "removed"]):
                    result["success"] = True
                    result["message"] = "知识库已是最新状态，无需更新"
                    return result

                if changes["modified"] or changes["removed"]:
                    logger.info("检测到修改或删除，执行完全重建")
                    return self.update_knowledge_base(force_full_rebuild=True)

                if changes["added"]:
                    pdf_processor = PDFProcessor()
                    all_documents = []

                    for doc_info in changes["added"]:
                        pdf_path = Path(doc_info.file_path)
                        if pdf_path.exists():
                            try:
                                docs = pdf_processor.process_file(pdf_path)
                                all_documents.extend(docs)
                                logger.info(f"处理新文档: {pdf_path.name}")
                            except Exception as e:
                                logger.error(f"处理PDF失败 {pdf_path}: {e}")

                    if all_documents:
                        vector_store = VectorStore()
                        vector_store.add_documents(all_documents)

                    result["added_docs"] = len(changes["added"])
                    result["total_docs"] = len(self.metadata.get("documents", {})) + len(changes["added"])

                current_docs = self.scan_pdf_files()
                self.metadata["documents"] = {
                    doc.filename: asdict(doc) for doc in current_docs
                }
                self.metadata["last_update"] = datetime.now().isoformat()
                self._save_metadata()

                result["success"] = True
                result["message"] = f"知识库更新完成：新增 {result['added_docs']} 个文档"

        except Exception as e:
            logger.error(f"更新知识库失败: {e}")
            result["message"] = f"更新失败: {str(e)}"

        return result

    def get_kb_stats(self) -> Dict:
        docs = self.metadata.get("documents", {})
        return {
            "total_documents": len(docs),
            "total_size_mb": sum(d.get("file_size", 0) for d in docs.values()) / (1024 * 1024),
            "last_update": self.metadata.get("last_update", "从未"),
            "embedding_model": self.embedding_model_name,
        }