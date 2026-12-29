# Jarvis Pet

Pet trên màn hình Windows cho Jarvis One (Python, Tkinter, Pillow). Mã gốc theo giấy phép MIT (xem `LICENSE`);
toàn bộ hình vẽ mặc định và lời thoại trong thư mục này là bản gốc mới của dự án.

## Chạy

```bat
..\.venv\Scripts\python.exe taskbar_roomba.py
..\.venv\Scripts\python.exe taskbar_roomba.py --smoke 3   :: chạy thử 3 giây, không tray, không âm thanh
```

Chuột phải vào pet hoặc icon khay để mở menu. Phím tắt: `Ctrl+Alt+R` (xuyên chuột), `Ctrl+Alt+H` (ẩn/hiện),
`Ctrl+Alt+P` (tạm dừng), `Ctrl+Alt+D` (thả ly nước).

Tính năng rình bắt chuột (chiếm chuột thật) và roulette ngẫu nhiên mặc định **tắt**, vì trợ lý cũng điều khiển chuột.

## Giao diện và skin

Cài đặt → Giao diện: chọn skin (Jarvis, Miu, Boo), xem trước, kích thước, sắc độ, độ bão hòa, độ đục, tên pet,
đặt lại. Có thể nhập một file PNG/GIF/WebP hoặc cả một thư mục thành skin riêng.

Skin người dùng nằm ở `%LOCALAPPDATA%\JarvisOne\skins\<id>\`, mô tả bằng `skin.json`
(xem `skins/jarvis/skin.json`). Vẽ lại bộ mặc định: `python tools/make_default_skins.py`.

Cấu hình và âm thanh tùy chọn: `%LOCALAPPDATA%\JarvisOne\pet\` (biến `JARVIS_ONE_HOME` đổi thư mục gốc).

## Ngôn ngữ

`vi`, `en`, `ja`, `ko`, `zh`, `fr`, `es`, `de` cho menu, khay, mục Giao diện và lời thoại.
Cài đặt, thống kê, thông báo và trò chơi cũng có đủ 8 ngôn ngữ (`locales.py`); thiếu bản dịch thì dùng `en`.

## Kênh điều khiển

Khi chạy, pet mở TCP trên `127.0.0.1` và ghi `pet.json` (cổng và token). Giao thức: `../docs/CONTRACT.md`.
Mỗi thư mục dữ liệu chỉ chạy một pet; lần mở thứ hai tự thoát.

Nếu trợ lý không gửi lại trạng thái, pet tự về `idle`: `listening` sau 60 giây, `thinking`/`working` sau 5 phút,
`done` sau 4 giây, `error` sau 8 giây.

## Kiểm thử

```bat
..\.venv\Scripts\python.exe -m pytest tests
```
