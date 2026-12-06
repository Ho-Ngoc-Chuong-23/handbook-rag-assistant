# 00. Chạy project và đưa lên GitHub

## Chạy trên máy bạn
```bash
python -m venv .venv
.venv\Scripts\activate          # Windows;  macOS/Linux: source .venv/bin/activate
pip install -r requirements.txt
python src/ask.py "Một năm được nghỉ phép mấy ngày?" --sources
python -m pytest -q             # 191 test, chưa tới 1 giây
python src/evaluate.py          # chạy bộ đánh giá + cổng chất lượng
uvicorn api:app --app-dir src   # mở http://127.0.0.1:8000/docs để thử
```
Máy bạn dùng Python 3.13.3, cùng dòng 3.13 với bản mình đã chạy (3.13.18 trong sandbox). Nếu lỗi cài đặt thì
gửi nguyên thông báo lỗi để xem.

## Dùng Claude làm bộ sinh câu trả lời (không bắt buộc)
1. Tạo API key trong Anthropic Console.
2. `pip install -r requirements-llm.txt`
3. Đặt biến môi trường, **không ghi key vào file code**: `set ANTHROPIC_API_KEY=...` (Windows) hoặc `export ...`.
4. `set LLM_PROVIDER=anthropic` rồi chạy `python src/ask.py "..."`.
Phần này mình **chưa chạy thật** (không có key); chỉ test bằng client giả. Lần đầu bạn chạy có thể gặp lỗi tên model
(`LLM_MODEL`); đó là chỗ đầu tiên cần kiểm tra.

## Đưa lên GitHub
```bash
git init
git add .
git commit -m "Initial commit: handbook RAG assistant"
git branch -M main
git remote add origin https://github.com/<ten-ban>/handbook-rag-assistant.git
git push -u origin main
```
Gợi ý chia commit nhỏ (giống người làm thật): data + ingest, retrievers, generation, pipeline, evaluate, api, tests,
CI, docs. Làm theo thứ tự này giúp lịch sử commit dễ đọc.

Sau khi push, vào tab **Actions** xem workflow `ci`: job `checks` (lint, test, cổng chất lượng) và job `docker`
(build image, gọi thử API). **Job docker mình chưa chạy được ở đâu cả**, nên nếu nó đỏ lần đầu thì đừng hoảng: đọc log,
thường là lỗi nhỏ (cổng, thời gian khởi động). Sửa rồi push lại, và nói thật trong README nếu còn chưa chạy được.

## Trước khi đưa lên CV
- Đọc README và `docs/evaluation_history.md` tới khi tự kể lại được bằng lời của bạn.
- Chạy `python src/ask.py` với 5 câu hỏi tự nghĩ ra, gồm vài câu "bẫy", để hiểu hệ thống thất bại thế nào.
- Đổi tên tác giả/đường dẫn clone trong README thành của bạn.
