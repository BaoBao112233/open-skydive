# Jarvis One

Trợ lý AI cho Windows: điều khiển nhiều cửa sổ cùng lúc bằng nhiều con trỏ, dùng được gói Claude hoặc ChatGPT
bạn đã đăng ký, có pet trên màn hình chỉnh được giao diện.

[![Một agent quản lý và bốn agent điều khiển Chrome, Máy tính, Excel và Word cùng lúc](docs/demo/bon-agent.gif)](docs/demo/bon-agent.mp4)

Một agent quản lý chia việc cho bốn agent, mỗi agent một con trỏ và một ứng dụng. Cảnh quay thật với gói Claude,
không tua; phần chờ lúc đầu được cắt bớt, và mỗi thao tác được thêm 1 giây nghỉ cho dễ nhìn.
[Xem video nét hơn (MP4)](docs/demo/bon-agent.mp4). Tự quay lại: `.venv\Scripts\python.exe hub\demo\team.py --video demo.mp4`
(cần Chrome, Excel, Word và ffmpeg).

Gộp từ [open-skydive](https://github.com/BaoBao112233/open-skydive),
[Jarvis-AI](https://github.com/ducanh040102/Jarvis-AI) và
[femme-roomba-pet](https://github.com/ducanh040102/femme-roomba-pet). Xem [NOTICE.md](NOTICE.md).

## Cài đặt

Cần Windows 10/11 và Python 3.12 (hoặc [uv](https://docs.astral.sh/uv/)). Muốn dùng ứng dụng desktop thì thêm
Node.js và Rust.

```powershell
powershell -ExecutionPolicy Bypass -File setup.ps1 -App
```

Bỏ `-App` nếu chỉ cần pet, hub và MCP. Sau đó mở `start.cmd`.

## Nối AI

Xem nhà cung cấp nào đã sẵn sàng:

```powershell
.venv\Scripts\python.exe -m jarvis_hub providers
```

- **Gói đã đăng ký**: đăng nhập một lần bằng công cụ chính thức, `claude auth login` hoặc `codex login`. Hub gọi
  chính công cụ đó, không đọc hay chép token của bạn. Lượt dùng tính vào hạn mức của gói.
- **API key**: OpenAI, Gemini, DeepSeek, OpenRouter... Lưu bằng lệnh dưới; khóa được mã hóa theo tài khoản Windows.
- **Máy cục bộ**: Ollama, không cần khóa.

```powershell
.venv\Scripts\python.exe -m jarvis_hub keys set openai
```

## Nhiều con trỏ

Windows chỉ có một con trỏ thật. Jarvis để nguyên nó cho bạn, và điều khiển tối đa 8 cửa sổ ở nền, mỗi cửa sổ có một
con trỏ màu vẽ trên màn hình. Lệnh dưới chỉ chạy thử; thêm `--live` để làm thật.

```powershell
.venv\Scripts\python.exe -m jarvis_hub run "notepad.exe=gõ 'xin chào'" "=mở paint"
```

Mỗi việc đi theo đường rẻ nhất làm được:

1. Lệnh tức thì ("mở...", "bấm nút...", "điền ô... là..."), hiểu 8 ngôn ngữ, không gọi AI.
2. Macro: việc AI đã làm xong một lần thì lần sau chạy lại không cần AI.
3. AI, với danh sách nút và ô dạng chữ. Chỉ gửi ảnh khi ứng dụng gần như không lộ phần tử nào.

### Agent quản lý

Giao một mục tiêu cho cả đội; agent quản lý chia việc, theo dõi, rồi kiểm tra báo cáo:

```powershell
.venv\Scripts\python.exe -m jarvis_hub team "Tính 12 x 45 và ghi kết quả vào Excel" calculator excel --provider claudecode:sonnet --live
```

Bỏ `--live` để chạy thử. Việc hỏng được làm lại một lần; việc bạn đã từ chối thì không. Các agent chạy song song và
không chờ kết quả của nhau, nên quản lý tự tính trước giá trị mà agent khác cần. Model vẫn có thể sai: hãy xem lại kết quả.

### Số đo

Đo trên máy phát triển (12 luồng CPU), cửa sổ thử có 2 bước điền và lưu, gói Claude với Sonnet:

| | Thời gian | Token vào |
|---|---|---|
| Một việc qua AI, lần đầu | 5,3 đến 5,9 giây | khoảng 560 |
| Ba việc qua AI cùng lúc | 5,6 đến 5,9 giây (cộng dồn 16 đến 17 giây) | khoảng 560 mỗi việc |
| Lệnh tức thì hoặc macro | 0,11 đến 0,16 giây | 0 |

Việc lặp lại nhanh hơn khoảng 35 đến 50 lần so với hỏi AI. Đây không phải mức tăng cho mọi việc: việc mới vẫn phải chờ AI trả
lời. Chạy song song giúp phần chờ AI; với lệnh tức thì thì không nhanh hơn, vì Windows đọc giao diện lần lượt từng
cửa sổ.

Token là số hub gửi đi; công cụ của gói đăng ký có thể cộng thêm phần của riêng nó.

### An toàn

- Gửi, xóa, mua, thanh toán và các nút tương tự luôn hỏi bằng hộp Cho phép/Không. AI không tự trả lời được.
- Không đọc, không gõ ô mật khẩu.
- Phím Enter hoặc Delete do AI bấm cũng phải hỏi, trừ khi chỉ thêm chữ vào ô nhiều dòng.
- Bấm Esc hai lần để dừng tất cả con trỏ.
- Nội dung cửa sổ được gửi tới nhà cung cấp AI bạn chọn khi việc cần AI.

### Giới hạn

- Phím tắt tổ hợp (Ctrl+S...) không chạy ở nền; hãy bấm nút hoặc menu.
- Ứng dụng chạy quyền quản trị chỉ điều khiển được khi Jarvis cũng có quyền đó.
- Vùng tự vẽ (canvas) của một số ứng dụng bỏ qua cú bấm khi cửa sổ đang bị che.
- Vài ứng dụng tự nhảy lên trước khi được thao tác. Jarvis trả lại cửa sổ của bạn sau vài chục mili giây.
- Game và ứng dụng chống tự động hóa thường không nhận thao tác nền.

## Dùng từ Claude Code hoặc ứng dụng MCP khác

```powershell
claude mcp add jarvis -- "$PWD\.venv\Scripts\python.exe" -m jarvis_hub mcp
```

Có 6 công cụ: `windows`, `look`, `read` (đọc trọn trang kèm link), `run_parallel`, `stop`, `pet`.

## Pet

Ba skin có sẵn: Jarvis, Miu, Boo. Chuột phải vào pet, mở Cài đặt, mục Giao diện để đổi skin, kích thước, màu, độ mờ,
tên, hoặc nhập ảnh PNG/GIF/WebP của bạn. Chi tiết ở [pet/README.md](pet/README.md).

## Ngôn ngữ

Tiếng Việt, Anh, Nhật, Hàn, Trung, Pháp, Tây Ban Nha, Đức. Một số thông báo sâu bên trong ứng dụng vẫn là tiếng Việt,
và bản dịch chưa được người bản ngữ duyệt.

## Cấu trúc

| Thư mục | Nội dung |
|---|---|
| `app/` | Ứng dụng desktop (Tauri): trò chuyện, giọng nói, công cụ máy tính |
| `brain/` | Lõi open-skydive: ngôn ngữ lệnh, cổng an toàn, nhà cung cấp AI |
| `hub/` | Phần nối: gateway AI, nhiều con trỏ, macro, máy chủ MCP |
| `pet/` | Pet trên màn hình |
| `docs/CONTRACT.md` | Giao thức giữa các phần |

## Kiểm thử

```powershell
powershell -ExecutionPolicy Bypass -File setup.ps1 -Dev
cd hub; ..\.venv\Scripts\python.exe -m pytest
```

Test của `hub` mở bốn cửa sổ nhỏ rồi tự đóng. Thêm `-m "not desktop"` để bỏ phần đó.
