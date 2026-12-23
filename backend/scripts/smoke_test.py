"""后端冒烟测试：注册 → 登录 → 会话 CRUD → SSE 流式对话。用法：
    python scripts/smoke_test.py [base_url]
"""
import json
import sys
import uuid

import httpx

BASE = sys.argv[1] if len(sys.argv) > 1 else "http://127.0.0.1:8010"
ok = 0
fail = 0


def check(name: str, cond: bool, extra: str = ""):
    global ok, fail
    if cond:
        ok += 1
        print(f"[PASS] {name} {extra}")
    else:
        fail += 1
        print(f"[FAIL] {name} {extra}")


def main():
    username = "u" + uuid.uuid4().hex[:8]
    with httpx.Client(base_url=BASE, timeout=120) as c:
        r = c.post("/api/auth/register", json={"username": username, "password": "123456"})
        check("注册", r.status_code == 201, r.text[:120])
        token = r.json()["access_token"]
        h = {"Authorization": f"Bearer {token}"}

        r = c.post("/api/auth/login", json={"username": username, "password": "123456"})
        check("登录", r.status_code == 200)
        r = c.post("/api/auth/login", json={"username": username, "password": "bad-pass"})
        check("错误密码被拒", r.status_code == 401)
        r = c.get("/api/auth/me", headers=h)
        check("获取当前用户", r.status_code == 200 and r.json()["username"] == username)
        r = c.get("/api/conversations")
        check("未登录被拦截", r.status_code == 401)

        r = c.post("/api/conversations", json={"title": "冒烟测试会话"}, headers=h)
        check("新建会话", r.status_code == 201)
        cid = r.json()["id"]

        r = c.patch(f"/api/conversations/{cid}", json={"title": "重命名后的标题"}, headers=h)
        check("重命名会话", r.status_code == 200 and r.json()["title"] == "重命名后的标题")

        # SSE
        events = {"meta": 0, "delta": 0, "reasoning": 0, "search": 0, "done": 0, "error": 0}
        with c.stream(
            "POST",
            "/api/chat/stream",
            headers={**h, "Content-Type": "application/json"},
            json={
                "conversation_id": cid,
                "content": "用表格对比 React 和 Vue",
                "model": "v4-pro",
                "thinking": True,
                "web_search": True,
            },
        ) as resp:
            buf = ""
            current = None
            for chunk in resp.iter_text():
                buf += chunk
                while "\n\n" in buf:
                    block, buf = buf.split("\n\n", 1)
                    for line in block.splitlines():
                        if line.startswith("event:"):
                            current = line[6:].strip()
                            events[current] = events.get(current, 0) + 1
                        elif line.startswith("data:") and current == "delta":
                            json.loads(line[5:])

        check("SSE meta 事件", events["meta"] == 1)
        check("SSE delta 事件", events["delta"] > 5, f"({events['delta']} 个增量)")
        check("SSE reasoning 事件", events["reasoning"] > 0, f"({events['reasoning']} 个增量)")
        check("SSE search 事件", events["search"] == 1)
        check("SSE done 事件", events["done"] == 1)
        check("无 error 事件", events["error"] == 0)

        r = c.get(f"/api/conversations/{cid}/messages", headers=h)
        msgs = r.json()
        check(
            "消息落库",
            len(msgs) == 2 and msgs[0]["role"] == "user" and msgs[1]["role"] == "assistant",
            f"({len(msgs)} 条)",
        )

        r = c.delete(f"/api/conversations/{cid}", headers=h)
        check("删除会话", r.status_code == 204)
        r = c.get("/api/conversations", headers=h)
        check("删除后列表为空", r.json() == [])

    print(f"\n结果：{ok} 通过 / {fail} 失败")
    return 0 if fail == 0 else 1


if __name__ == "__main__":
    raise SystemExit(main())
