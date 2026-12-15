"""Thu nguồn về work/<slug>/sources/ dưới dạng văn bản để Claude đọc và tổng hợp.

Mỗi nguồn nhận một mã S1, S2… ghi trong project.json. Trong nội dung, trích dẫn [S1 12:30] (video),
[S2 tr.45] (sách, PDF) hoặc [S3] (web) sẽ thành link hoặc nhãn nguồn.
"""
import glob, html, json, os, re, shutil, subprocess, urllib.request, zipfile

from .util import hms, save

UA = 'Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/126 Safari/537.36'
AUDIO = ('.mp3', '.m4a', '.wav', '.aac', '.ogg', '.flac', '.mp4', '.mov', '.mkv', '.webm')
IMAGE = ('.png', '.jpg', '.jpeg', '.webp', '.gif', '.heic')


def next_id(proj):
    n = 1
    while f'S{n}' in proj['sources']:
        n += 1
    return f'S{n}'


def strip_html(s):
    s = re.sub(r'(?is)<(script|style|noscript|svg|nav|footer|header|form)[^>]*>.*?</\1>', ' ', s)
    s = re.sub(r'(?i)<h([1-6])[^>]*>', lambda m: '\n\n' + '#' * int(m[1]) + ' ', s)
    s = re.sub(r'(?i)<li[^>]*>', '\n- ', s)
    s = re.sub(r'(?i)<(br|/p|/div|/h[1-6]|/li|/tr|p|div|tr)[^>]*>', '\n', s)
    s = re.sub(r'<[^>]+>', '', s)
    s = html.unescape(s)
    s = re.sub(r'[ \t ]+', ' ', s)
    return re.sub(r'\n\s*\n\s*\n+', '\n\n', s).strip()


# ---------- YouTube ----------

def yt_json(url):
    r = subprocess.run(['yt-dlp', '-J', '--flat-playlist', '--no-warnings', url], capture_output=True, text=True)
    if r.returncode:
        raise SystemExit('yt-dlp lỗi: ' + r.stderr[-400:])
    return json.loads(r.stdout)


def json3_text(path, step=30):
    """Gộp phụ đề json3 thành dòng [m:ss] mỗi ~30 giây."""
    d = json.load(open(path))
    out, buf, t0 = [], [], None
    for ev in d.get('events', []):
        segs = ev.get('segs')
        if not segs:
            continue
        t = ev.get('tStartMs', 0) / 1000
        txt = ''.join(s.get('utf8', '') for s in segs).replace('\n', ' ').strip()
        if not txt:
            continue
        if t0 is None:
            t0 = t
        if t - t0 >= step and buf:
            out.append(f'[{hms(t0)}] ' + ' '.join(buf))
            buf, t0 = [], t
        buf.append(txt)
    if buf:
        out.append(f'[{hms(t0)}] ' + ' '.join(buf))
    return '\n'.join(out)


def whisper(audio, outbase):
    """Chuyển âm thanh thành chữ bằng Whisper chạy trên máy nếu có (mlx_whisper hoặc whisper)."""
    for exe in ('mlx_whisper', 'whisper'):
        if shutil.which(exe):
            odir = os.path.dirname(outbase)
            subprocess.run([exe, audio, '--output-format', 'json', '--output-dir', odir] +
                           (['--language', os.environ.get('WHISPER_LANG')] if os.environ.get('WHISPER_LANG') else []),
                           check=True)
            js = os.path.join(odir, os.path.splitext(os.path.basename(audio))[0] + '.json')
            d = json.load(open(js))
            lines, buf, t0 = [], [], None
            for s in d.get('segments', []):
                if t0 is None:
                    t0 = s['start']
                buf.append(s['text'].strip())
                if s['end'] - t0 >= 30:
                    lines.append(f'[{hms(t0)}] ' + ' '.join(buf))
                    buf, t0 = [], None
            if buf:
                lines.append(f'[{hms(t0 or 0)}] ' + ' '.join(buf))
            return '\n'.join(lines)
    raise SystemExit('Video không có phụ đề và máy chưa có Whisper. Cài: pip install mlx-whisper (Mac M) hoặc openai-whisper.')


def youtube_one(d, proj, vid, title, langs):
    raw = os.path.join(d, 'raw')
    os.makedirs(raw, exist_ok=True)
    url = f'https://www.youtube.com/watch?v={vid}'
    subprocess.run(['yt-dlp', '--skip-download', '--write-subs', '--write-auto-subs', '--sub-langs', langs,
                    '--sub-format', 'json3', '--no-warnings', '-o', os.path.join(raw, '%(id)s.%(ext)s'), url],
                   capture_output=True, text=True)
    subs = sorted(glob.glob(os.path.join(raw, f'{vid}.*.json3')),
                  key=lambda p: [l in p for l in langs.split(',')].index(True) if any(l in p for l in langs.split(',')) else 99)
    if subs:
        text = json3_text(subs[0])
    else:
        subprocess.run(['yt-dlp', '-x', '--audio-format', 'm4a', '--no-warnings', '-o', os.path.join(raw, '%(id)s.%(ext)s'), url], check=True)
        text = whisper(os.path.join(raw, f'{vid}.m4a'), os.path.join(raw, vid))
    sid = next_id(proj)
    open(os.path.join(d, 'sources', f'{sid}.txt'), 'w').write(f'# {title}\n# {url}\n\n{text}\n')
    proj['sources'][sid] = dict(type='youtube', id=vid, title=title, url=url)
    return sid


def youtube(d, proj, url, langs='vi,vi-orig,en,en-orig'):
    info = yt_json(url)
    entries = info.get('entries') or [info]
    ids = []
    for e in entries:
        vid = e.get('id')
        if vid:
            ids.append(youtube_one(d, proj, vid, e.get('title') or vid, langs))
    return ids


# ---------- Tệp ----------

def pdf_text(path):
    try:
        import pypdf
        r = pypdf.PdfReader(path)
        return '\n\n'.join(f'[tr.{i}]\n' + (p.extract_text() or '') for i, p in enumerate(r.pages, 1))
    except ImportError:
        pass
    if shutil.which('pdftotext'):
        r = subprocess.run(['pdftotext', '-layout', path, '-'], capture_output=True, text=True)
        pages = r.stdout.split('\f')
        return '\n\n'.join(f'[tr.{i}]\n{p}' for i, p in enumerate(pages, 1) if p.strip())
    return ''


def epub_text(path):
    z = zipfile.ZipFile(path)
    cont = z.read('META-INF/container.xml').decode()
    opf = re.search(r'full-path="([^"]+)"', cont)[1]
    base = os.path.dirname(opf)
    o = z.read(opf).decode('utf-8', 'ignore')
    man = dict(re.findall(r'<item[^>]*id="([^"]+)"[^>]*href="([^"]+)"', o))
    man.update({k: v for v, k in re.findall(r'<item[^>]*href="([^"]+)"[^>]*id="([^"]+)"', o)})
    out = []
    for idref in re.findall(r'<itemref[^>]*idref="([^"]+)"', o):
        href = man.get(idref)
        if not href:
            continue
        p = os.path.normpath(os.path.join(base, href)).replace('\\', '/')
        try:
            t = strip_html(z.read(p).decode('utf-8', 'ignore'))
        except KeyError:
            continue
        if t.strip():
            out.append(t)
    return '\n\n'.join(out)


def docx_text(path):
    x = zipfile.ZipFile(path).read('word/document.xml').decode('utf-8', 'ignore')
    x = re.sub(r'</w:p>', '\n', x)
    return html.unescape(re.sub(r'<[^>]+>', '', x))


def pptx_text(path):
    z = zipfile.ZipFile(path)
    slides = sorted((n for n in z.namelist() if re.match(r'ppt/slides/slide\d+\.xml', n)), key=lambda n: int(re.findall(r'\d+', n)[0]))
    out = []
    for i, n in enumerate(slides, 1):
        x = z.read(n).decode('utf-8', 'ignore')
        out.append(f'[slide {i}]\n' + ' '.join(html.unescape(t) for t in re.findall(r'<a:t>([^<]*)</a:t>', x)))
    return '\n\n'.join(out)


def subtitle_text(path):
    s = open(path, encoding='utf-8', errors='ignore').read()
    out = []
    for block in re.split(r'\n\s*\n', s):
        m = re.search(r'(\d+):(\d\d):(\d\d)[.,]\d+\s*-->', block)
        if not m:
            continue
        txt = ' '.join(l for l in block.split('\n') if '-->' not in l and not l.strip().isdigit() and l.strip() != 'WEBVTT')
        out.append(f'[{hms(int(m[1]) * 3600 + int(m[2]) * 60 + int(m[3]))}] {re.sub(r"<[^>]+>", "", txt).strip()}')
    return '\n'.join(out)


def file_src(d, proj, path):
    path = os.path.abspath(os.path.expanduser(path))
    ext = os.path.splitext(path)[1].lower()
    title = os.path.splitext(os.path.basename(path))[0]
    sid = next_id(proj)
    dst = os.path.join(d, 'sources', sid)
    kind, text = 'file', ''
    if ext == '.pdf':
        kind, text = 'pdf', pdf_text(path)
        if not text.strip():
            shutil.copy(path, dst + '.pdf')
            text = f'(PDF không trích được chữ. Claude đọc trực tiếp file {sid}.pdf bằng công cụ Read, theo trang.)'
    elif ext == '.epub':
        kind, text = 'book', epub_text(path)
    elif ext == '.docx':
        kind, text = 'doc', docx_text(path)
    elif ext == '.pptx':
        kind, text = 'slides', pptx_text(path)
    elif ext in ('.srt', '.vtt'):
        kind, text = 'transcript', subtitle_text(path)
    elif ext in IMAGE:
        kind = 'image'
        shutil.copy(path, dst + ext)
        text = f'(Ảnh: Claude xem trực tiếp file {sid}{ext} và chép lại nội dung chữ, sơ đồ vào đây khi tổng hợp.)'
    elif ext in AUDIO:
        kind, text = 'audio', whisper(path, dst)
    elif ext in ('.html', '.htm'):
        kind, text = 'web', strip_html(open(path, encoding='utf-8', errors='ignore').read())
    else:
        kind, text = 'text', open(path, encoding='utf-8', errors='ignore').read()
    open(dst + '.txt', 'w').write(f'# {title}\n# {path}\n\n{text}\n')
    proj['sources'][sid] = dict(type=kind, title=title, path=path)
    return [sid]


def web(d, proj, url):
    req = urllib.request.Request(url, headers={'user-agent': UA, 'accept-language': 'vi,en;q=0.8'})
    raw = urllib.request.urlopen(req, timeout=60).read()
    ctype = ''
    if raw[:4] == b'%PDF':
        p = os.path.join(d, 'raw', 'download.pdf')
        os.makedirs(os.path.dirname(p), exist_ok=True)
        open(p, 'wb').write(raw)
        ids = file_src(d, proj, p)
        proj['sources'][ids[0]].update(url=url)
        return ids
    s = raw.decode('utf-8', 'ignore')
    m = re.search(r'(?is)<title[^>]*>(.*?)</title>', s)
    title = html.unescape(m[1].strip()) if m else url
    main = re.search(r'(?is)<(article|main)[^>]*>(.*?)</\1>', s)
    text = strip_html(main[2] if main and len(main[2]) > 2000 else s)
    sid = next_id(proj)
    open(os.path.join(d, 'sources', f'{sid}.txt'), 'w').write(f'# {title}\n# {url}\n\n{text}\n')
    proj['sources'][sid] = dict(type='web', title=title, url=url)
    return [sid]


def ingest(d, proj, src, langs=None):
    os.makedirs(os.path.join(d, 'sources'), exist_ok=True)
    if re.match(r'https?://(www\.|m\.)?(youtube\.com|youtu\.be)/', src):
        ids = youtube(d, proj, src, langs or 'vi,vi-orig,en,en-orig')
    elif src.startswith(('http://', 'https://')):
        ids = web(d, proj, src)
    elif os.path.isdir(os.path.expanduser(src)):
        ids = []
        for f in sorted(glob.glob(os.path.join(os.path.expanduser(src), '*'))):
            if os.path.isfile(f) and not os.path.basename(f).startswith('.'):
                ids += file_src(d, proj, f)
    else:
        ids = file_src(d, proj, src)
    save(d, proj)
    return ids
