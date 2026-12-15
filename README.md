# artifact-forge

Đúc **trang học tập có hình minh hoạ người que** từ bất kỳ nguồn nào: video YouTube, playlist, PDF, ebook, ảnh, website, file âm thanh, slide. Mỗi trang là một file HTML gồm:

- mục lục bên trái và đánh dấu "đã học"
- khung **Nắm nhanh** và bài đầy đủ cho từng chương
- hình minh hoạ do **gpt-image-2.6** vẽ theo một nét người que thống nhất
- trích dẫn bấm được, mở YouTube đúng giây
- thực hành, tự kiểm tra, tra thuật ngữ
- bảng màu lấy từ [coolors.co](https://coolors.co), tự kiểm tra độ tương phản, có chế độ tối

![Trang mẫu](docs/img/demo-chuong.jpg)

| Ảnh mẫu nét vẽ | Hình trong trang mẫu |
|---|---|
| ![](style/character.png) | ![](examples/demo/img/tu-kiem-tra.webp) |

## Cách hoạt động

```
nguồn ──ingest──▶ sources/*.txt ──Claude tổng hợp──▶ content/*.md + figures.md
                                                         │
             palette (coolors) ──┐     images (gpt-image)┘
                                 ▼             ▼
                               build ──▶ dist/<slug>/index.html ──▶ claude.ai artifact
```

Phần tổng hợp nội dung do Claude Code làm theo skill `.claude/skills/forge`. Các bước còn lại là script Python, chỉ cần thư viện chuẩn.

## Cài đặt

```bash
git clone https://github.com/idohart1102/artifact-forge && cd artifact-forge
cp .env.example .env              # điền ROUTER_KEY hoặc ROUTER_KEY_FILE
brew install yt-dlp webp          # yt-dlp cho YouTube, cwebp để nén ảnh
pip install -r requirements-optional.txt   # không bắt buộc
```

Tạo ảnh dùng [9router](https://github.com/decolua/9router) (model `cx/gpt-image-2.6-sunburst`). Nếu 9router không chạy, script tự chuyển sang [Codex CLI](https://github.com/openai/codex) đã đăng nhập.

## Dùng với Claude Code

Mở repo trong Claude Code rồi gõ:

```
/forge https://www.youtube.com/playlist?list=...  bảng màu https://coolors.co/fdf0ea-046e75-dcefeb-b9603f-14292b
```

Claude chạy hết quy trình: thu nguồn, viết nội dung, lên hình, tạo ảnh, soát, dựng trang rồi đăng lên claude.ai và trả link.

## Lệnh

| Lệnh | Việc |
|---|---|
| `python3 forge.py new <slug> --title "..."` | Tạo project trong `work/<slug>/` |
| `python3 forge.py ingest <slug> <nguồn>...` | Thu nguồn: link YouTube/playlist/web, PDF, EPUB, DOCX, PPTX, ảnh, âm thanh, SRT/VTT, thư mục |
| `python3 forge.py palette <slug> <link coolors \| tên \| auto>` | Gán bảng màu, kiểm tra tương phản. `palette --list` xem bảng có sẵn |
| `python3 forge.py images <slug> [id...] [--force]` | Tạo hình còn thiếu trong `figures.md` |
| `python3 forge.py check <slug>` | Soát quy tắc viết, trích dẫn, hình, màu |
| `python3 forge.py build <slug> [--single]` | Dựng `dist/<slug>/`. Với `--single`, dựng thêm một file HTML có ảnh nhúng sẵn |
| `python3 forge.py done <slug> <url>` | Ghi link đã đăng vào `work/registry.json` |
| `python3 forge.py list` | Xem các trang đã làm |

Có thể thử ngay bằng trang mẫu: `python3 forge.py build examples/demo --single`.

## Tài liệu

- [docs/content-format.md](docs/content-format.md): định dạng nội dung và trích dẫn
- [docs/writing-rules.md](docs/writing-rules.md): quy tắc viết
- [docs/figures.md](docs/figures.md): cách viết prompt hình

## Bản quyền nội dung

Repo chỉ chứa công cụ. Transcript, tài liệu gốc và trang đã dựng nằm trong `work/` và `dist/`, không được đưa lên Git. Chỉ tổng hợp nguồn mà bạn có quyền sử dụng.

## Giấy phép

MIT
