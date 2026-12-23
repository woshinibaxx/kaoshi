# DeepSeek 聊天页面 —— 开发计划（Plan）

## 0. Gitflow 约定
| 分支 | 用途 | 规则 |
| --- | --- | --- |
| `main` | 生产分支 | **只接受 dev 的 PR 合并**，禁止直接 commit / push，禁止删除 |
| `dev` | 集成分支 | 所有 feature 合并目标 |
| `feature/*` | 特性分支 | 一律从 `dev` 拉出，开发完成后 `--no-ff` 合回 `dev` |
| `hotfix/*` | 紧急修复 | 从 `main` 拉出，修完同时合回 `main` 与 `dev` |

Agent 执行约束：
1. 开始任何 task 前先 `git checkout dev && git pull`，再 `git checkout -b feature/xxx`。
2. 严禁在 `main` / `dev` 上直接改代码。
3. 每个 feature 结束必须 `git checkout dev && git merge --no-ff feature/xxx`。
4. 推送 `dev` 后通过 PR 合并到 `main`；`main` 由远程保护规则（禁删、禁直推、必须 PR）兜底。

## 1. 任务拆解
| # | 任务 | 分支 | 产出 |
| --- | --- | --- | --- |
| T0 | 规格 + 计划文档 | `dev` 初始化 | docs/spec.md, docs/plan.md |
| T1 | 后端骨架 + 用户注册登录（JWT） | `feature/backend-auth` | FastAPI 工程、models、auth 路由 |
| T2 | 会话 CRUD + 消息历史 | `feature/conversation-crud` | conversations 路由 |
| T3 | SSE 流式对话（DeepSeek 对接、深度思考、联网搜索、模型映射） | `feature/sse-chat` | chat 路由、services |
| T4 | 前端工程 + 登录页 + 聊天页 + Markdown 流式渲染 | `feature/frontend-ui` | React 应用 |
| T5 | Docker 容器化 + compose 编排 | `feature/docker-deploy` | 两个 Dockerfile、compose、nginx.conf |

## 2. 里程碑
1. **M1 后端可跑通**：注册/登录/会话 CRUD 用 curl 验证通过。
2. **M2 流式对话打通**：SSE 返回 reasoning + delta，历史消息落库。
3. **M3 前端联调**：登录 → 新建会话 → 流式问答 → Markdown 渲染 → 重命名/删除。
4. **M4 容器化**：`docker compose up -d` 三容器健康，前端 8080 可访问。
5. **M5 交付**：dev 推送远程 + PR 合并 main，输出 git graph / PR / 分支保护截图。

## 3. 验收清单
- [ ] 注册、登录、未登录拦截
- [ ] SSE 逐字输出，断流不报错
- [ ] 深度思考思维链增量展示
- [ ] 联网搜索来源展示且被引用
- [ ] Markdown 表格 / 代码块 / 列表流式渲染
- [ ] 会话列表、新建、重命名、删除
- [ ] Flash / V4-Pro 切换生效
- [ ] docker compose 三容器编排成功
