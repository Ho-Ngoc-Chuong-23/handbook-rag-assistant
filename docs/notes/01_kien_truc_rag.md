# 01. RAG là gì và project này gồm những khối nào

**RAG (Retrieval-Augmented Generation)**: thay vì để mô hình tự trả lời từ trí nhớ (dễ bịa), ta *tìm* đoạn tài liệu
liên quan trước rồi bắt câu trả lời dựa trên đoạn đó, kèm trích dẫn.

```
câu hỏi ─> tìm 4 đoạn gần nhất ─> đủ liên quan chưa? ─ chưa ─> "Tôi không tìm thấy thông tin..."
                                         │ rồi
                                         └─> sinh câu trả lời từ 4 đoạn, kèm [1] [2]
```

## File nào làm gì
| File | Việc |
|---|---|
| `src/text_processing.py` | chuẩn hóa tiếng Việt, tách từ, bỏ từ dừng, bỏ dấu |
| `src/ingest.py` | đọc markdown, cắt thành đoạn (chunk) |
| `src/retrievers.py` | BM25, LSA, hybrid, chỉ mục có xử lý dấu, điểm "coverage" |
| `src/generation.py` | tạo prompt, bộ sinh offline, bộ sinh Claude, chống prompt injection |
| `src/pipeline.py` | nối tất cả; quyết định trả lời hay từ chối |
| `src/metrics.py`, `evaluate.py`, `experiments.py` | đo chất lượng, so sánh cấu hình |
| `src/api.py`, `ask.py` | giao diện HTTP và dòng lệnh |

## Câu hỏi tự kiểm tra
1. Vì sao không đưa cả sổ tay vào prompt? (Sổ tay thật dài hơn context; chi phí; mô hình dễ bị nhiễu.)
2. Chunk to quá hay nhỏ quá thì hỏng ở đâu? (Bài 02.)
3. "Hallucination" ở đây giảm nhờ những cơ chế nào? (Bắt trích dẫn, từ chối khi coverage thấp, prompt chỉ cho dùng đoạn đã đưa.)

## Điều cần nói thẳng khi phỏng vấn
Corpus chỉ 10 file/51 chunk, dữ liệu tự viết. Phần "tìm đoạn" rất dễ ở quy mô này. Phần khó và là phần mình đo kỹ là
**biết khi nào không nên trả lời**.
