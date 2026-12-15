# Hình minh hoạ

Mọi hình đều do **gpt-image-2.6** vẽ trọn, kể cả chữ trên hình. Không dùng SVG và không ghép bằng code.

## Đường đi

1. `forge.py images` ghép `style/style.txt` với prompt của từng hình, rồi gửi kèm `style/character.png` làm ảnh mẫu nét vẽ (image1).
2. Gọi 9router (`ROUTER_URL`, model `IMAGE_MODEL`, mặc định `cx/gpt-image-2.6-sunburst`).
3. 9router không chạy thì gọi Codex CLI (`codex exec`) để Codex tự tạo ảnh bằng công cụ tạo ảnh của nó. Muốn ép một đường thì đặt `IMAGE_BACKEND=router` hoặc `codex`.

## figures.md

```
## id-hinh
size: 1536x1024
Landscape 3:2, two panels side by side…
Labels, exactly: "NHÃN 1" under the left panel; "NHÃN 2" under the right panel.

## id-sua
edit: id-hinh
Change only the right label to "NHÃN MỚI".
```

- `size` có thể là `1536x1024` (ngang), `1024x1536` (dọc) hoặc `1024x1024` (vuông).
- `edit: <id>` sửa trên một hình đã có, giữ nguyên phần còn lại.
- `ref: id1,id2` gửi thêm hình khác làm mẫu, ví dụ để giữ cùng bối cảnh.

## Viết prompt để hình đúng

- Viết prompt bằng tiếng Anh. Chữ trên hình viết tiếng Việt, IN HOA, ghi đủ dấu và đặt trong ngoặc kép sau `Labels, exactly:`.
- Mỗi hình truyền **một** ý, đọc hiểu trong năm giây. Không quá 4 nhãn, mỗi nhãn không quá 4 từ.
- Nói rõ vị trí: trái, phải, trên, dưới, hướng mặt, hướng mũi tên.
- Dùng màu để mang nghĩa: xanh lá hoặc xanh dương là thuận, cam đỏ hoặc xám là nghịch.
- Nhân vật chính là "Min" (khăn quàng xanh ngọc). Người khác quàng khăn cam đỏ hoặc vàng.
- Xem lại từng hình. Sai dấu hay sai chính tả thì dùng `edit:` để sửa đúng nhãn đó, không vẽ lại cả hình.
