# Định dạng nội dung

Một project nằm trong `work/<slug>/`:

```
project.json        tiêu đề, nguồn, phần, bảng màu, link artifact
sources/S1.txt      văn bản nguồn (do ingest tạo)
content/overview.md trang Tổng quan
content/<phần>.md   mỗi phần một file, khai báo trong project.json → parts
figures.md          prompt cho từng hình
img/<id>.png        hình do gpt-image tạo
```

## project.json

```json
{
  "slug": "khoa-36",
  "title": "Tiêu đề đầy đủ hiện trên tab",
  "brand": "Tên ngắn ở đầu mục lục",
  "description": "1–3 câu mô tả trang, dùng cho tìm kiếm trên claude.ai",
  "sources": {"S1": {"type": "youtube", "id": "abc", "title": "...", "url": "...", "label": "B1"}},
  "parts": [
    {"key": "a", "name": "Con người", "file": "content/a.md"},
    {"key": "b", "name": "Tài chính", "file": "content/b.md"}
  ]
}
```

Khi có từ hai phần trở lên, mục lục chia nhóm theo tên phần và chương được đánh số A1, B1… Khi chỉ có một phần, chương đánh số 1, 2… và không hiện tên phần.

## overview.md

```
@eyebrow: Tổng hợp từ <nguồn>
# Tiêu đề lớn
@one: Một câu nói trang này giúp gì.
@quick: Ý nắm nhanh 1 [S1 0:41]
@quick: Ý nắm nhanh 2
@fig: tong-quan | **Tên hình.** Chú thích.

## Mục tự do
Đoạn văn, danh sách, bảng…
```

Khi có nhiều phần, trang tự thêm các thẻ dẫn tới từng phần.

## File phần

```
# CHƯƠNG: Tên chương
@one: Một câu tóm chương.
@quick: 3–5 ý nắm nhanh, mỗi ý một dòng.

## Mục (h3)
### Mục con (h4)
Đoạn văn có **đậm**, *nghiêng*, `mã`, [link](https://…) và trích dẫn [S1 12:30; S2 tr.45].
- danh sách
1. danh sách số
> trích nguyên văn
| bảng | markdown |
|---|---|
@fig: id-hinh | **Tên hình.** Chú thích.
@big: Một câu cần nhấn mạnh, in to.

# THỰC HÀNH
- Việc làm cụ thể

# TỰ KIỂM TRA
@q: Câu hỏi || Đáp án [S1 3:10]

# THUẬT NGỮ
@t: Thuật ngữ || Giải thích
```

## Trích dẫn

| Viết | Hiện | Bấm vào |
|---|---|---|
| `[S1 12:30]`, `[S1 1:02:03]` | `B1 12:30` (theo `label`) | Mở YouTube đúng giây |
| `[S2 tr.45]` | `S2 tr.45` | Mở `url` nếu có |
| `[S3]` | `S3` | Mở `url` nếu có |

Nhiều trích dẫn trong một ngoặc thì cách nhau bằng `;`.
