# Hợp đồng giữa các thành phần

| Thư mục | Vai trò | Nguồn |
|---|---|---|
| `app/desktop` | Jarvis Desktop (Tauri, Rust, TypeScript): chat, giọng nói, công cụ Windows | Jarvis-AI |
| `brain/` | Lớp model và cổng an toàn (Python, gói `openskydive`) | open-skydive |
| `pet/` | Pet trên màn hình (Python, Tkinter) | femme-roomba-pet, chỉ mã nguồn |
| `hub/` | Phần nối: gateway AI, nhiều con trỏ, macro, đa ngôn ngữ (gói `jarvis_hub`) | mới |

Thư mục dữ liệu chung: `%LOCALAPPDATA%\JarvisOne\` (biến `JARVIS_ONE_HOME` thay thế, dùng khi test).

## Hub HTTP

- Mặc định `http://127.0.0.1:8799`, chỉ loopback.
- Khi chạy, hub ghi `hub.json`: `{"url": "http://127.0.0.1:8799", "token": "<ngẫu nhiên>", "pid": 123}`.
- Mọi request cần `Authorization: Bearer <token>`, trừ `GET /health` (chỉ trả `{"ok": true}`).
- `GET /v1/models`, `POST /v1/chat/completions`: chuẩn OpenAI, có `stream`, `tools`.
  Tên model là `vendor:model` của brain, ví dụ `chatgpt:`, `claudecode:sonnet`, `openai:<model>`, `ollama:<model>`.
- `GET /providers`: `[{"id","label","kind":"plan|api|local","ready":bool,"hint":str}]`.
- Chạy: `.venv\Scripts\python.exe -m jarvis_hub serve`. MCP stdio: `... -m jarvis_hub mcp`.

## Pet

- Pet mở TCP trên `127.0.0.1` cổng ngẫu nhiên và ghi `pet.json`: `{"port": 1234, "token": "..."}`; xóa khi thoát.
- Mỗi kết nối: một dòng JSON gửi `{"token","op",...}`, một dòng JSON nhận `{"ok":true,...}` hoặc `{"ok":false,"error":str}`. Dòng tối đa 64 KB.

| op | Tham số | Ý nghĩa |
|---|---|---|
| `ping` | | kiểm tra |
| `state` | `value`: `idle`, `listening`, `thinking`, `working`, `done`, `error` | trạng thái trợ lý |
| `say` | `text` (tối đa 500 ký tự) | bong bóng thoại |
| `skins` | | `{"skins":[{"id","name"}],"active":id}` |
| `set_skin` | `id` | đổi skin |
| `appearance` | tùy chọn `height`, `hue` (0..359), `saturation` (0..200), `opacity` (20..100), `name` | sửa giao diện; trả giá trị hiện tại |
| `language` | `value` | đổi ngôn ngữ giao diện và thoại |
| `quit` | | thoát |

## Ngôn ngữ

Mã: `vi`, `en`, `ja`, `ko`, `zh`, `fr`, `es`, `de`. Thiếu bản dịch thì dùng `en`.
