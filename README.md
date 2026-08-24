# harness

Một coding agent harness tự xây bằng [Claude Agent SDK](https://code.claude.com/docs/en/agent-sdk) (Python).

## Cài đặt

```bash
python -m venv .venv
.venv\Scripts\activate     # Windows
pip install -r requirements.txt
cp .env.example .env       # rồi điền ANTHROPIC_API_KEY
```

MCP server mẫu (`filesystem`) chạy qua `npx`, cần Node.js cài sẵn trên máy.

## Chạy thử

```bash
python -m harness.cli "Tìm và sửa lỗi trong app.py"
python -m harness.cli "List files in this directory" --permission-mode default
```

## Tính năng

- **Hooks** (`harness/hooks.py`): chặn lệnh Bash nguy hiểm (`rm -rf`, `git push --force`, ...) và chặn ghi vào file nhạy cảm (`.env`, `.git/`); log mọi tool call.
- **Subagents** (`harness/agents.py`): `explorer` (read-only), `coder` (đọc/ghi/chạy lệnh), `reviewer` (read-only review).
- **MCP** (`harness/mcp.py`): kết nối MCP server `filesystem` mẫu, dễ thêm server khác.
- **Giới hạn an toàn**: `max_turns`, `max_budget_usd`, giới hạn độ sâu/số lượng subagent qua biến môi trường.
