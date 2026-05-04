# Project Helper - 项目学习助手

输入一个 GitHub 仓库地址，AI 自动分析项目源码，生成通俗易懂的中文分析报告，还可以针对代码提问。

## 功能

- **项目分析** — 克隆 GitHub 仓库，AI 深度分析代码架构，生成结构化的 Markdown 报告
- **智能问答** — 基于项目源码回答你的问题，Agent 会实际读取文件和搜索代码
- **历史记录** — 已分析的项目自动缓存，无需重复分析

## 快速开始

### 环境要求

- Python 3.10+
- Node.js 18+
- NewAPI 兼容的 API Key（或其他 OpenAI 兼容网关）

### 后端

```bash
cd backend
pip install -r requirements.txt

# 设置环境变量
export NEWAPI_API_KEY="your-api-key"
export NEWAPI_BASE_URL="your-api-base-url"
export NEWAPI_MODEL="glm-5.1"

uvicorn main:app --reload --port 8000
```

### 前端

```bash
cd frontend
npm install
npm run dev
```

前端开发服务器运行在 `http://localhost:5173`，自动代理 `/api` 到后端。

### 生产部署

```bash
cd frontend && npm run build
cd ../backend && uvicorn main:app --port 8000
```

前端构建产物在 `frontend/dist/`，FastAPI 会自动将其作为静态文件提供服务，只需访问 `http://localhost:8000` 即可。

## 技术栈

| 层 | 技术 |
|---|------|
| 后端框架 | FastAPI (Python) |
| 数据库 | SQLite + SQLAlchemy (async) |
| AI 引擎 | LangChain + OpenAI 兼容 API |
| 前端 | Vue 3 + Vite + Vue Router |
| Markdown 渲染 | marked + highlight.js |

## API 端点

| 方法 | 路径 | 说明 |
|------|------|------|
| GET | `/api/health` | 健康检查 |
| POST | `/api/analysis/start` | 开始分析（SSE 进度流） |
| GET | `/api/analysis/history` | 获取分析历史列表 |
| GET | `/api/analysis/report/{hash}` | 获取缓存的分析报告 |
| POST | `/api/qa/ask` | 提问（SSE 流式回答） |

## 项目结构

```
project-helper/
├── backend/
│   ├── main.py              # FastAPI 入口
│   ├── config.py            # 配置
│   ├── database.py          # 数据库模型
│   ├── models.py            # Pydantic 模型
│   ├── routes_analysis.py   # 分析相关路由
│   ├── routes_qa.py         # 问答相关路由
│   ├── analysis_engine.py   # 分析引擎
│   ├── qa_engine.py         # 问答引擎
│   ├── github_clone.py      # Git 操作工具
│   └── requirements.txt     # Python 依赖
├── frontend/
│   ├── src/
│   │   ├── main.js          # Vue 入口 + 路由
│   │   ├── App.vue          # 根组件
│   │   ├── style.css        # 全局样式
│   │   └── views/
│   │       ├── HomeView.vue     # 首页
│   │       ├── AnalysisView.vue # 分析报告页
│   │       └── QaView.vue       # 问答页
│   └── package.json
└── CLAUDE.md
```
