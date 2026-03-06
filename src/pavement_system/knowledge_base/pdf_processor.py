"""PDF处理模块"""
import fitz  # PyMuPDF
from pathlib import Path
from typing import List, Dict
from loguru import logger


class PDFProcessor:
    """PDF文档处理器"""

    def __init__(self):
        self.text_chunks = []

    def extract_text(self, pdf_path: Path) -> str:
        """从PDF提取文本"""
        try:
            doc = fitz.open(pdf_path)
            text = ""
            for page in doc:
                text += page.get_text()
            doc.close()
            return text
        except Exception as e:
            logger.error(f"提取PDF文本失败 {pdf_path}: {e}")
            return ""

    def chunk_text(
        self, text: str, chunk_size: int = 500, overlap: int = 50
    ) -> List[str]:
        """将文本分块"""
        chunks = []
        start = 0

        while start < len(text):
            end = start + chunk_size
            chunk = text[start:end]

            # 避免在句子中间截断
            if end < len(text):
                # 找最后一个句号、问号或换行
                for sep in [".", "。", "?", "？", "\n"]:
                    last_sep = chunk.rfind(sep)
                    if last_sep > chunk_size * 0.5:
                        chunk = chunk[: last_sep + 1]
                        end = start + last_sep + 1
                        break

            chunks.append(chunk.strip())
            start = end - overlap

        return [c for c in chunks if c]

    def process_pdf(self, pdf_path: Path, source_name: str = None) -> List[Dict]:
        """处理单个PDF文件"""
        if source_name is None:
            source_name = pdf_path.stem

        logger.info(f"处理PDF: {pdf_path}")

        text = self.extract_text(pdf_path)
        if not text:
            return []

        chunks = self.chunk_text(text)

        # 创建带元数据的文档块
        documents = []
        for i, chunk in enumerate(chunks):
            documents.append({
                "id": f"{source_name}_{i}",
                "text": chunk,
                "metadata": {
                    "source": source_name,
                    "chunk_index": i,
                    "file_path": str(pdf_path),
                },
            })

        logger.info(f"生成 {len(documents)} 个文档块")
        return documents

    def process_directory(self, pdf_dir: Path) -> List[Dict]:
        """处理目录下所有PDF"""
        all_documents = []

        for pdf_path in pdf_dir.glob("*.pdf"):
            docs = self.process_pdf(pdf_path)
            all_documents.extend(docs)

        logger.info(f"总共处理 {len(all_documents)} 个文档块")
        return all_documents
