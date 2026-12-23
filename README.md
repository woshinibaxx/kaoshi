# DeepSeek 聊天页面（vibe coding 全栈项目）

一套 DeepSeek 风格的 AI 聊天页面：React + FastAPI + MySQL，SSE 流式输出、深度思考、联网搜索、会话管理、模型切换，Docker Compose 一键部署。

## 功能一览

| 功能 | 实现 |
| --- | --- |
| 登录 / 注册 | JWT（HS256）+ PBKDF2-SHA256 密码散列 |
| SSE 流式对话 | 后端 `StreamingResponse`，前端 fetch + ReadableStream 解析 |
| 会话管理 | 列表 / 新建 / 重命名 / 删除（按用户隔离） |
| 深度思考 | `reasoning_content` 增量推送，前端折叠面板实时展示 |
| 联网搜索 | 360 搜索 → Bing → DuckDuckGo 多级回退，结果注入 prompt 并展示来源 |
| Markdown 流式渲染 | react-markdown + remark-gfm，代码块高亮样式与一键复制 |
| 模型切换 | `DeepSeek-V4-Flash` / `DeepSeek-V4-Pro` |

## 技术栈

- 前端：React 18 + TypeScript + Vite + react-markdown
- 后端：FastAPI + SQLAlchemy 2 + Uvicorn + httpx
- 数据库：MySQL 8.0
- 部署：Docker / Docker Compose（Nginx + Uvicorn + MySQL）

## 目录结构

```
deepseek-chat/
├─ backend/          FastAPI 服务（app/routers、app/services、scripts/smoke_test.py）
├─ frontend/         React + Vite 前端（src/api、src/components、src/pages）
├─ docs/             spec.md（规格设计）、plan.md（计划与里程碑）
├─ docker-compose.yml
└─ .env.example
```

## 快速开始（本地开发）

### 1. 数据库

```sql
CREATE DATABASE deepseek_chat_dev CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;
```

### 2. 后端

```bash
cd backend
python -m venv .venv
.venv\Scripts\activate          # macOS/Linux: source .venv/bin/activate
pip install -r requirements.txt
copy .env.example .env           # 填 DATABASE_URL / DEEPSEEK_API_KEY
uvicorn app.main:app --reload --port 8000
```

- 接口文档：http://127.0.0.1:8000/docs
- 冒烟测试：`python scripts/smoke_test.py http://127.0.0.1:8000`
- **未配置 `DEEPSEEK_API_KEY` 时自动进入模拟流模式**，UI 与 SSE 全流程仍可验证。

### 3. 前端

```bash
cd frontend
npm install
npm run dev        # http://127.0.0.1:5173，/api 已代理到 8000
```

## 一键容器部署

```bash
copy .env.example .env    # 填 DEEPSEEK_API_KEY（可留空走模拟流）
docker compose up -d --build
docker compose ps
```

- 前端：http://localhost:8080
- 后端：http://localhost:8000/api/health
- 停止 / 清理：`docker compose down` / `docker compose down -v`

三个容器：`ds-frontend`（Nginx 静态资源 + /api 反代）、`ds-backend`（Uvicorn）、`ds-mysql`（MySQL 8，数据卷持久化）。Nginx 侧已关闭 `proxy_buffering` 并把超时拉到 600s，保证 SSE 逐字输出。

## API

| 方法 | 路径 | 说明 |
| --- | --- | --- |
| POST | `/api/auth/register` | 注册并签发 token |
| POST | `/api/auth/login` | 登录 |
| GET | `/api/auth/me` | 当前用户 |
| GET | `/api/models` | 可选模型 |
| GET | `/api/conversations` | 会话列表 |
| POST | `/api/conversations` | 新建会话 |
| PATCH | `/api/conversations/{id}` | 重命名 |
| DELETE | `/api/conversations/{id}` | 删除 |
| GET | `/api/conversations/{id}/messages` | 历史消息 |
| POST | `/api/chat/stream` | SSE 流式对话 |

SSE 事件：`meta` / `reasoning` / `delta` / `search` / `done` / `error`。

## Gitflow

| 分支 | 说明 |
| --- | --- |
| `main` | 生产分支，禁止直接提交/推送/删除，只接受 PR 合并 |
| `dev` | 集成分支，所有 feature 合并到这里 |
| `feature/*` | 每个 task 从 `dev` 拉出，完成后 `--no-ff` 合回 `dev` |

详见 `docs/plan.md`。

## 提交材料对照

| 评分项 | 对应材料 |
| --- | --- |
| 规格设计 / 计划文档 | `docs/spec.md`、`docs/plan.md` |
| gitflow | `git log --graph --all --decorate --oneline` 截图 |
| PR 合并 | dev → main 的 Pull Request 截图 |
| 分支保护 | GitHub Settings → Branches 规则截图（main：禁止直推、禁删、必须 PR） |
| Docker | `docker compose ps` / 容器日志截图 |
| Dockerfile | `backend/Dockerfile`、`frontend/Dockerfile` |
| 编排 | `docker-compose.yml`（frontend / backend / db） |
