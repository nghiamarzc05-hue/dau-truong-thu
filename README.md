# Nông Trại Chiến Thú (Beast Farm & Arena)

Trò chơi nhập vai kết hợp **nông trại linh thú** và **đấu trường theo lượt 3D CGI**, viết bằng Python + Pygame.

## Tính năng nổi bật

- **5 Hệ Nguyên Tố × 3 Bậc Tiến Hóa (15 Linh Thú — 120 sprite 3D CGI 8 góc xoay 360°):**
  - **Hỏa:** Hỏa Long Con → Hỏa Nham Chiến Long → Viêm Đế Cổ Long
  - **Thủy:** Rùa Băng Pha Lê → Băng Giáp Thần Quy → Hải Hoàng Thủy Long Quy
  - **Mộc:** Mầm Gai Xanh → Mộc Tinh Chiến Thú → Sâm Lâm Thần Thú
  - **Lôi:** Sóc Sấm Sét → Lôi Báo Siêu Tốc → Cửu Thiên Lôi Thần
  - **Bóng Tối:** Hắc Long Con → Bóng Ma Tà Long → Hắc Long Ma Hoàng
- **Nông Trại & Nội Tại Đồng Hành:** Trồng 5 loại linh quả, tưới nước tăng tốc độ sinh trưởng, kết hợp nội tại riêng của từng hệ linh thú (+25% tốc độ lớn, tự động tưới mưa, x2 thu hoạch, +EXP, nhặt Vàng từ hư không).
- **Kho Pet & Tiến Hóa 3D:** Xoay 360° từng bậc tiến hóa, phân trang đội hình (6 pet/trang), cho ăn tăng chỉ số vĩnh viễn, ấp trứng thần thú và tùy chỉnh bộ 4 chiêu thức (phân trang kho chiêu thức).
- **Đấu Trường 8 Ải Thử Thách:** Hệ thống khắc hệ nguyên tố (`x1.5` / `x0.7`), hiệu ứng trạng thái (Cháy, Đóng Băng, Tê Liệt, Buff Công/Thủ), đạn ma pháp và vòng xung kích riêng theo từng hệ, nhạc nền & âm thanh tổng hợp tự động.

## Điều khiển nhanh

- **Chuột trái:** Chọn ô đất, công cụ, thẻ linh thú, chiêu thức, nút xoay 3D.
- **Kéo chuột trái/phải (Nông Trại / Kho Pet):** Xoay góc nhìn linh thú 360°.
- **Con lăn chuột:** Chuyển trang trong **Kho Pet** hoặc **Kho Chiêu Thức**.
- **Phím `←` / `→` (Kho Pet):** Xoay góc linh thú thủ công.
- **Phím `Space` (Nông Trại):** Gặt nhanh toàn bộ ô đã chín.
- **Phím `1`–`4` & `D` (Trận Đấu):** Thi triển nhanh chiêu 1–4 hoặc Phòng Thủ.
- **Phím `Esc`:** Đóng nhanh hộp thoại đang mở.

## Cài đặt & Chạy game

```bash
pip install -r requirements.txt
python main.py
```

Hoặc trên Windows, nhấp đúp vào `run_game.bat`.
