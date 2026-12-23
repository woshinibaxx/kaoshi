# Gitflow 规范与执行记录

## 1. 分支模型

| 分支 | 来源 | 合并去向 | 保护规则 |
| --- | --- | --- | --- |
| `main` | — | — | 禁止直接 push / commit，禁止删除，只允许 PR 合并 |
| `dev` | `main` | PR → `main` | 只接受 feature / hotfix 的 `--no-ff` 合并 |
| `feature/*` | `dev` | `dev`（`--no-ff`） | 一个 task 一个分支，命名 `feature/<模块>` |
| `hotfix/*` | `main` | `main` + `dev` | 线上紧急修复 |

## 2. Agent 执行约束（写入 Agent 规则）

1. 接到 task 先 `git checkout dev` 并 `git pull`，禁止在 `main` / `dev` 直接改代码。
2. `git checkout -b feature/<task> dev` 后开发，提交粒度按模块拆。
3. 自测通过后 `git checkout dev && git merge --no-ff feature/<task>`。
4. `dev` 推送到远程后，通过 Pull Request 合并到 `main`，禁止本地直接 `git merge` 到 `main` 再 push。
5. `main` 的远程保护由平台规则兜底：禁删、禁直推、必须 PR + Review。

## 3. 本项目实际执行记录

```
main   ●── chore: 初始化仓库（docs/spec.md、docs/plan.md）
        │
dev     └─●────●────●────●────●────●  （5 次 --no-ff 合并）
           \  /     /     /     /   /
            feature/backend-scaffold   后端骨架、配置、ORM、JWT 工具
            feature/backend-auth       注册 / 登录 / me
            feature/conversation-crud  会话列表、新建、重命名、删除
            feature/sse-chat           SSE 流式 + 深度思考 + 联网搜索 + 模型映射
            feature/frontend-ui        React 聊天界面
            feature/docker-deploy      Dockerfile ×2 + compose + Nginx
```

## 4. 远程仓库配置（GitHub）

1. 新建仓库后 `git remote add origin <url>`，推送 `main` 与 `dev`。
2. Settings → Branches → Add branch protection rule：
   - Branch name pattern：`main`
   - ✅ Require a pull request before merging
   - ✅ Do not allow bypassing the above settings
   - ✅ Restrict deletions
3. Settings → General → Pull Requests：勾选 *Allow merge commits*，保证 `--no-ff` 合并历史。
4. 交付：dev → main 的 PR 页面截图 + 分支保护规则截图 + `git log --graph` 截图。
