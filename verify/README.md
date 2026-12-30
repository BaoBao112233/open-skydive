# Kiểm chứng bằng Lean 4

Các định lý trong `Jarvis/` được Lean kiểm tra từng bước, không dùng `sorry` hay tiên đề tự đặt.

| Tệp | Mã thật | Điều đã chứng minh |
|---|---|---|
| `Stream` | `hub/jarvis_hub/toolproto.py` | Chia mẩu kiểu nào cũng ra một kết quả; không mất chữ; thẻ công cụ không lộ ra màn hình |
| `Images` | `hub/jarvis_hub/gateway.py` | Còn tối đa `k` tin nhắn có ảnh; chưa quá `k` thì không ảnh nào bị bỏ |
| `Attach` | `app/desktop/src/attach.ts` | Mọi chuỗi thao tác đều không vượt giới hạn; tệp đọc muộn không rơi sang cuộc trò chuyện khác |
| `Text` | `attach.ts`, `main.rs` | Cắt chữ không làm vỡ ký tự; chữ giao diện cho qua thì Rust không từ chối |
| `Sheet` | `attach.ts` | Mọi tên cột Excel đọc đúng |
| `Keys` | `hub/jarvis_hub/macros.py` | Trùng khóa (trước khi băm) thì đúng là cùng một việc |
| `Locks` | `hub/jarvis_hub/lanes.py` | Lấy khóa đúng thứ tự thì không có vòng chờ, với bao nhiêu làn cũng vậy |
| `Retry` | `chat.rs`, `manager.py` | Không in lặp chữ khi thử lại; việc đã xong hoặc bị từ chối không chạy lại |

Lean chứng minh **mô hình**, không đọc trực tiếp mã Python, Rust hay TypeScript. `check.py` nối hai bên:
nó chạy mã thật và mô hình trên mọi tổ hợp nhỏ rồi so từng kết quả. `Locks`, `Keys` và phần `chat.rs` của
`Retry` không nằm trong phép so này; chúng dựa vào đọc mã và test thường. Giao diện, Windows, mạng và câu
trả lời của AI nằm ngoài phạm vi.

```
cd verify
lake build
python check.py
```
