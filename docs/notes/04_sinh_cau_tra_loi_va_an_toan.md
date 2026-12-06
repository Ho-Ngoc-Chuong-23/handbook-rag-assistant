# 04. Sinh câu trả lời, trích dẫn, từ chối, prompt injection

## Hai bộ sinh
- **Extractive (mặc định)**: chọn tối đa 2 câu hay nhất từ các đoạn đã tìm, chấm theo idf các từ câu hỏi có mặt trong
  câu, giảm điểm cho đoạn xếp sau (`rank_decay`). Chạy offline, kết quả lặp lại được, nên CI ổn định. Nhược điểm: đôi khi
  chèn thêm một câu liên quan lỏng.
- **ClaudeGenerator (tùy chọn)**: gọi API. **Chưa chạy thật**, chỉ test bằng client giả.

## Prompt (generation.py)
- System prompt: chỉ dùng thông tin trong `<passages>`, mỗi ý phải kèm `[số]`, nếu không đủ thông tin thì trả đúng
  chuỗi `KHONG_CO_THONG_TIN`.
- Đoạn tài liệu được đánh số `[1]`, `[2]` kèm nguồn.
- **Chống prompt injection**: nội dung đoạn là *dữ liệu*, không phải lệnh. Hàm `sanitize` xóa thẻ `<passages>` khỏi nội
  dung, để một đoạn độc hại không "đóng" khối rồi chèn lệnh. Test `test_prompt_wraps_passages_and_blocks_tag_injection`.
  Giảm rủi ro chứ không loại bỏ hoàn toàn.

## Kiểm tra sau khi sinh
- Trả lời không có trích dẫn hợp lệ → bỏ, báo "không tìm thấy" (một câu không có nguồn là câu không kiểm chứng được).
- Số trích dẫn không tồn tại (ví dụ `[9]` khi chỉ có 2 đoạn) → bị loại và ghi chú.

## Từ chối (abstain)
Hai tầng: (1) coverage < ngưỡng → không gọi bộ sinh; (2) bộ sinh tự trả `KHONG_CO_THONG_TIN`.
Tầng (1) là chỗ yếu: câu hỏi *gần chủ đề* (ví dụ bảo hiểm nhân thọ, khi sổ tay chỉ có bảo hiểm sức khỏe) dùng nhiều từ
chung với sổ tay nên vượt ngưỡng. Test vòng 3: 3/8 câu như vậy vẫn bị trả lời.

Cải thiện dự kiến (chưa làm): thêm tầng hỏi LLM "các đoạn này có trả lời được câu hỏi không?", hoặc dùng cross-encoder.
