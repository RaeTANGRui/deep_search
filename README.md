# Deep Search — 多智能体深度搜索系统

> 基于 **LangChain DeepAgents** + **FastAPI** 构建的企业级多智能体协作平台，集成「网络搜索 + 企业数据库 + RAG 知识库」三大数据源，面向沃华医药公司业务场景。

***

## 目录

- [项目简介](#项目简介)
- [核心特性](#核心特性)
- [系统架构](#系统架构)
- [目录结构](#目录结构)
- [环境准备](#环境准备)
- [快速开始](#快速开始)
- [配置说明](#配置说明)
- [API 文档](#api-文档)
- [WebSocket 协议](#websocket-协议)
- [工具与子智能体](#工具与子智能体)
- [工作流程示例](#工作流程示例)
- [常见问题](#常见问题)

***

## 项目简介

本项目演示了如何用 **LangChain DeepAgents 框架**构建一个能处理开放性复杂任务的多智能体系统：

- 主智能体负责任务规划、工具调用、文件生成
- 三个领域子智能体各司其职：网络搜索 / 内部数据库 / 企业知识库
- 通过 FastAPI + WebSocket 向前端**实时推送**思考过程和工具调用进度
- 支持文件上传 / 下载 / 列表查询，支持 Markdown / Word / PDF / Excel 多格式文件读写
- 通过 `ContextVar` 隔离并发请求，支持多用户同时使用

适用场景：企业级 RAG 问答、报告自动生成、多源信息整合分析。

***

## 核心特性

| 特性         | 说明                                          |
| ---------- | ------------------------------------------- |
| **多智能体协作** | 1 个主智能体 + 3 个子智能体，分工明确                      |
| **三路数据源**  | Tavily 网络搜索 / MySQL 业务库 / RAGFlow 企业知识库     |
| **流式响应**   | WebSocket 实时上报工具调用、子智能体委派、最终结果              |
| **多格式文件**  | 支持 `.md` / `.docx` / `.pdf` / `.xlsx` 上传与生成 |
| **会话隔离**   | 每个用户独立工作目录，`ContextVar` 保证异步隔离              |
| **安全下载**   | 路径越权校验，防止目录遍历攻击                             |
| **动态提示词**  | 工作目录、已上传文件自动注入到 Prompt                      |

***

## 系统架构

```
┌─────────────────────────────────────────────────────────┐
│                    Frontend (Browser)                    │
│         HTTP (REST) + WebSocket (实时进度)              │
└────────────────────────┬────────────────────────────────┘
                         │
┌────────────────────────▼────────────────────────────────┐
│              FastAPI (api/server.py)                     │
│   POST /api/task    POST /api/upload    GET /api/files   │
│   GET  /api/download  WS   /ws/{thread_id}              │
└────────────────────────┬────────────────────────────────┘
                         │
┌────────────────────────▼────────────────────────────────┐
│       Main Agent (agent/main_agent.py)                   │
│   • 任务规划与编排                                        │
│   • 工具：generate_markdown / convert_md_to_pdf / ...    │
│   • 子智能体委派（task 工具）                              │
└──────┬──────────────────┬──────────────────┬─────────────┘
       │                  │                  │
┌──────▼──────┐  ┌────────▼──────┐  ┌────────▼────────┐
│   Tavily    │  │    MySQL      │  │    RAGFlow      │
│  Sub-Agent  │  │   Sub-Agent   │  │   Sub-Agent     │
│             │  │               │  │                 │
│ • 联网搜索  │  │ • 查表信息    │  │ • 助手列表      │
│             │  │ • 查表数据    │  │ • 向助手提问    │
│             │  │ • 自定义SQL   │  │                 │
└─────────────┘  └───────────────┘  └─────────────────┘
       │                  │                  │
   Tavily API        MySQL DB         RAGFlow Server
```

***

## 目录结构

```
deep_search_mycode/
├── agent/                          # 智能体定义
│   ├── main_agent.py               # 主智能体入口
│   ├── llm.py                      # LLM 模型初始化
│   ├── config_load.py              # YAML 配置加载
│   └── subagents/                  # 三个子智能体
│       ├── tavily_sub_agent.py
│       ├── mysql_sub_agent.py
│       └── ragflow_sub_agent.py
│
├── tools/                          # LangChain 工具
│   ├── tavily_tool.py              # 联网搜索
│   ├── mysql_tools.py              # 数据库查询
│   ├── ragflow_tools.py            # RAGFlow 知识库
│   ├── markdown_tools.py           # 生成 Markdown
│   ├── pdf_tools.py                # MD → PDF
│   └── upload_file_read_tool.py    # 读取上传文件
│
├── api/                            # Web 服务层
│   ├── server.py                   # FastAPI 入口
│   ├── monitor.py                  # WebSocket 管理 + 工具监控
│   └── context.py                  # ContextVar 异步隔离
│
├── utils/                          # 通用工具
│   ├── path_utils.py               # 路径解析（防止越界/嵌套）
│   └── word_converter.py           # MD → Word → PDF
│
├── ragflow/                        # RAGFlow 知识库搭建脚本
│   ├── ragflow_use_demo.py
│   └── 1020企业面试真题.xlsx
│
├── prompt/
│   └── config.yml                  # 主/子智能体的 system_prompt 配置
│
├── output/                         # 生成的会话文件（运行时自动创建）
├── updated/                        # 用户上传的临时文件
│
├── .env                            # 环境变量（**不要提交**）
├── requirements.txt                # 依赖清单
└── README.md
```

***

## 环境准备

### 1. Python 版本

- **Python 3.12** （推荐，使用 `langgraph` conda 环境）

### 2. 创建并激活环境（推荐 conda）

```bash
conda create -n langgraph python=3.12 -y
conda activate langgraph
```

### 3. 安装依赖

```bash
pip install -r requirements.txt
```

> **注意**：如果你使用的是其他环境，确保 IDE 切换到与终端一致的 Python 解释器，避免出现「能装不能跑」的问题。

***

## 快速开始

### 1. 配置环境变量

复制并填写 `.env` 文件（项目根目录）：

```bash
# ===== LLM 配置（通义千问 OpenAI 兼容模式） =====
OPENAI_BASE_URL=https://dashscope.aliyuncs.com/compatible-mode/v1
OPENAI_API_KEY=sk-xxxxxxxxxxxxxx
LLM_QWEN_MAX=qwen-max

# ===== Tavily 网络搜索 =====
TAVILY_API_KEY=tvly-xxxxxxxxxxxxxx

# ===== MySQL 数据库 =====
MYSQL_HOST=localhost
MYSQL_PORT=3306
MYSQL_USER=root
MYSQL_PASSWORD=your_password
MYSQL_DATABASE=pharma_db

# ===== RAGFlow 企业知识库 =====
RAGFLOW_API_URL=http://your-ragflow-host
RAGFLOW_API_KEY=ragflow-xxxxxxxxxxxxxx
```

### 2. 启动服务

```bash
# 方式 1：直接运行
python api/server.py

# 方式 2：作为模块运行（推荐，sys.path 更稳）
python -m api.server
```

服务启动后默认监听 `http://0.0.0.0:8000`，前端可通过 `ws://host:8000/ws/{thread_id}` 建立长连接。

### 3. 验证

```bash
curl http://localhost:8000/docs   # 查看 Swagger API 文档
```

***

## 配置说明

所有提示词统一在 [`prompt/config.yml`](prompt/config.yml) 管理，包括：

- `main_agent.system_prompt` — 主智能体角色与工作流
- `sub_agents.tavily` / `.db` / `.ragflow` — 三个子智能体的名称、描述、提示词

> 提示词修改后**无需重启服务**即可生效（重新加载模块除外）。

***

## API 文档

### POST `/api/task`

启动一个智能体任务。

**请求体**

```json
{
  "query": "帮我查询布洛芬的副作用，并生成一份 PDF 报告",
  "thread_id": "可选, 不传则自动生成"
}
```

**响应**

```json
{
  "status": "started",
  "thread_id": "ec9a485e-8cc9-41cc-bafc-5f5bd3d225e4"
}
```

### POST `/api/upload`

上传文件到指定会话。

**表单字段**

- `files`: 一个或多个文件
- `thread_id`: 关联会话 ID

**响应**

```json
{
  "status": "uploaded",
  "files": ["开篇.txt", "数据.xlsx"]
}
```

### GET `/api/files?path=...`

列出指定目录下的所有文件（带元数据）。

**响应**

```json
{
  "files": [
    {
      "name": "药品信息报告.pdf",
      "type": "file",
      "path": "/abs/path/to/药品信息报告.pdf",
      "size": 245678,
      "mtime": 1735689600
    }
  ]
}
```

### GET `/api/download?path=...`

下载指定文件（**仅限** **`output/`** **目录下**，已做越权校验）。

***

## WebSocket 协议

### 连接

```
ws://host:8000/ws/{thread_id}
```

### 服务端推送事件类型

前端根据 `event` 字段区分事件：

| `event`           | 含义        | `data` 字段                |
| ----------------- | --------- | ------------------------ |
| `tool_start`      | 工具开始执行    | `{tool_name, args}`      |
| `assistant_call`  | 正在委派子智能体  | `{assistant_name, args}` |
| `session_created` | 会话工作目录已创建 | `{path}`                 |
| `task_result`     | 任务最终结果    | `{result}`               |
| `error`           | 异常信息      | —                        |

**事件示例**（前端 `onmessage` 收到）：

```json
{
  "type": "monitor_event",
  "event": "assistant_call",
  "message": "正在调用助手: 数据库查询助手",
  "data": {
    "assistant_name": "数据库查询助手",
    "args": {"desc": "查询药品副作用"}
  },
  "timestamp": "2026-08-03T10:30:25.123456"
}
```

### 客户端心跳

前端可定时发送任意文本，服务端会回 `{"type": "pong", ...}` 防止连接超时。

***

## 工具与子智能体

### 主智能体直接工具

| 工具                  | 作用                               |
| ------------------- | -------------------------------- |
| `generate_markdown` | 生成 Markdown 文件到会话工作目录            |
| `convert_md_to_pdf` | 将 Markdown 转换为 PDF               |
| `read_file_content` | 读取 .md / .docx / .pdf / .xlsx 文件 |

### 三个子智能体

| 子智能体           | 工具                                                                  | 数据源        |
| -------------- | ------------------------------------------------------------------- | ---------- |
| **网络搜索助手**     | `internet_search`                                                   | Tavily API |
| **数据库查询助手**    | `select_tables` / `select_table_data` / `execute_custom_select_sql` | MySQL      |
| **RAGFlow 助手** | `search_assistant_list` / `chat_session_ask`                        | RAGFlow    |

### 主智能体工作流

1. 解析用户 query
2. **信息获取阶段**：
   - 通用知识 → 调用 `网络搜索助手`
   - 内部专有知识 → 调用 `RAGFlow 助手`
   - 业务数据 → 调用 `数据库查询助手`
3. **文件生成阶段**（如果用户要求）：
   - 调用 `generate_markdown` 生成 .md
   - （可选）调用 `convert_md_to_pdf` 转 .pdf
4. 回报用户

***

## 工作流程示例

**用户输入**：「请查询阿莫西林的销售数据，整理成 Markdown 报告」

```
1. POST /api/upload    → 上传"待分析的数据.xlsx"
2. POST /api/task      → {"query": "查询阿莫西林销售数据，整理成md报告"}
3. WS  /ws/{thread_id} → 建立长连接

实时事件流（前端会按顺序看到）：
  ├─ session_created      → output/session_xxx/
  ├─ tool_start           → 读取"待分析的数据.xlsx"
  ├─ assistant_call       → 调用"数据库查询助手"
  │   ├─ tool_start       → select_tables()
  │   ├─ tool_start       → execute_custom_select_sql("SELECT ...")
  │   └─ ...
  ├─ tool_start           → generate_markdown(content=..., filename=阿莫西林报告.md)
  └─ task_result          → "报告已成功生成"

4. GET  /api/files?path=...  → 列出生成的文件
5. GET  /api/download?path=... → 下载文件
```

***

## 常见问题

### Q1: `ModuleNotFoundError: No module named 'agent'`

**原因**：直接运行 `python api/server.py` 时，Python 只把 `api/` 加入 `sys.path`。

**解决**：

```bash
# 推荐：作为模块运行
python -m api.server
```

或在 `api/server.py` 顶部添加：

```python
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
```

### Q2: `ModuleNotFoundError: No module named 'yaml'`

环境里没装 PyYAML。执行：

```bash
pip install PyYAML
```

### Q3: IDE 和终端的 Python 不一致

- **症状**：终端能 import 的包，IDE 报找不到
- **原因**：IDE 用了别的解释器（如 base 环境的 Python 3.13）
- **解决**：在 IDE 右下角点击 Python 版本 → 选择 `/opt/anaconda3/envs/langgraph/bin/python`

### Q4: WebSocket 收不到消息

- 确认前端连的是 `ws://host:8000/ws/{thread_id}`，thread\_id 与 `/api/task` 返回的一致
- 确认服务端 `startup_event` 中 `manager.set_loop(loop)` 已执行
- 检查 `monitor.websocket_manager` 是否被正确绑定

### Q5: PDF 生成失败

- Windows：需安装 MS Office（依赖 `pywin32` + `win32com`）
- macOS/Linux：`convert_md_to_pdf` 当前实现依赖 Word COM，**仅 Windows 可用**，可改用 `xhtml2pdf` 或 `weasyprint`（项目 requirements 中已包含）

***

## 许可与说明

本项目为 **尚硅谷大模型技术之 DeepAgents** 课程案例代码，仅供学习参考。

主要技术栈：

- [LangChain](https://python.langchain.com/) 1.2.x
- [LangGraph](https://langchain-ai.github.io/langgraph/) 1.0.x
- [DeepAgents](https://github.com/langchain-ai/deepagents) 0.4.x
- [FastAPI](https://fastapi.tiangolo.com/) 0.129.x
- [Tavily](https://tavily.com/) / [RAGFlow](https://ragflow.io/) / [MySQL Connector](https://dev.mysql.com/doc/connector-python/en/)

