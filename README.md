# Nhà sử học nhí — Mê cung Lịch sử Ngô Quyền (Scratch 3.0 `.sb3`)

Dự án Scratch 3.0 tương tác **Nhà sử học nhí** theo chủ đề anh hùng dân tộc **Ngô Quyền và Chiến thắng Bạch Đằng năm 938**, gồm **3 màn chơi mê cung** và **9 vật phẩm lịch sử**, được tự động biên dịch, kiểm thử và đóng gói thành tệp `.sb3` bằng **GitHub Actions Workflow**.

---

## Tính năng & Yêu cầu đã hoàn thiện

1. **Điều khiển nhân vật `"Nhà sử học nhí"` đi trong Mê cung**:
   - Hỗ trợ cả **4 phím mũi tên** (`↑ ↓ ← →`) và **`W A S D`**.
   - Hoạt ảnh bước chân tự nhiên, hành lang mê cung rộng thoáng (đã kiểm chứng tự động bằng thuật toán BFS & va chạm hình học).
2. **Chạm cạnh màu đen (`#000000`)**:
   - Phát âm thanh cảnh báo, thông báo *"Chạm cạnh màu đen rồi! Quay về vị trí xuất phát nhé!"* và đưa nhân vật quay về đúng vị trí xuất phát của màn hiện tại.
3. **Chạm cạnh màu đỏ (`#FF0000`)**:
   - **Màn 1**: Nói `"Hết màn 1! Chuẩn bị sang Màn 2: Trận Bạch Đằng năm 938!"` và tự động chuyển sang Màn 2.
   - **Màn 2**: Nói `"Hết màn 2! Chuẩn bị sang Màn 3: Ngô Vương lên ngôi!"` và tự động chuyển sang Màn 3.
   - **Màn 3**: Phát nhạc chiến thắng, chuyển sang **hình nền Chiến thắng** (`chien_thang`) và chúc mừng tổng số vật phẩm đã thu thập.
4. **Thu thập 9 vật phẩm lịch sử (trả lời câu hỏi về Ngô Quyền)**:
   - Khi chạm vào vật phẩm, nhân vật tạm dừng di chuyển và hiện câu hỏi trắc nghiệm **A / B / C** (không phân biệt hoa/thường).
   - **Trả lời đúng**: Cộng điểm `Vật phẩm`, phát nhạc chúc mừng, hiển thị thông tin lịch sử ngắn gọn, ẩn vật phẩm và **tiếp tục chơi**.
   - **Trả lời sai**: Phát âm thanh báo sai, **giải thích chi tiết vì sao sai và đáp án đúng là gì**, chuyển sang màn hình `Dừng chơi` (`thua_cuoc`) và **dừng trò chơi (`stop all`)**.
5. **Tính điểm & Lưu tiến độ (Màn chơi, Điểm số, Kỷ lục)**:
   - **Tính điểm**: `+10 điểm` mỗi vật phẩm trả lời đúng, `+20 điểm` khi qua Màn 1 / Màn 2, `+50 điểm` khi chiến thắng Màn 3; tự động cập nhật `Điểm cao nhất`.
   - **Tự động nhớ tiến độ (Checkpoint)**: Mỗi khi thu thập vật phẩm hoặc qua màn, hệ thống tự động lưu `Màn đã lưu`, `Điểm đã lưu`, `Vật phẩm đã lưu` và tạo **Mã lưu** dạng `Màn-Điểm3chữsố-VậtPhẩm` (VD: `2-050-3`). Khi nhấn lại **Lá cờ xanh** (hoặc khi mở lại file `.sb3` sau khi chọn *Tập tin → Lưu về máy tính* trong Scratch), trò chơi sẽ tự động hỏi **Tiếp tục** hay **Chơi mới**.
   - **Lưu / Khôi phục bằng Mã lưu**:
     - Nhấn phím **`L`**: Hiện khung `Mã lưu tiến độ` để sao chép mã.
     - Nhấn phím **`N`**: Nhập mã lưu (VD: `2-050-3`) để khôi phục ngay đúng Màn chơi, Điểm số và số Vật phẩm.

---

## Nội dung 3 Màn chơi (Chủ đề Ngô Quyền)

| Màn | Chủ đề | Vật phẩm lịch sử cần thu thập |
| --- | --- | --- |
| **Màn 1** | Tuổi trẻ & Quê hương Ngô Quyền | Cuộn sử Đường Lâm • Ấn tướng quân • Thanh kiếm lệnh |
| **Màn 2** | Chiến thắng Bạch Đằng năm 938 | Cọc gỗ bịt sắt • Chiến thuyền Bạch Đằng • Cờ chiến thắng |
| **Màn 3** | Ngô Vương lên ngôi & Di sản | Vương miện nhà Ngô • Trống đồng độc lập • Bia sử Ngô Vương |

---

## Cách tải và mở tệp `.sb3` trên Scratch 3.0

1. Tải tệp **`nha-su-hoc-nhi.sb3`** tại một trong hai nơi:
   - Trang **Releases** của repository này (bản `latest`), hoặc
   - Tab **Actions** → chọn lần chạy **Package Scratch 3.0 (.sb3)** mới nhất → tải mục **Artifacts → `nha-su-hoc-nhi-sb3`**.
2. Mở [Scratch 3.0 Editor](https://scratch.mit.edu/projects/editor/) (hoặc Scratch Desktop / TurboWarp).
3. Chọn **Tập tin (File) → Mở từ máy tính (Load from your computer)** và chọn tệp `nha-su-hoc-nhi.sb3`.
4. Nhấn **Lá cờ xanh** để bắt đầu chơi!

---

## Tự biên dịch & kiểm thử tại máy

Yêu cầu: Python 3.10+ (không cần cài thêm thư viện ngoài).

```bash
# Biên dịch toàn bộ hình ảnh SVG, âm thanh WAV và khối lệnh Scratch 3.0 thành dist/nha-su-hoc-nhi.sb3
python3 src/builder/build_sb3.py

# Kiểm thử cấu trúc .sb3, mã băm MD5, độ rộng hành lang mê cung, khả năng giải mê cung và an toàn màu sắc
python3 tests/validate_sb3.py
```

---

## Cấu trúc mã nguồn

- `src/data/levels.py`: Thiết kế 3 mê cung và ngân hàng 9 câu hỏi lịch sử Ngô Quyền kèm lời giải thích chi tiết.
- `src/assets/svg_generator.py`: Sinh đồ họa vector SVG cho 3 mê cung, màn hình chiến thắng/dừng chơi, nhân vật *Nhà sử học nhí* và 9 vật phẩm lịch sử.
- `src/assets/sound_generator.py`: Sinh hiệu ứng âm thanh WAV (16-bit PCM) cho đúng/sai/chạm tường/qua màn/chiến thắng.
- `src/builder/scratch_blocks.py`: Bộ dựng đồ thị khối lệnh Scratch 3.0 chuẩn xác.
- `src/builder/build_sb3.py`: Trình đóng gói `project.json` và toàn bộ tài nguyên thành tệp `.sb3`.
- `tests/validate_sb3.py`: Bộ kiểm thử tự động toàn diện.
- `.github/workflows/package-sb3.yml`: Workflow GitHub Actions tự động build, kiểm thử, tải lên artifact `.sb3` và phát hành Release.
