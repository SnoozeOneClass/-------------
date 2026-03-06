# 城市道路养护智能决策系统

<div align="center">

![License](https://img.shields.io/badge/license-MIT-blue.svg)
![Python](https://img.shields.io/badge/python-3.11+-blue.svg)
![Node](https://img.shields.io/badge/node-18+-green.svg)

**基于知识库与物理模型的智能道路养护决策系统**

[功能特性](#-功能特性) • [快速开始](#-快速开始) • [使用指南](#-使用指南) • [技术架构](#-技术架构)

</div>

---

## 📖 项目简介

城市道路养护智能决策系统是一款专业的 AI 辅助决策工具，旨在为道路养护工作提供科学、精准的技术支持。系统集成了专业知识库检索、物理信息神经网络（PINN）分析和智能学习能力，能够快速响应各类道路养护问题。

### 核心优势

- 🎯 **专业可靠**：基于道路养护规范和技术文档构建的知识库
- 🧠 **智能分析**：PINN 物理模型反演计算路面结构参数
- 📚 **持续学习**：利用历史高质量问答优化回答质量
- 💬 **友好交互**：现代化 Web 界面，支持多会话管理

---

## ✨ 功能特性

### 1. 智能问答系统
- 基于 RAG（检索增强生成）技术的知识库问答
- 支持道路病害诊断、养护方案推荐、技术规范查询
- 自动引用相关规范文档，确保回答的专业性

### 2. 物理模型分析
- 集成 PINN（物理信息神经网络）弯沉数据反演
- 输入弯沉测试数据，自动计算路面结构层模量
- 提供科学的结构评估和养护建议

### 3. 智能学习功能
- 从历史高质量问答中提取示例
- 动态优化回答质量和准确性
- 支持用户反馈评价（1-5 星评分）

### 4. 会话管理
- 多会话并行，自动保存历史记录
- 智能标题生成，快速定位历史对话
- 支持会话删除和标题编辑

### 5. 知识库管理
- 可视化查看知识库状态
- 支持在线更新文档库
- 自动处理 PDF 文档并建立索引

---

## 🚀 快速开始

### 环境要求

- **Python**: 3.11 或更高版本
- **Node.js**: 18 或更高版本
- **内存**: 建议 8GB 以上
- **磁盘**: 建议 5GB 以上可用空间

### 安装步骤

#### 1. 克隆项目

```bash
git clone https://github.com/your-username/road-maintenance-assistant.git
cd road-maintenance-assistant
```

#### 2. 配置环境变量

复制 `.env.example` 为 `.env`，并填入你的 API Key：

```bash
cp .env.example .env
```

编辑 `.env` 文件：

```env
# 使用火山引擎（豆包）
OPENAI_API_KEY=your_api_key_here
OPENAI_BASE_URL=https://ark.cn-beijing.volces.com/api/coding/v3
DEFAULT_LLM_PROVIDER=openai
DEFAULT_MODEL=ark-code-latest

# 或使用 Anthropic Claude
ANTHROPIC_API_KEY=your_anthropic_key_here
DEFAULT_LLM_PROVIDER=anthropic
```

#### 3. 安装依赖

**后端依赖：**

```bash
cd backend
pip install -r requirements.txt
```

**前端依赖：**

```bash
cd frontend
npm install
```

#### 4. 初始化知识库

首次运行需要初始化知识库（约需 2-5 分钟）：

```bash
cd scripts
python init_knowledge_base.py
```

#### 5. 启动服务

**方式一：一键启动（Windows）**

双击运行 `start_simple.bat`

**方式二：手动启动**

启动后端（终端 1）：
```bash
cd backend
python -m uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
```

启动前端（终端 2）：
```bash
cd frontend
npm run dev
```

#### 6. 访问系统

打开浏览器访问：http://localhost:5173

---

## 💡 使用指南

### 基础问答

在输入框中输入道路养护相关问题，系统会基于知识库给出专业回答。

**示例问题：**
- "沥青路面出现裂缝如何处理？"
- "水泥混凝土路面坑槽修补方案"
- "路面病害的主要类型有哪些？"
- "如何评估路面结构承载能力？"

### 物理模型分析

1. 点击左侧边栏的 **"物理模型分析"** 开关
2. 在问题中提供弯沉测试数据和结构参数：
   ```
   我的道路参数如下：
   各点弯沉为 10mm, 20mm, 30mm, 40mm, 50mm, 60mm, 70mm
   土基模量是 50 MPa
   基层模量是 300 MPa
   基层厚度是 0.2m
   面层厚度是 0.15m
   请给出养护建议
   ```
3. 系统将自动反演计算面层模量，并结合知识库给出综合分析

### 智能学习

- 默认开启，系统会从历史高质量问答中学习
- 可在左侧边栏关闭此功能
- 通过反馈评价帮助系统持续改进

### 反馈评价

每次 AI 回答后，可以：
- 给出 1-5 星评分
- 选择反馈原因（准确、完整、实用、清晰等）
- 添加文字评论（可选）

高质量的反馈将用于优化系统回答。

### 知识库管理

**查看状态：**
点击左侧边栏的 **"知识库"** 查看当前文档数量和状态。

**添加文档：**
1. 将新的 PDF 文档放入 `data/raw/pdfs/` 目录
2. 点击 **"更新"** 按钮
3. 等待系统处理完成

**重建知识库：**
```bash
cd scripts
python init_knowledge_base.py
```

---

## 🏗️ 技术架构

### 前端技术栈
- **框架**: React 18 + TypeScript
- **构建工具**: Vite
- **UI 框架**: Tailwind CSS
- **状态管理**: Zustand
- **HTTP 客户端**: Axios

### 后端技术栈
- **框架**: FastAPI
- **异步支持**: Uvicorn
- **日志**: Loguru

### AI 技术栈
- **知识库**: ChromaDB（向量数据库）
- **向量模型**: BAAI/bge-small-zh-v1.5
- **LLM**: 支持 OpenAI / Anthropic Claude / 火山引擎
- **物理模型**: PyTorch + PINN

### 项目结构

```
road-maintenance-assistant/
├── backend/              # FastAPI 后端服务
│   ├── app/
│   │   ├── api/         # API 路由（chat, sessions, kb, pinn, feedback）
│   │   └── main.py      # 应用入口
│   └── requirements.txt
├── frontend/            # React 前端应用
│   ├── src/
│   │   ├── components/  # UI 组件
│   │   ├── stores/      # 状态管理
│   │   └── api/         # API 调用
│   └── package.json
├── src/pavement_system/ # 业务核心逻辑
│   ├── components/      # 决策引擎
│   ├── knowledge_base/  # 知识库管理
│   ├── pinn/           # PINN 模型接口
│   ├── chat_history/   # 会话管理
│   └── feedback/       # 反馈系统
├── data/               # 数据目录
│   ├── raw/pdfs/       # 原始 PDF 文档
│   ├── vector_db/      # 向量数据库（自动生成）
│   ├── chat_history/   # 会话历史（自动生成）
│   └── feedback/       # 反馈数据（自动生成）
├── models/             # PINN 模型文件
├── scripts/            # 工具脚本
│   └── init_knowledge_base.py
├── .env.example        # 环境变量模板
└── start_simple.bat    # 一键启动脚本（Windows）
```

---

## 🔧 配置说明

### LLM 提供商配置

系统支持多种 LLM 提供商，在 `.env` 中配置：

**火山引擎（豆包）：**
```env
OPENAI_API_KEY=your_key
OPENAI_BASE_URL=https://ark.cn-beijing.volces.com/api/coding/v3
DEFAULT_LLM_PROVIDER=openai
DEFAULT_MODEL=ark-code-latest
```

**Anthropic Claude：**
```env
ANTHROPIC_API_KEY=your_key
DEFAULT_LLM_PROVIDER=anthropic
```

**阿里云通义千问：**
```env
DASHSCOPE_API_KEY=your_key
DEFAULT_LLM_PROVIDER=dashscope
```

### 向量模型配置

可选择不同大小的向量模型：

```env
# 大模型（推荐，精度高）
EMBEDDING_MODEL=BAAI/bge-large-zh-v1.5  # ~1.3GB

# 小模型（速度快，精度略低）
EMBEDDING_MODEL=BAAI/bge-small-zh-v1.5  # ~400MB
```

---

## 🐛 常见问题

### Q: 启动后提示"知识库未就绪"

**A:** 首次运行需要初始化知识库：
```bash
cd scripts
python init_knowledge_base.py
```

### Q: 端口被占用

**A:** 修改端口配置：
- 后端：修改 `start_simple.bat` 中的 `--port 8000`
- 前端：修改 `frontend/vite.config.ts` 中的 `server.port`

### Q: 依赖安装失败

**A:** 确保使用正确的 Python 版本（3.11+）：
```bash
python --version
pip install --upgrade pip
```

### Q: 向量模型下载慢

**A:** 使用国内镜像：
```bash
export HF_ENDPOINT=https://hf-mirror.com
```

### Q: 前端无法连接后端

**A:** 检查后端是否正常启动，访问 http://localhost:8000/docs 查看 API 文档。

---

## 📊 系统截图

### 主界面

![主界面](images/screenshot-main.png)

*智能问答界面，支持多会话管理*

---

## 🤝 贡献指南

欢迎提交 Issue 和 Pull Request！本项目采用开源协作模式，期待你的参与。

### 如何贡献

1. Fork 本项目
2. 创建特性分支 (`git checkout -b feature/AmazingFeature`)
3. 提交更改 (`git commit -m 'Add some AmazingFeature'`)
4. 推送到分支 (`git push origin feature/AmazingFeature`)
5. 开启 Pull Request

### 贡献方向

- 🐛 修复 Bug
- ✨ 添加新功能
- 📝 改进文档
- 🎨 优化 UI/UX
- 🚀 性能优化
- 🌐 多语言支持

---

## 📄 许可证

本项目采用 MIT 许可证，可自由用于商业和非商业用途。详见 [LICENSE](LICENSE) 文件。

---

## 📮 联系方式

如有问题或建议，欢迎通过以下方式联系：

- 提交 Issue: [GitHub Issues](https://github.com/your-username/road-maintenance-assistant/issues)
- 讨论区: [GitHub Discussions](https://github.com/your-username/road-maintenance-assistant/discussions)

---

## 🙏 致谢

感谢以下开源项目的支持：

- [FastAPI](https://fastapi.tiangolo.com/) - 现代化的 Python Web 框架
- [React](https://react.dev/) - 用户界面构建库
- [ChromaDB](https://www.trychroma.com/) - 向量数据库
- [PyTorch](https://pytorch.org/) - 深度学习框架
- [Tailwind CSS](https://tailwindcss.com/) - CSS 框架
- [Sentence Transformers](https://www.sbert.net/) - 文本向量化模型

---

## 🌟 Star History

如果这个项目对你有帮助，请给一个 Star 支持一下！

---

<div align="center">

**Made with ❤️ for Road Maintenance Professionals**

</div>
