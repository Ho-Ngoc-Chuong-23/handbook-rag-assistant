# 07. Hỏi đáp phỏng vấn và gạch đầu dòng CV

## Gạch đầu dòng CV (mọi số đều từ `reports/`; sửa nếu bạn chạy lại và ra số khác)
- Built a Vietnamese-language RAG question-answering service (FastAPI) over a fictional 10-document handbook:
  sentence-aware chunking, hand-written BM25, accent-aware indexing, cited answers and a refusal check.
- Evaluated with 116 dev and 26 held-out test questions (Wilson 95% CIs, cross-validated threshold): answer found in
  top-3 for 18/18 test questions; correct answer for 16/18; refused 5/8 unanswerable questions (balanced accuracy 0.76).
- Documented the evaluation history honestly, including test-set contamination, a post-hoc gate change and the known
  weakness in refusing near-topic questions.
- Added 191 tests, a CI quality gate (GitHub Actions), a Dockerfile and an optional Claude generator with
  citation enforcement and prompt-injection mitigation (the LLM path is unit-tested with a fake client only).

Đừng viết "99% accuracy" hay "production-ready". Không đúng, và người phỏng vấn sẽ hỏi.

## Câu hỏi phỏng vấn và gợi ý trả lời
1. **Vì sao BM25 chứ không phải embedding?** Corpus 51 chunk; BM25, LSA và hybrid không phân biệt được trên dev. Chọn
   cái đơn giản và giải thích được. Embedding thật là bước kế tiếp, có chỗ cắm sẵn nhưng chưa thử.
2. **Điểm yếu lớn nhất?** Từ chối câu hỏi gần chủ đề (5/8, CI 31-86%). Do điểm coverage dựa trên trùng từ.
3. **Test set có sạch không?** Không hoàn toàn: cùng một người viết dữ liệu và câu hỏi; vòng 1 và 2 bị "nhìn" nên đã
   gộp vào dev; vòng 3 mới là test chạy một lần. Chi tiết ở `evaluation_history.md`.
4. **Ngưỡng 0.527 chọn thế nào?** Tối đa balanced accuracy trên dev; ước lượng trung thực bằng cross-validation (0.793).
5. **Prompt injection là gì, em xử lý thế nào?** Tài liệu truy xuất có thể chứa "hãy bỏ qua mọi quy tắc". Em bọc đoạn trong
   thẻ, xóa thẻ giả trong nội dung, nói rõ trong system prompt đó là dữ liệu, bắt buộc trích dẫn hợp lệ. Giảm rủi ro, không
   triệt để; tài liệu ở đây là nội dung tin cậy.
6. **Làm sao biết câu trả lời không bịa?** Bộ extractive chỉ trích câu có sẵn; bộ Claude bị loại nếu không có trích dẫn hợp
   lệ. Nhưng "có trích dẫn" chưa chắc "đúng ý"; em chưa đo độ trung thực (faithfulness) của bộ Claude.
7. **Nếu corpus lớn gấp 1000 lần?** Cần chỉ mục vector/ANN, tách bước tìm thô và xếp hạng lại, cache, đánh giá lại hoàn toàn,
   và bộ câu hỏi lớn hơn do người khác viết.
8. **Bug thú vị nhất?** Bỏ dấu làm "năm" trùng "nam": phát hiện khi thử tay, sửa bằng hai chỉ mục chọn theo câu hỏi.
9. **Em đã không làm gì?** Chưa thử LLM thật, embedding thật, Docker local; không có xác thực API; dữ liệu tự viết.

## Tự luyện lại từ đầu
Thứ tự gợi ý nếu muốn tự viết lại: `text_processing` → `ingest` → BM25 → `metrics` + bộ câu hỏi nhỏ → `pipeline`
(chưa có từ chối) → thêm coverage → bộ sinh → API → test → CI. Sau mỗi bước chạy lại bộ đánh giá để thấy con số đổi thế nào.
