# 02. Cắt đoạn và xử lý tiếng Việt

## Chunking (`ingest.py`)
- Tách theo tiêu đề markdown `#`, `##`. Một chunk **không bao giờ vượt qua ranh giới mục**.
- Trong mục, gom từng *câu* tới khi gần 500 ký tự thì sang chunk mới; câu cuối của chunk trước được lặp lại ở đầu
  chunk sau (overlap 1 câu) để thông tin nằm sát ranh giới không bị mất.
- Tách câu cẩn thận để `1.200.000 đồng` không bị cắt ở dấu chấm.
- Tiêu đề tài liệu + tên mục được **ghép vào văn bản đem đi lập chỉ mục** (nhưng không hiện trong câu trả lời): câu
  "Chi phí khách sạn tối đa 150 USD" tự nó không nói là chuyện công tác, tiêu đề thì có.

Thực nghiệm trên tập dev (`reports/experiments.md`): chunk 150 ký tự → tìm đúng trong top 3 ở 93% câu; 250 → 98%;
500 → 100%. Có tiêu đề: fact@1 0.92; không có: 0.88. Với 92 câu, lệch 1 câu = ~1 điểm %, nên chỉ tin các chênh lệch lớn.

## Tiếng Việt (`text_processing.py`)
1. **Chuẩn hóa Unicode NFC**: chữ "ã" có thể là 1 ký tự hoặc "a" + dấu ngã rời; không chuẩn hóa thì so sánh sai.
2. **Chữ thường**, gộp khoảng trắng.
3. **Tách từ theo khoảng trắng.** Tiếng Việt có từ ghép ("nghỉ phép" là 1 khái niệm, 2 âm tiết). Không dùng bộ tách từ
   chuyên dụng; thay vào đó thêm **cặp từ liền kề** (`nghỉ_phép`) làm term. Rẻ hơn, và đủ cho corpus này.
4. **Giữ nguyên số, email, phần trăm**: `300.000`, `security@songhuong.example`, `80%` là một token.
5. **Từ dừng** gồm cả từ để hỏi (bao nhiêu, mấy, thế nào). Nếu không bỏ, mọi câu hỏi đều "giống" mọi đoạn.

## Chuyện bỏ dấu (bài học thật)
Người dùng hay gõ không dấu ("nghi phep"). Bỏ dấu *ở mọi nơi* thì "năm" (year) = "nam" (nam giới), "mạng" (network) =
"mang" (mang vác). Mình phát hiện khi thử câu "Một năm được nghỉ phép mấy ngày?" và hệ thống trả lời về nghỉ của lao
động nam khi vợ sinh con.

Cách sửa: lập **hai chỉ mục** (có dấu và không dấu). Câu hỏi có dấu → dùng chỉ mục có dấu; câu hỏi không dấu → chỉ
mục không dấu. Hàm `has_accents` + lớp `LexicalIndex`.

Hỏi phỏng vấn có thể gặp: "Vì sao bỏ dấu lại nguy hiểm?" → ví dụ năm/nam. "Sao không dùng embedding?" → xem bài 03.
