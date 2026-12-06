# 06. API, Docker, GitHub Actions

## API (`src/api.py`)
- `GET /health` → trạng thái, số chunk, bộ sinh đang dùng.
- `POST /ask` với `{"question": "...", "top_k": 4}` → `answer`, `abstained`, `citations`, `sources` (đoạn gốc, điểm),
  `coverage`, `latency_ms`.
- Pydantic kiểm tra đầu vào: câu hỏi 3-500 ký tự, `top_k` 1-8; sai thì trả 422 (có test).
- **Không ghi nội dung câu hỏi vào log** (có thể chứa thông tin cá nhân); test `test_question_text_is_not_written_to_the_log`.
- Chưa có xác thực, giới hạn tần suất, lưu trữ. Không đem ra internet nguyên như vậy.

## Docker
`Dockerfile`: image python slim, cài requirements trước (tận dụng cache), chạy bằng user thường. `.dockerignore` loại
tests/docs. **Mình chưa build được image này** (sandbox không có Docker). Job `docker` trong CI sẽ build và gọi thử `/ask`.

## GitHub Actions (`.github/workflows/ci.yml`)
Job `checks`: cài thư viện → `ruff check` → `pytest` → `python src/evaluate.py` (cổng chất lượng, fail nếu chỉ số tụt dưới
sàn) → upload `reports/` làm artifact.
Job `docker`: chạy sau `checks`; build, chạy container, chờ `/health`, hỏi một câu, kiểm tra `"abstained":false`.

Vì sao CI chạy được mà không cần API key: bộ sinh mặc định là offline, mọi thứ lặp lại được. Phần Claude **không** nằm trong CI.

## Câu hỏi hay gặp
- "Cổng chất lượng trong CI để làm gì?" → ngăn một thay đổi vô tình làm tụt chất lượng mà test đơn vị không bắt được.
- "Vì sao có test kiểm tra ngưỡng mặc định bằng ngưỡng tune trên dev?" → tránh sửa dữ liệu/mã mà quên tune lại.
