# 05. Đánh giá: phần quan trọng nhất của project

## Bộ câu hỏi (`eval/questions.jsonl`, 142 câu)
Mỗi câu có: `question`, `answerable` (sổ tay có trả lời được không), `gold_doc`, `gold_fact` (chuỗi ngắn phải có trong
đoạn đúng), `kind` (answerable / hard = ít từ trùng, dùng từ đồng nghĩa-tiếng lóng / near_domain = gần chủ đề nhưng sổ tay
không có / out_of_domain). Test `test_gold_fact_really_is_in_the_gold_document` kiểm tra từng nhãn có thật trong tài liệu.

## Dev và test
- **Dev (116 câu)**: dùng để chọn mọi thứ (cỡ chunk, ngưỡng...).
- **Test (26 câu)**: viết sau khi chốt cấu hình, chạy một lần, không chỉnh gì theo nó.
- Câu chuyện đầy đủ, kể cả lần mình phạm quy tắc: `docs/evaluation_history.md`. **Đọc kỹ**, phỏng vấn rất hay hỏi.

## Các chỉ số
| Chỉ số | Ý nghĩa |
|---|---|
| doc_hit@k | trong top k có chunk của tài liệu đúng |
| fact_recall@k | trong top k có chunk của tài liệu đúng **và chứa sự kiện đáp án** |
| MRR@5 | trung bình của 1/hạng của tài liệu đúng đầu tiên |
| answer contains fact | câu trả lời cuối cùng chứa sự kiện đáp án |
| refused rate | tỉ lệ câu không có đáp án mà hệ thống từ chối |
| balanced accuracy | (tỉ lệ trả lời đúng câu trả lời được + tỉ lệ từ chối câu không có đáp án) / 2 |
| AUC của coverage | coverage tách câu "có đáp án" khỏi "không có" tốt đến đâu (0.5 = như tung đồng xu) |

**Wilson 95% CI**: khoảng tin cậy cho tỉ lệ, dùng khi mẫu nhỏ. 16/18 = 89% nhưng khoảng là 67-97%. Con số
đơn lẻ không nói lên điều đó.

**Cross-validation chọn ngưỡng**: ngưỡng chọn trên chính dev cho điểm lạc quan (0.858). Chọn trên 4/5 dev rồi chấm
1/5 còn lại (lặp 20 lần) cho 0.793 — ước lượng trung thực hơn. Test cho 0.757, gần 0.793 hơn 0.858.

## Kết quả (test, 26 câu)
fact@3 18/18; trả lời đúng 16/18; từ chối đúng 5/8; balanced accuracy 0.757.
Cổng CI: fact@3 ≥ 0.90, trả lời đúng ≥ 0.65, balanced accuracy ≥ 0.65. Ngưỡng cuối **được hạ từ 0.75 sau khi thấy kết
quả vòng 2**, tức là thay đổi sau-sự-việc; mình đã ghi rõ thay vì giấu.

## Điều nên nói khi phỏng vấn
"Điểm yếu của em là từ chối: chỉ ~60% câu không có đáp án bị từ chối, khoảng tin cậy rộng vì chỉ có 8 câu. Em biết nguyên
nhân (điểm dựa trên trùng từ) và hướng khắc phục (LLM kiểm tra lần hai, cross-encoder), nhưng chưa làm."
