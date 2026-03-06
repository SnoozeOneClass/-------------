#!/usr/bin/env python3
"""初始化知识库 - 处理PDF并构建向量数据库"""
import sys
from pathlib import Path

# 添加项目路径
project_root = Path(__file__).parent.parent
sys.path.insert(0, str(project_root / "src"))

from loguru import logger
from pavement_system.knowledge_base.kb_manager import KBManager
from pavement_system.config import PDF_DIR

logger.add("logs/init_kb.log", rotation="10 MB")


def init_knowledge_base():
    """初始化知识库"""
    logger.info("开始初始化知识库...")

    # 检查PDF目录
    if not PDF_DIR.exists():
        logger.error(f"PDF目录不存在: {PDF_DIR}")
        print(f"[ERROR] PDF目录不存在: {PDF_DIR}")
        print("请确保PDF文件放在 data/raw/pdfs/ 目录下")
        return False

    # 查找PDF文件
    pdf_files = list(PDF_DIR.glob("*.pdf"))
    if not pdf_files:
        logger.error(f"未找到PDF文件: {PDF_DIR}")
        print(f"[ERROR] 未找到PDF文件: {PDF_DIR}")
        return False

    print(f"[PDF] 找到 {len(pdf_files)} 个PDF文件:")
    for pdf in pdf_files:
        print(f"   - {pdf.name}")

    # 使用 KBManager 进行完整的知识库构建
    logger.info("使用 KBManager 构建知识库...")
    print("\n[BUILD] 构建知识库（包含元数据管理）...")

    try:
        manager = KBManager()
        result = manager.update_knowledge_base(force_full_rebuild=True)

        if result["success"]:
            logger.info(f"知识库构建完成: {result}")
            print(f"\n[OK] 知识库构建完成!")
            print(f"   - {result['message']}")
            print(f"   - 文档数: {result['total_docs']}")
            return True
        else:
            logger.error(f"知识库构建失败: {result['message']}")
            print(f"[ERROR] 知识库构建失败: {result['message']}")
            return False

    except Exception as e:
        logger.error(f"知识库构建失败: {e}")
        print(f"[ERROR] 知识库构建失败: {e}")
        import traceback
        traceback.print_exc()
        return False


def check_knowledge_base():
    """检查知识库状态"""
    print("\n[STATUS] 知识库状态检查\n")

    # 检查PDF文件
    pdf_files = list(PDF_DIR.glob("*.pdf")) if PDF_DIR.exists() else []
    print(f"PDF文件: {len(pdf_files)} 个")
    for pdf in pdf_files:
        print(f"  - {pdf.name}")

    # 检查知识库管理器
    try:
        manager = KBManager()
        docs = manager.metadata.get("documents", {})
        print(f"\n知识库元数据:")
        print(f"  - 文档数: {len(docs)}")
        print(f"  - 最后更新: {manager.metadata.get('last_update', '从未')}")
    except Exception as e:
        print(f"\n知识库元数据: 未初始化 ({e})")


if __name__ == "__main__":
    import argparse

    parser = argparse.ArgumentParser(description="知识库初始化工具")
    parser.add_argument(
        "--check", action="store_true", help="检查知识库状态"
    )
    parser.add_argument(
        "--force", action="store_true", help="强制重新初始化"
    )

    args = parser.parse_args()

    if args.check:
        check_knowledge_base()
    else:
        if args.force:
            # 强制重新初始化：删除现有向量库
            import shutil

            chroma_dir = Path(project_root) / "data" / "vector_db"
            if chroma_dir.exists():
                shutil.rmtree(chroma_dir)
                print("[CLEAN] 已清除现有向量数据库")

        success = init_knowledge_base()
        sys.exit(0 if success else 1)
