# 企业内部 IT 支持 AI Agent

## 项目概述
本项目实现了一个面向中小企业（SME）的内部 IT 支持 AI Agent，基于 RAG 和 LangGraph 工作流编排，提供知识问答、意图识别、工单生成和 Jira 集成能力。

## 技术栈
- 前端：React 18 + TypeScript 5.0 + Next.js 14 + Tailwind CSS 3
- 后端：Python 3.11 + FastAPI + LangGraph + LangChain
- 数据库：PostgreSQL + Qdrant（向量数据库）
- 大模型：OpenAI Responses API / DashScope
- 部署：Docker + Docker Compose

## 代码规范
- 后端：
  - 模块目录：`app/modules/`（router.py, service.py, model.py, schema.py）
  - Router：定义 API 路由，只做参数校验和调用 Service
  - Schema：Pydantic 模型，XxxRequest（入参）、XxxResponse（出参）
  - Model：SQLAlchemy 模型，与数据库表一一对应
  - 函数命名：snake_case（get_order_by_id）
  - 类命名：PascalCase（OrderService）

- 前端：
  - 组件：PascalCase（Chat.tsx）
  - 工具函数：小驼峰（formatDate.ts）
  - 常量：全大写下划线（MAX_RETRY_COUNT）

## 禁止事项
- 后端：
  - 不要在 Router 里写业务逻辑，所有业务必须下沉到 Service 层
  - 不要直接拼接 SQL，使用 SQLAlchemy 的参数绑定
  - 不要在循环中调用数据库查询，必须使用批量查询
  - 不要在代码中硬编码配置（URL、密码、密钥等），必须放在 .env 文件中
  - 不要忽略异常（catch 后空处理），必须记日志或向上抛出
  - 不要返回 Model 给前端，必须转换为 Schema

- 前端：
  - 不要使用 any 类型，必须有明确的 TypeScript 类型
  - 不要在未讨论的情况下引入新的 npm 依赖
  - 不要直接操作 DOM，使用 React 状态管理

## 关键文件
- `backend/app/main.py`：FastAPI 应用入口
- `backend/app/agent/workflow.py`：LangGraph 工作流定义
- `backend/app/agent/nodes.py`：工作流节点实现
- `backend/app/services/jira.py`：Jira API 集成
- `backend/app/services/vector_store.py`：Qdrant 向量存储
- `frontend/src/components/Chat.tsx`：聊天界面组件

## 工作模式
- 问「怎么工作的」→ 先摘要再展开
- 修改功能 → 先展示 diff 再执行
- 不确定 → 直接问我