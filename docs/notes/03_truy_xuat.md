# 03. Truy xuất: BM25, LSA, hybrid, coverage

## BM25 (viết tay, `retrievers.py`)
Điểm một chunk với câu hỏi = tổng, trên mỗi term của câu hỏi, của:
`idf(term) * tf*(k1+1) / (tf + k1*(1 - b + b*len/avglen))`  với k1=1.5, b=0.75.
- **idf**: term càng hiếm trong cả sổ tay càng quan trọng ("nghỉ_thai_sản" hiếm hơn "công_ty").
- **tf bão hòa**: lặp một từ 10 lần không đáng giá gấp 10 lần.
- **chuẩn hóa độ dài (b)**: chunk dài không được lợi chỉ vì dài.

## LSA ("dense" không cần tải model)
TF-IDF → giảm chiều bằng TruncatedSVD (48 chiều) → độ giống cosine. Có tính được "gần nghĩa" ở mức thống kê đồng xuất
hiện, nhưng corpus 51 chunk thì rất thô. Dùng để *minh họa kiến trúc* hybrid, không phải bằng chứng cho embedding thật.

## Hybrid = Reciprocal Rank Fusion
Mỗi retriever cho một danh sách xếp hạng; điểm hợp nhất = tổng `1/(60 + hạng)`. Không cần chuẩn hóa thang điểm giữa
hai hệ thống, đó là lý do RRF phổ biến.

## Kết quả thật (tập dev, 116 câu)
BM25, LSA, hybrid: cùng fact@3 = 1.00, fact@1 0.92 / 0.90 / 0.92. **Không phân biệt được.** Vì vậy mặc định là BM25 (đơn giản
nhất). Đừng nói "hybrid tốt hơn" khi phỏng vấn nếu không có số; nói "ở quy mô này mình đo không thấy khác biệt".

## `SentenceTransformerEncoder`
Lớp bọc cho embedding thật (thư viện sentence-transformers). **Chỉ test với model giả**; mình chưa tải model nào.
Bước tiếp theo hợp lý nếu có thời gian: thử một model đa ngữ trên corpus lớn hơn.

## Coverage (điểm để từ chối)
`coverage = (tổng idf các từ của câu hỏi có trong chunk tốt nhất) / (tổng idf mọi từ của câu hỏi)`.
- Từ chưa từng xuất hiện trong sổ tay được gán idf *lớn nhất* → hỏi về "thú cưng" làm coverage tụt xuống.
- Lấy max trên 4 chunk được tìm về; nhỏ hơn ngưỡng 0.527 thì từ chối.
