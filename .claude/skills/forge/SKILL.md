---
name: forge
description: Đúc một artifact học tập (trang HTML có mục lục, "Nắm nhanh", hình minh hoạ người que bằng gpt-image, tự kiểm tra, thuật ngữ) từ bất kỳ nguồn nào như YouTube, playlist, PDF, ebook, ảnh, website, file âm thanh, rồi đăng lên claude.ai. Dùng khi người dùng gọi /forge, đưa link hay tệp và muốn "làm artifact", "tổng hợp khoá học thành trang", "đúc trang học".
---

# Đúc artifact

Mọi lệnh chạy ở gốc repo: `python3 forge.py <lệnh>`. Đọc `docs/content-format.md`, `docs/writing-rules.md` và `docs/figures.md` một lần trước khi viết.

## Quy trình

1. **Tạo project.** Chạy `forge.py new <slug> --title "<tiêu đề>"`. Slug không dấu, có gạch nối. Thư mục làm việc là `work/<slug>/` và không được commit.
2. **Thu nguồn.** Chạy `forge.py ingest <slug> <nguồn>...`. Nguồn có thể là link YouTube hoặc playlist, link web, PDF, EPUB, DOCX, PPTX, ảnh, âm thanh, SRT/VTT, hoặc cả một thư mục. Mỗi nguồn được gán mã S1, S2… trong `project.json`.
   - Nguồn cần đăng nhập: người dùng tự tải về thư mục rồi chạy ingest trên thư mục đó. Không lưu cookie.
   - Với ảnh và PDF quét: tự xem file bằng Read rồi chép nội dung vào `sources/S#.txt`.
   - Đặt `label` ngắn cho từng nguồn trong `project.json`, ví dụ `B1` cho buổi 1. Nhãn này hiện trong trích dẫn.
3. **Đọc và lên dàn ý.** Đọc toàn bộ `sources/`, chia phần (`parts`) và chương theo ý chứ không chép theo thứ tự nguồn. Một nguồn ngắn chỉ cần một phần. Khoá học dài có thể chia theo chủ đề lớn, mỗi chủ đề một file.
4. **Viết nội dung.** Viết `content/overview.md` và các file phần theo `docs/content-format.md`. Mỗi ý có trích dẫn `[S1 12:30]`. Theo đúng `docs/writing-rules.md`.
5. **Lên hình.** Viết `figures.md`: mỗi khái niệm chính một hình, khoảng 1 đến 2 hình mỗi chương. Mọi chi tiết, kể cả chữ trên hình, đều do gpt-image vẽ. Không dùng SVG hay ghép ảnh bằng code.
6. **Chọn màu.** Chạy `forge.py palette <slug> <link coolors.co>`, chọn trên coolors.co bảng hợp với chủ đề. Không có ý tưởng thì dùng `auto` để lấy bảng có sẵn ít dùng nhất. Script tự kiểm tra độ tương phản. Có cảnh báo THẤP thì đổi bảng.
7. **Tạo hình.** Chạy `forge.py images <slug>`. Script dùng 9router trước, không có thì dùng Codex CLI. Xem từng hình bằng Read sau khi thu nhỏ bằng `sips -Z 900`. Hình sai chữ, sai dấu hoặc sai ý thì sửa prompt rồi chạy `images <slug> <id> --force`, hoặc thêm `edit: <id>` để sửa trên hình cũ.
8. **Soát một vòng.** Chạy `forge.py check <slug>` cho tới khi sạch. Tự đọc lại một lượt để tìm lỗi sai ý so với nguồn, trích dẫn lệch, câu tối nghĩa. Sửa thẳng vào nội dung. Không gọi thêm agent.
9. **Dựng.** Chạy `forge.py build <slug>`, thêm `--single` nếu cần một file HTML gửi đi. Chụp thử bằng Chrome headless rồi xem, cả ngang 1280 lẫn dọc 390.
10. **Đăng.** Gọi `guide` của claude-artifacts nếu chưa gọi trong phiên. Sau đó dùng `publish_files` với `index.html` và mọi `img/*.webp` trong `dist/<slug>/`. Lần đầu bỏ trống slug. Lần sau dùng slug và `base_version`, và nếu trang đã chia sẻ công khai thì thêm `shared_live` và `artifact_title`. Điền `description` trong `project.json` trước khi build để có thẻ `claude:search`.
11. **Ghi sổ.** Chạy `forge.py done <slug> <url>`.

## Chạy hàng loạt

Cho nhiều nguồn độc lập, làm lần lượt từng project theo quy trình trên, mỗi project một slug. Tạo hình được phép chạy song song qua `-j`. Phần viết nội dung làm tuần tự để giữ chất lượng.

## Sửa trang đã đăng

Sửa nội dung trong `work/<slug>/`, build lại rồi đăng lại cùng slug. Không thêm ghi chú "đã sửa".
