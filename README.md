MemoPilot — Long-term Memory Personal Assistant

基于 AgentScope 的本地长期记忆个人助理

MemoPilot 是一个基于 AgentScope 和本地大语言模型构建的长期记忆 Agent 应用，支持自然语言交互、记忆检索、记忆提案、人工审批和版本历史管理。

项目采用 Local-First（本地优先）设计，通过 Ollama 在本地运行 Qwen3 模型，并使用 SQLite 持久化保存记忆数据。

---

项目演示

1. 智能对话

通过自然语言与 MemoPilot 交互，Agent 根据用户请求调用相应的记忆工具。

"智能对话" (screenshots/01-chat.png)

2. 长期记忆

查看已经通过人工审批并保存的长期记忆。

"长期记忆" (screenshots/02-memories.png)

3. 待确认提案

Agent 创建记忆提案后，由用户通过界面确认或拒绝，避免 Agent 直接修改正式记忆。

"待确认提案" (screenshots/03-proposals.png)

4. 版本历史

更新已有记忆时保留历史版本，方便查看记忆内容的变化。

"版本历史" (screenshots/04-versions.png)

---

核心功能

1. Agent 自然语言交互

- 基于 AgentScope 构建 Agent。
- 接入 Ollama 本地运行的 Qwen3:4B 模型。
- 支持通过工具调用完成记忆检索、记忆提案创建等操作。

2. 长期记忆管理

- 使用 SQLite 实现记忆持久化。
- 使用 FTS5 实现全文检索。
- 支持查询已有记忆和查看有效记忆列表。

3. 记忆提案与人工审批

设计独立的记忆提案机制：

- Agent 根据用户输入创建记忆提案。
- 支持新增记忆和关联已有记忆的更新场景。
- 用户通过 Streamlit 界面确认或拒绝提案。
- 只有经过用户确认的提案才会写入正式记忆库。

4. 记忆版本历史

- 更新已有记忆时保留旧版本。
- 记录记忆内容变更。
- 支持查看历史版本，降低信息直接覆盖造成的数据丢失风险。

5. 可视化管理界面

基于 Streamlit 构建 Web 交互界面，提供：

- 智能对话
- 长期记忆
- 待确认提案
- 版本历史

---

系统架构

flowchart TD
    A[用户] --> B[Streamlit Web UI]
    B --> C[AgentScope Agent]
    C --> D[Ollama]
    D --> E[Qwen3:4B]
    C --> F[记忆工具]
    F --> G[Memory Management]
    G --> H[(SQLite + FTS5)]
    B --> I[人工审批]
    I --> G
    G --> J[版本历史管理]
    J --> H

核心设计思路：

Agent 负责理解用户请求并调用工具；记忆管理模块负责数据操作；Streamlit 提供人工审批入口。LLM 不直接决定提案是否获得批准，最终审批由用户完成。

---

技术栈

技术| 应用
Python 3.12| 核心开发语言
AgentScope 2.0.12| Agent 构建与工具调用
Qwen3:4B| 本地大语言模型
Ollama| 本地模型运行环境
SQLite| 记忆持久化存储
FTS5| 全文检索
Streamlit 1.47.0| Web 交互界面
Tkinter| 桌面交互入口

---

项目结构

MemoPilot/
│
├── agent.py          # Agent 构建与工具调用
├── app.py            # Streamlit Web 应用
├── database.py       # SQLite 数据库结构与初始化
├── memory.py         # 记忆管理、检索与版本处理
├── main.py           # Tkinter 桌面应用入口
├── requirements.txt  # Python 依赖
├── README.md         # 项目说明文档
├── .gitignore        # Git 忽略规则
│
└── screenshots/
    ├── 01-chat.png
    ├── 02-memories.png
    ├── 03-proposals.png
    └── 04-versions.png

---

本地运行

1. 环境要求

- Python 3.12
- Ollama
- Qwen3:4B 模型

2. 获取项目

git clone https://github.com/abo1199/MemoPilot.git
cd MemoPilot

3. 安装 Python 依赖

pip install -r requirements.txt

4. 准备本地模型

ollama pull qwen3:4b

确保 Ollama 服务正常运行。

5. 初始化数据库

在项目根目录执行：

python -c "from database import init_db; init_db(); print('数据库初始化成功')"

6. 启动应用

streamlit run app.py

浏览器访问：

http://localhost:8501

---

核心业务流程

记忆新增流程

1. 用户通过自然语言提出记忆需求。
2. Agent 理解请求并调用记忆提案工具。
3. 系统创建待确认提案。
4. 用户在 Streamlit 界面审批。
5. 审批通过后，记忆写入 SQLite。

记忆更新流程

1. 用户提出新的信息。
2. Agent 检索已有记忆。
3. 根据新旧信息创建关联更新提案。
4. 用户人工确认。
5. 系统更新正式记忆并保留旧版本。
6. 用户可以在版本历史页面查看变更。

---

当前版本说明

当前版本：V1.0

目前已经完成本地 Agent 应用的核心记忆管理闭环，并实际验证了记忆新增、提案审批、记忆更新和历史版本查看等流程。

当前版本仍有一些改进空间：

- 记忆检索主要使用 SQLite FTS5，尚未接入向量数据库。
- 记忆冲突判断结合模型判断与部分规则处理，仍可能出现误判。
- 当前 Streamlit 界面展示聊天记录，但 Agent 调用尚未实现完整的多轮上下文传递。
- 当前版本面向本地单用户使用，尚未部署为公网服务。

---

Future Roadmap

后续计划围绕长期记忆能力继续迭代：

- 引入 Embedding 和向量数据库。
- 实现关键词检索与语义检索相结合的混合检索。
- 优化重复记忆识别与冲突判断。
- 完善多轮对话上下文管理。
- 探索多用户支持及应用部署。

---

项目目标

MemoPilot 不只是一个简单的聊天界面，而是一次围绕 Agent 工具调用、长期记忆管理、人工审批和数据版本追踪的完整工程实践。

项目将持续探索如何让 Agent 在长期交互中更可靠地管理信息，并为后续扩展语义检索与更复杂的记忆管理能力打下基础。
