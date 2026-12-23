# DeepSeek 聊天页面 —— 规格设计文档（Spec）

## 1. 项目目标
使用 vibe coding 方式开发一套 DeepSeek 风格的聊天页面，前后端分离，容器化部署。

## 2. 技术栈
| 层 | 技术 |
| --- | --- |
| 前端 | React 18 + TypeScript + Vite + react-markdown + remark-gfm |
| 后端 | FastAPI + SQLAlchemy 2 + Uvicorn（SSE 流式） |
| 数据库 | MySQL 8.0 |
| 鉴权 | JWT（HS256）+ PBKDF2-SHA256 密码散列 |
| 部署 | Docker / Docker Compose（前端 Nginx + 后端 Uvicorn + MySQL） |

## 3. 功能需求
### 3.1 用户登录 / 注册
- `POST /api/auth/register` 用户名 + 密码注册，返回 JWT。
- `POST /api/auth/login` 登录，返回 JWT。
- 密码使用 PBKDF2-SHA256 + 随机盐散列存储，不落明文。
- 前端 token 存 localStorage，路由守卫拦截未登录访问。

### 3.2 SSE 流式对话
- `POST /api/chat/stream`，`Content-Type: text/event-stream`。
- 事件类型：
  - `meta`：`{conversation_id, title}`（新会话时返回服务端创建的会话）
  - `reasoning`：深度思考的思维链增量
  - `delta`：正文增量
  - `search`：联网搜索命中的来源列表
  - `done`：`{message_id, tokens}`
  - `error`：`{message}`
- 后端边收边推，前端用 fetch + ReadableStream 手工解析（不用 EventSource，因为需要 POST + Header）。

### 3.3 会话管理
- `GET /api/conversations` 列表（按更新时间倒序）
- `POST /api/conversations` 新建
- `PATCH /api/conversations/{id}` 重命名
- `DELETE /api/conversations/{id}` 删除（级联删除消息）
- 所有接口按 `user_id` 做数据隔离，越权返回 404。

### 3.4 深度思考
- 开关打开时：请求 DeepSeek `deepseek-reasoner`，解析 `delta.reasoning_content` 走 `reasoning` 事件，正文走 `delta` 事件。
- 前端思维链折叠面板，可展开/收起，实时滚动。

### 3.5 联网搜索
- 开关打开时：后端先调用搜索服务抓取前 N 条结果（标题 + 链接 + 摘要），以 `search` 事件推给前端展示来源卡片，并把结果拼进 system prompt 作为参考资料。
- 搜索服务支持多 Provider 回退：DuckDuckGo HTML → Bing → 关闭（降级为直答）。

### 3.6 Markdown 流式渲染
- 增量文本拼接后由 react-markdown 渲染，GFM 表格/代码块/列表均支持，代码块带语言标签与复制按钮。
- 流式输出时末尾显示光标，结束后自动移除。

### 3.7 模型切换
- 下拉框可选 `DeepSeek-V4-Flash` 与 `DeepSeek-V4-Pro`。
- 后端维护模型映射表（模型名 → 上游模型 / 是否支持思考），前端只传逻辑名。

## 4. 数据模型
```
users(id PK, username UNIQUE, password_hash, created_at)
conversations(id PK, user_id FK, title, created_at, updated_at)
messages(id PK, conversation_id FK, role, content, reasoning, model, created_at)
```

## 5. 接口一览
| 方法 | 路径 | 说明 |
| --- | --- | --- |
| POST | /api/auth/register | 注册 |
| POST | /api/auth/login | 登录 |
| GET | /api/auth/me | 当前用户 |
| GET | /api/models | 可选模型列表 |
| GET | /api/conversations | 会话列表 |
| POST | /api/conversations | 新建会话 |
| PATCH | /api/conversations/{id} | 重命名 |
| DELETE | /api/conversations/{id} | 删除 |
| GET | /api/conversations/{id}/messages | 历史消息 |
| POST | /api/chat/stream | SSE 流式对话 |

## 6. 目录结构
```
deepseek-chat/
├─ backend/            FastAPI 服务
│  ├─ app/
│  │  ├─ main.py       入口 & 路由挂载
│  │  ├─ config.py     配置（env）
│  │  ├─ database.py   引擎 / Session
│  │  ├─ models.py     ORM
│  │  ├─ schemas.py    Pydantic
│  │  ├─ security.py   JWT + 密码
│  │  ├─ deps.py       依赖注入
│  │  ├─ routers/      auth / conversations / chat / models
│  │  └─ services/     deepseek.py / search.py
│  ├─ requirements.txt
│  └─ Dockerfile
├─ frontend/           React + Vite
│  ├─ src/
│  │  ├─ api/          请求封装 + SSE 解析
│  │  ├─ components/   Sidebar / MessageList / Composer / Markdown
│  │  ├─ pages/        Login / Chat
│  │  └─ store/        auth
│  ├─ Dockerfile
│  └─ nginx.conf
├─ docker-compose.yml
└─ docs/               spec.md / plan.md
```
