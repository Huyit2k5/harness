# harness

Một coding agent harness tự xây bằng [Claude Agent SDK](https://code.claude.com/docs/en/agent-sdk) (Python), có hai cách dùng:

- **CLI** (`harness/cli.py`) — chạy một prompt một lần từ terminal.
- **Web app** (`backend/` + `frontend/`) — giao diện chat trên trình duyệt, hỗ trợ nhiều phiên làm việc song song, theo dõi token/chi phí, và quản lý cấu hình qua UI.

Cả hai đều dùng chung logic trong package `harness/` (options, hooks, subagents, MCP, database).

---

## Cài đặt

### 1. Python backend

```bash
python -m venv .venv
.venv\Scripts\activate     # Windows
pip install -r requirements.txt
```

**Xác thực Claude — không cần API key:** harness được cấu hình để tự tìm và dùng **Claude Code CLI** đã cài trên máy (`~/.local/bin/claude.exe` trên Windows, hoặc `claude` trong PATH). Nếu bạn đã đăng nhập Claude Code CLI (`claude login` / dùng subscription Claude), harness sẽ tái sử dụng phiên đăng nhập đó — không cần đặt `ANTHROPIC_API_KEY`.

Nếu muốn dùng API key trực tiếp thay vì CLI, tạo file `.env`:
```bash
ANTHROPIC_API_KEY=sk-ant-...
```

MCP server mẫu (`filesystem`) chạy qua `npx`, cần Node.js cài sẵn trên máy.

### 2. Frontend (chỉ cần cho web app)

```bash
cd frontend
npm install
```

---

## Chạy thử

### CLI — một lệnh, một lần chạy

```bash
python -m harness.cli "Tìm và sửa lỗi trong app.py"
python -m harness.cli "List files in this directory" --permission-mode default
```

### Web app — chat nhiều phiên trên trình duyệt

Mở 2 terminal:

```bash
# Terminal 1 — Backend (FastAPI + WebSocket), mặc định cổng 8000
.venv\Scripts\activate
python -m uvicorn backend.main:app --host 0.0.0.0 --port 8000 --reload
```

```bash
# Terminal 2 — Frontend (Next.js), mặc định cổng 3000
cd frontend
npm run dev
```

Sau đó mở **http://localhost:3000**.

---

## Tính năng lõi (`harness/`)

- **Hooks** (`harness/hooks.py`): chặn lệnh Bash nguy hiểm (`rm -rf`, `git push --force`, ...) và chặn ghi vào file nhạy cảm (`.env`, `.git/`); log mọi tool call. Bật/tắt từng hook qua trang `/settings` trên web app.
- **Subagents** (`harness/agents.py`): `explorer` (read-only), `coder` (đọc/ghi/chạy lệnh), `reviewer` (read-only review).
- **MCP** (`harness/mcp.py`): kết nối MCP server `filesystem` mẫu, dễ thêm server khác.
- **Giới hạn an toàn**: `max_turns`, `max_budget_usd`, giới hạn độ sâu/số lượng subagent qua biến môi trường.
- **Database** (`harness/db.py`): SQLite tại `data/harness.db`, lưu session và toàn bộ event lịch sử chat lâu dài.

---

## Tính năng web app

Giao diện web (http://localhost:3000) hỗ trợ quản lý **nhiều phiên chat song song**, mỗi phiên là một `ClaudeSDKClient` riêng với thư mục làm việc (`cwd`), model, permission mode và ngân sách riêng.

### Quản lý phiên (Sidebar)

- Tạo phiên mới: chọn `cwd`, `model` (Sonnet/Opus/Haiku), `permission mode`, và **ngân sách USD**.
- Danh sách phiên hiển thị cả phiên đang hoạt động lẫn phiên đã đóng (đọc từ database) — có thể mở lại để xem lịch sử ngay cả sau khi restart backend.
- Nút **↺ Reset**: xoá sạch lịch sử hội thoại của phiên (agent quên hết ngữ cảnh) nhưng **giữ nguyên session ID**.
- Nút **✕ Đóng**: ngắt kết nối client và đánh dấu phiên đã đóng trong database (không xoá lịch sử).

### Trong khung chat (Header)

- **Theo dõi token**: hiển thị `Tokens: {input+output} / context {context_window}` — cộng dồn theo từng lượt trả lời, đọc trực tiếp từ `model_usage` trong `ResultMessage` của SDK.
- **Theo dõi ngân sách**: hiển thị `Budget: $đã dùng / $giới hạn` kèm thanh tiến trình (xanh → đỏ khi gần/hết hạn mức). Khi vượt ngân sách, có banner cảnh báo đỏ.
- **Đổi cấu hình giữa chừng**: 2 dropdown đổi `model` và `permission mode` ngay trong lúc đang chat, áp dụng ngay lập tức (không cần tạo phiên mới) qua `client.set_model()` / `client.set_permission_mode()` của SDK.
- **Interrupt**: dừng phản hồi đang stream giữa chừng.

### Trang cấu hình (`/settings`)

Bật/tắt từng **hook**, **subagent**, **MCP server** — áp dụng cho các phiên tạo mới sau đó (lưu tại `harness/data/config.json`).

---

## Kiến trúc

```
Trình duyệt (Next.js, :3000)
   │  WebSocket /ws/{session_id}  +  REST /sessions, /config
   ▼
Backend (FastAPI, :8000)
   │  ClaudeSDKClient (mỗi session một client riêng)
   ▼
Claude Code CLI  (hoặc API key nếu cấu hình)
   │
   ▼
SQLite (data/harness.db) — lưu session + lịch sử event lâu dài
```

## Cấu trúc thư mục

```
harness/            # logic dùng chung: options, hooks, agents, mcp, config, db
backend/            # FastAPI app: session_manager, events, main (REST + WebSocket)
frontend/           # Next.js app: chat UI, sidebar quản lý phiên, trang settings
data/               # harness.db (SQLite) + config.json — tạo tự động khi chạy
```

## API chính (backend)

| Method | Endpoint | Mô tả |
|---|---|---|
| GET | `/sessions` | Liệt kê phiên đang chạy + phiên đã đóng (từ DB) |
| POST | `/sessions` | Tạo phiên mới (`cwd`, `model`, `permission_mode`, `max_budget_usd`) |
| PATCH | `/sessions/{id}` | Đổi `model`/`permission_mode` giữa chừng |
| POST | `/sessions/{id}/reset` | Xoá lịch sử, giữ nguyên session ID |
| DELETE | `/sessions/{id}` | Đóng phiên |
| GET | `/sessions/{id}/history` | Lấy lịch sử chat từ database |
| GET/POST | `/config`, `/config/{category}/{name}/toggle` | Đọc/bật-tắt hooks, agents, MCP |
| WS | `/ws/{session_id}` | Kênh chat realtime (prompt, interrupt, stream events) |
